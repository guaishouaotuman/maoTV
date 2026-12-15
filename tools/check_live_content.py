#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""直播内容级验证（P0-4）：在 HTTP 可达之上，识别「假流」——短循环广告/占位、
广告关键词、静帧黑屏。落地铁律「HTTP 200 ≠ 可播」在直播侧。

与 check_live.py 的分工：
  - check_live.py（已有）：HTTP 200 + 有 body → OK（仅可达）
  - 本工具（新增）：在已抓到的 m3u body 上叠加内容级信号 → 标记 SUSPECT/DEAD

三个信号（复用响应体，零额外请求）：
  1. #EXT-X-ENDLIST 且分片数 <= N → 短循环占位（广告/无信号轮播）
  2. 分片 URL / 标题含广告关键词（ad/广告/placeholder/no_signal）
  3. 静帧/黑屏：连续多帧解码哈希相同（可选，需 PyAV；CI 已装 av）

用法：
  python tools/check_live_content.py                       # 检查当前正式合并层
  python tools/check_live_content.py <m3u|txt> [并发数]
  python tools/check_live_content.py <txt> --ci            # 门禁：解析 0 频道或死链超阈值 → exit 1
  DRPY_LIVE_DECODE=1 python tools/check_live_content.py     # 开启帧解码（慢，需 av）
  DRPY_SEG_CHECK=0 python tools/check_live_content.py       # 关闭分片层抽样观察
产物：
  reports/live_content_check_YYYYMMDD.csv / .md
  reports/live_segment_check_YYYYMMDD.md（分片层抽样观察，报告级）

门禁判据（--ci）：
  - 解析到 0 个频道 → FAIL（说明传入格式与解析器不匹配，门禁形同虚设）
  - DEAD 占比 > 阈值（默认 10%，读 config/probe.json 的 content_gate.dead_ratio_max）→ FAIL
  - SUSPECT 只报告不拦截：短循环/广告词可能是正常台标画面，需人工复核
