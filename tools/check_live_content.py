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
  python tools/check_live_content.py                       # 检查 output/iptv2_v13.m3u
  python tools/check_live_content.py <m3u> [并发数]
  DRPY_LIVE_DECODE=1 python tools/check_live_content.py     # 开启帧解码（慢，需 av）
产物：
  reports/live_content_check_YYYYMMDD.csv / .md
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
M3U = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else os.path.join(ROOT, 'output', 'iptv2_v13.m3u')
WORKERS = 8  # 铁律：<=8 并发，避免高并发制造假死链
UA = 'Mozilla/5.0 (Linux; Android 9) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36'
DECODE = os.environ.get('DRPY_LIVE_DECODE', '0') == '1'
MAX_SEGMENTS = 3  # #EXT-X-ENDLIST 且分片<=3 → 短循环占位
AD_KW = re.compile(r'(^|/)(ad|ads|advert|广告|placeholder|no[_ -]?signal|待机|test_pattern)([/._-]|$)', re.I)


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
    r = subprocess.run(
        ['curl', '-sL', '-m', '8', '-A', UA, url],
        capture_output=True, timeout=20)
    return r.stdout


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
        body = fetch_body(url)
        text = body.decode('utf-8', errors='ignore')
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
        status = 'SUSPECT' if signals else 'OK'
        return dict(ch, status=status, signals=';'.join(signals),
                    bytes=len(body), distinct_frames=distinct)
    except Exception as e:
        return dict(ch, status='DEAD', signals='ERR:' + str(e)[:40], bytes=0, distinct_frames=None)


def main():
    chans = parse_m3u(M3U)
    print(f'=== 直播内容级验证 ===\n频道 {len(chans)} 条，来源 {M3U}')
    print(f'并发 {WORKERS}（铁律<=8），帧解码={"开" if DECODE else "关"}')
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


if __name__ == '__main__':
    main()