"""
import concurrent.futures as cf
import datetime
import io
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
CI = '--ci' in sys.argv
DEFAULT_TXT = os.path.join(ROOT, 'live', 'iptv_merged_v19.txt')


def _default_source():
    """优先读 config/current.json 的合并层，其次退回内置默认"""
    try:
        cur = json.load(open(os.path.join(ROOT, 'config', 'current.json'), encoding='utf-8'))
        return os.path.join(ROOT, cur['live']['merged_txt'])
    except Exception:
        return DEFAULT_TXT


M3U = ARGS[0] if ARGS else _default_source()
WORKERS = 8  # 铁律：<=8 并发，避免高并发制造假死链
UA = 'Mozilla/5.0 (Linux; Android 9) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36'
DECODE = os.environ.get('DRPY_LIVE_DECODE', '0') == '1'
MAX_SEGMENTS = 3  # #EXT-X-ENDLIST 且分片<=3 → 短循环占位
AD_KW = re.compile(r'(^|/)(ad|ads|advert|广告|placeholder|no[_ -]?signal|待机|test_pattern)([/._-]|$)', re.I)


def _seg_config():
    """读 config/probe.json 的 content_gate.segment_check，缺省值保持观察级。"""
    defaults = {'enabled': True, 'sample_size': 20, 'min_segment_bytes': 500,
                'timeout_sec': 12, 'workers': 5, 'report_only': True}
    try:
        cfg = json.load(open(os.path.join(ROOT, 'config', 'probe.json'), encoding='utf-8'))
        defaults.update(cfg.get('content_gate', {}).get('segment_check', {}))
    except Exception:
        pass
    return defaults

SEG_CFG = _seg_config()
# 铁律14/16：分片层抽样只为观察，开关由环境变量与配置共同决定
SEG_CHECK = (os.environ.get('DRPY_SEG_CHECK', '1') == '1' and bool(SEG_CFG.get('enabled', True)))


def parse_txt(path):
    """TVBox 合并层：`分组,#genre#` + 同名频道多行 `频道名,url`
    每行算一条线路（同名多行 = 多线路），逐条探测。"""
    chans = []
    grp = ''
    for line in io.open(path, encoding='utf-8', errors='ignore'):
        line = line.strip()
        if not line:
            continue
        if '#genre#' in line:
            grp = line.split(',')[0].strip()
            continue
        if ',' not in line:
            continue
        name, url = line.split(',', 1)
        name, url = name.strip(), url.strip()
        if name and url.lower().startswith(('http://', 'https://')):
            chans.append({'name': name, 'group': grp, 'url': url})
    return chans


def parse_source(path):
    if path.lower().endswith('.txt'):
        return parse_txt(path)
    return parse_m3u(path)


def parse_m3u(path):
    chans = []
    name = group = None
    for line in io.open(path, encoding='utf-8', errors='ignore'):
        line = line.strip()
        if not line:
            continue
        if line.startswith('#EXTINF'):
            m = re.search(r'group-title="([^"]*)"', line)
            group = m.group(1) if m else ''
            name = line.split(',')[-1].strip()
        elif line.startswith('#'):
            continue
        elif name:
            chans.append({'name': name, 'group': group, 'url': line})
            name = None
    return chans


def fetch_body(url):
    """返回 (http_code, body)。必须带 -w 拿状态码：
    历史缺陷——只取 body 会把 404/403 的 HTML 错误页当成"可达"，制造 0 死链假象。"""
    r = subprocess.run(
        ['curl', '-sL', '-m', '8', '-A', UA, '-o', '-',
         '-w', '\n__CODE__%{http_code}', url],
        capture_output=True, timeout=20)
    out = r.stdout
    idx = out.rfind(b'\n__CODE__')
    if idx < 0:
        return 0, b''
    try:
        code = int(out[idx + 9:].strip() or 0)
    except Exception:
        code = 0
    return code, out[:idx]


def decode_framehash(url):
    """可选：用 PyAV 解码前若干帧，返回帧哈希集合大小（1=静帧）。需 av 库。"""
    try:
        import av
        container = av.open(url, options={'rw_timeout': '5000000'})
        hashes = set()
        n = 0
        for frame in container.decode(video=0):
            img = frame.to_ndarray(format='gray')
            h = hash(img.tobytes())
            hashes.add(h)
            n += 1
            if n >= 5:
                break
        container.close()
        return len(hashes)  # 1 → 静帧/黑屏
    except Exception:
        return None


def probe(ch):
    url = ch['url']
    try:
        code, body = fetch_body(url)
        text = body.decode('utf-8', errors='ignore')
        if not (200 <= code < 300):
            return dict(ch, status='DEAD', signals=f'HTTP {code}' if code else '连接失败/超时',
                        bytes=len(body), distinct_frames=None)
        signals = []
        # 信号1：短循环占位
        if '#EXT-X-ENDLIST' in text:
            segs = [l for l in text.splitlines() if l and not l.startswith('#')]
            if len(segs) <= MAX_SEGMENTS:
                signals.append(f'短循环占位(分片数={len(segs)})')
        # 信号2：广告关键词
        if AD_KW.search(text):
            signals.append('广告/占位关键词')
        # 信号3：静帧（可选）
        distinct = None
        if DECODE and text.lstrip().startswith('#EXTM3U'):
            distinct = decode_framehash(url)
            if distinct == 1:
                signals.append('静帧/黑屏(帧哈希唯一)')
        # 内容层：既不是 HLS 清单也不是 TS 流 → 错误页/HTML 跳转页
        head = body[:400]
        if '#EXTM3U' not in text and not (head[:1] == b'G' or b'#EXTINF' in body):
            signals.append('非HLS内容(疑似错误页/HTML)')
        status = 'SUSPECT' if signals else 'OK'
        # 铁律14：列表层证据仅够判「可达」，把分片 URL 留待分片层观察，不在此下可播结论
        seg_urls = []
        if status == 'OK' and text.lstrip().startswith('#EXTM3U'):
            seg_urls = [l.strip() for l in text.splitlines()
                        if l.strip() and not l.startswith('#')][:2]
        return dict(ch, status=status, signals=';'.join(signals),
                    bytes=len(body), distinct_frames=distinct, seg_urls=seg_urls)
    except Exception as e:
        return dict(ch, status='DEAD', signals='ERR:' + str(e)[:40], bytes=0, distinct_frames=None)


def main():
    chans = parse_source(M3U)
    print(f'=== 直播内容级验证 ===\n线路 {len(chans)} 条，来源 {M3U}')
    print(f'并发 {WORKERS}（铁律<=8），帧解码={"开" if DECODE else "关"}')
    if not chans:
        print(f'❌ 解析到 0 条线路：文件格式与解析器不匹配或文件为空 -> 门禁失效')
        print(f'   支持格式：.m3u（#EXTINF） / .txt（分组,#genre# + 频道名,url）')
        if CI:
            sys.exit(1)
        return
    results = []
    with cf.ThreadPoolExecutor(max_workers=WORKERS) as ex:
        for i, r in enumerate(ex.map(probe, chans), 1):
            results.append(r)
            if i % 20 == 0:
                print(f'  已测 {i}/{len(chans)}', flush=True)

    suspect = [r for r in results if r['status'] == 'SUSPECT']
    dead = [r for r in results if r['status'] == 'DEAD']
    ok = [r for r in results if r['status'] == 'OK']

    stamp = datetime.date.today().strftime('%Y%m%d')
    os.makedirs(os.path.join(ROOT, 'reports'), exist_ok=True)
    csv_path = os.path.join(ROOT, 'reports', f'live_content_check_{stamp}.csv')
    with io.open(csv_path, 'w', encoding='utf-8', newline='') as f:
        f.write('频道,分组,状态,信号,字节,帧数,地址\n')
        for r in results:
            f.write(f"{r['name']},{r['group']},{r['status']},{r['signals']},{r['bytes']},{r.get('distinct_frames')},{r['url']}\n")

    md = [f'# 直播内容级验证 {stamp}', '',
          f'- 频道总数：**{len(results)}**',
          f'- OK（内容正常）：{len(ok)}',
          f'- SUSPECT（疑似假流，建议沉底/替换）：**{len(suspect)}**',
          f'- DEAD（取流失败）：{len(dead)}', '',
          '> 本工具在 HTTP 可达之上识别短循环广告/占位、广告关键词、静帧黑屏。SUSPECT 需人工复核后决定沉底，不自动删除。', '',
          '## SUSPECT 清单', '', '| 频道 | 分组 | 信号 |', '|---|---|---|']
    for r in suspect:
        md.append(f"| {r['name']} | {r['group']} | {r['signals']} |")
    md_path = os.path.join(ROOT, 'reports', f'live_content_check_{stamp}.md')
    io.open(md_path, 'w', encoding='utf-8', newline='\n').write('\n'.join(md) + '\n')
    print(f'\nOK {len(ok)} / SUSPECT {len(suspect)} / DEAD {len(dead)}')
    print(f'报告: {md_path}\n      {csv_path}')

    total = max(len(results), 1)
    dead_ratio = len(dead) / total
    limit = 0.10
    try:
        probe_cfg = json.load(open(os.path.join(ROOT, 'config', 'probe.json'), encoding='utf-8'))
        limit = float(probe_cfg.get('content_gate', {}).get('dead_ratio_max', limit))
    except Exception:
        pass
    verdict = 'FAIL' if dead_ratio > limit else 'PASS'
    print(f'死链占比 {dead_ratio:.1%}（阈值 {limit:.0%}）-> {verdict}')
    with io.open(md_path, 'a', encoding='utf-8', newline='\n') as f:
        f.write(f'\n## 门禁判据\n\n- 死链占比：{dead_ratio:.1%}（阈值 {limit:.0%}）\n'
                f'- 结论：**{verdict}**\n'
                f'- SUSPECT 只报告不拦截：短循环/广告词可能是正常台标画面，需人工复核。\n')
    if CI and dead_ratio > limit:
        sys.exit(1)

    # ===== 分片层抽样观察（铁律14/16）：只报告，不改门禁判定 =====
    if SEG_CHECK:
        import random
        from urllib.parse import urljoin
        ok_with_seg = [r for r in results if r['status'] == 'OK' and r.get('seg_urls')]
        sample_n = min(int(SEG_CFG.get('sample_size', 20)), len(ok_with_seg))
        random.seed(int(stamp))
        sample = random.sample(ok_with_seg, sample_n) if sample_n else []

        def check_segment(r):
            seg = r['seg_urls'][min(1, len(r['seg_urls']) - 1)]
            seg_url = seg if seg.startswith('http') else urljoin(r['url'], seg)
            try:
                p = subprocess.run(
                    ['curl', '-sL', '-m', str(SEG_CFG.get('timeout_sec', 12)), '-A', UA,
                     '-o', '-', '-w', '\n__CODE__%{http_code}', seg_url],
                    capture_output=True, timeout=int(SEG_CFG.get('timeout_sec', 12)) + 5)
                buf = p.stdout
                idx = buf.rfind(b'\n__CODE__')
                scode = int(buf[idx + 9:].strip() or 0) if idx >= 0 else 0
                sbody = buf[:idx] if idx >= 0 else b''
                playable = (200 <= scode < 300 and len(sbody) >= int(SEG_CFG.get('min_segment_bytes', 500)))
                return (r, 'PLAYABLE' if playable else 'SEG_FAIL', scode, len(sbody), seg_url)
            except Exception:
                return (r, 'SEG_FAIL', 0, 0, seg_url)

        seg_results = []
        if sample:
            workers = min(int(SEG_CFG.get('workers', 5)), 8)  # 铁律：<=8
            with cf.ThreadPoolExecutor(max_workers=workers) as ex:
                seg_results = list(ex.map(check_segment, sample))

        playable_n = sum(1 for x in seg_results if x[1] == 'PLAYABLE')
        seg_rate = playable_n / len(seg_results) if seg_results else 0.0
        seg_path = os.path.join(ROOT, 'reports', f'live_segment_check_{stamp}.md')
        lines = [f'# 分片层抽样观察 {stamp}', '',
                 f'- 列表层判 OK 且提供分片 URL：{len(ok_with_seg)} 条',
                 f'- 抽样：{len(seg_results)} 条（并发 {min(int(SEG_CFG.get("workers", 5)), 8)}，铁律<=8）',
                 f'- PLAYABLE：{playable_n}',
                 f'- SEG_FAIL：{len(seg_results) - playable_n}',
                 f'- 分片层可播率：{seg_rate:.1%}', '',
                 '> 观察级：只报告不拦截，不改 dead_ratio_max，不进 --ci 退出码。',
                 '> 列表层 HTTP 200 ≠ TS 分片可取 ≠ 真机出画（铁律14）。', '',
                 '| 频道 | 结果 | HTTP | 字节 | 分片 URL |', '|---|---|---|---|---|']
        for r, st, scode, sbytes, surl in seg_results:
            lines.append(f"| {r['name']} | {st} | {scode} | {sbytes} | {surl[:80]} |")
        io.open(seg_path, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
        print(f'分片层抽样：{playable_n}/{len(seg_results)} PLAYABLE（{seg_rate:.1%}）-> {seg_path}')


if __name__ == '__main__':
    main()
