#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""直播源「内容漂移/广告注入」多轮检测。

背景（2026-12-04 用户实测）：
  安徽卫视 1 号源曾播出 400 电话广告，过一会儿再点变成黑屏打不开。
  说明这类源会**间歇性**把同一 URL 的响应从 HLS 流换成广告页/错误页/别的流，
  单次探测必然漏检 —— 必须同一 URL 多轮采样，看"同址是否异content"。

判据（无需 OCR，全部基于响应与帧指纹）：
  A. 响应类型跳变：同一 URL 在 N 轮里既出现 HLS 又出现 HTML/404 → **广告注入/跳转嫌疑**
  B. 帧指纹跳变：同一 URL 多轮取到的首帧 dHash 距离超过阈值 → 内容被换掉
  C. 持续不可用：N 轮全部非 HLS → 死源

用法：
  python tools/check_live_drift.py --txt live/iptv_merged_v20.txt \
      --groups 卫视,地方 --per 1 --rounds 3 --interval 40 --ci
  python tools/check_live_drift.py --channel 安徽卫视 --rounds 4
产物：
  reports/live_drift_YYYYMMDD.csv / .md
退出码：--ci 下若有 A/B 类嫌疑则 1
"""
import argparse
import concurrent.futures as cf
import datetime
import io
import os
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = 'Mozilla/5.0 (Linux; Android 9) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36'
WORKERS = 8


def parse_txt(path):
    groups, order = {}, []
    grp = ''
    for raw in io.open(path, encoding='utf-8', errors='replace'):
        s = raw.strip()
        if not s:
            continue
        if '#genre#' in s:
            grp = s.split(',')[0].strip()
            groups.setdefault(grp, {})
            continue
        if ',' not in s:
            continue
        n, u = s.split(',', 1)
        n, u = n.strip(), u.strip()
        if not (n and u.startswith(('http://', 'https://'))):
            continue
        if n not in groups[grp]:
            groups[grp][n] = []
            order.append((grp, n))
        groups[grp][n].append(u)
    return groups, order


def fetch(url, timeout=8):
    """返回 (kind, body_bytes, code)
    kind: HLS / HTML / JSON / EMPTY / TIMEOUT"""
    p = subprocess.run(['curl', '-sSL', '-A', UA, '-o', '-',
                        '-m', str(timeout), '--connect-timeout', '5',
                        '-w', '\n__CODE__%{http_code}', url],
                       capture_output=True, timeout=timeout + 5)
    out = p.stdout
    i = out.rfind(b'\n__CODE__')
    if i < 0:
        return 'TIMEOUT', b'', 0
    try:
        code = int(out[i + 9:].strip() or 0)
    except Exception:
        code = 0
    body = out[:i]
    if code == 0:
        return 'TIMEOUT', body, 0
    if not (200 <= code < 300):
        return f'HTTP{code}', body, code
    if b'#EXTM3U' in body[:4096]:
        return 'HLS', body, code
    head = body[:200].lstrip()
    if head[:1] in (b'{', b'['):
        return 'JSON', body, code
    if head[:1] == b'<' or b'<html' in body[:400].lower():
        return 'HTML', body, code
    return 'OTHER', body, code


def dhash_of(url, timeout=8):
    """用子进程解码首帧并算 dHash（64bit），失败返回 None"""
    py = (
        "import av,sys\n"
        "try:\n"
        "    c=av.open(sys.argv[1],options={'rw_timeout':'5000000','stimeout':'5000000'})\n"
        "    f=next(c.decode(video=0))\n"
        "    import numpy as np\n"
        "    a=np.asarray(f.reformat(width=9,height=8).to_ndarray(format='gray'))\n"
        "    bits=(a[:,1:]>a[:,:-1]).flatten()\n"
        "    v=0\n"
        "    for b in bits: v=(v<<1)|int(b)\n"
        "    print(v)\n"
        "except Exception as e:\n"
        "    print('ERR')\n"
    )
    try:
        p = subprocess.run([sys.executable, '-c', py, url], capture_output=True, timeout=timeout + 4)
        s = p.stdout.decode().strip()
        return int(s) if s.isdigit() else None
    except Exception:
        return None


def hamming(a, b):
    return bin(a ^ b).count('1') if (a is not None and b is not None) else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--txt', default='live/iptv_merged_v20.txt')
    ap.add_argument('--groups', default=None, help='逗号分隔；默认全部分组')
    ap.add_argument('--channel', default=None, help='只测指定频道（逗号分隔）')
    ap.add_argument('--per', type=int, default=1, help='每频道取前 N 条线路')
    ap.add_argument('--rounds', type=int, default=3)
    ap.add_argument('--interval', type=int, default=40, help='轮间隔秒')
    ap.add_argument('--ci', action='store_true')
    args = ap.parse_args()

    groups, order = parse_txt(os.path.join(ROOT, args.txt))
    want_g = set(g.strip() for g in args.groups.split(',')) if args.groups else None
    want_c = set(c.strip() for c in args.channel.split(',')) if args.channel else None

    targets = []
    for g, c in order:
        if want_c and c not in want_c:
            continue
        if want_g and g not in want_g:
            continue
        for i, u in enumerate(groups[g][c][:args.per], 1):
            targets.append((g, c, i, u))

    print(f'=== 直播源内容漂移检测 ===\n线路 {len(targets)} 条，{args.rounds} 轮，间隔 {args.interval}s，并发 {WORKERS}\n')

    hist = {t[3]: [] for t in targets}      # url -> [(kind, code, hash)]

    def probe(t):
        g, c, i, u = t
        kind, body, code = fetch(u)
        h = dhash_of(u) if kind == 'HLS' else None
        return u, kind, code, h

    for r in range(args.rounds):
        t0 = time.time()
        with cf.ThreadPoolExecutor(max_workers=WORKERS) as ex:
            for u, kind, code, h in ex.map(probe, targets):
                hist[u].append((kind, code, h))
        stat = {}
        for u, v in hist.items():
            k = v[-1][0]
            stat[k] = stat.get(k, 0) + 1
        print(f'第 {r+1}/{args.rounds} 轮完成 {time.time()-t0:.0f}s，本轮类型分布 {stat}', flush=True)
        if r < args.rounds - 1:
            time.sleep(args.interval)

    rows, sus = [], []
    for g, c, i, u in targets:
        v = hist[u]
        kinds = [x[0] for x in v]
        hashes = [x[2] for x in v if x[2] is not None]
        mixed = ('HLS' in kinds) and any(k != 'HLS' for k in kinds)
        drift = None
        if len(hashes) >= 2:
            drift = max(hamming(hashes[a], hashes[b]) for a in range(len(hashes)) for b in range(a + 1, len(hashes)))
        if mixed:
            sus.append('A')
        elif drift is not None and drift > 45:   # 20 太小：正常换镜头就会有 25~40 的差异
            sus.append('B')
        elif 'HLS' not in kinds:
            sus.append('C')
        else:
            sus.append('')
        rows.append((g, c, i, u, '|'.join(kinds), drift, sus[-1]))

    stamp = datetime.date.today().strftime('%Y%m%d')
    csv_path = os.path.join(ROOT, 'reports', f'live_drift_{stamp}.csv')
    import csv as _csv
    with io.open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
        w = _csv.writer(f)
        w.writerow(['分组', '频道', '线路', '地址', '各轮类型', '最大帧指纹差', '判定'])
        for r in rows:
            w.writerow(r)

    nA = sum(1 for r in rows if r[6] == 'A')
    nB = sum(1 for r in rows if r[6] == 'B')
    nC = sum(1 for r in rows if r[6] == 'C')
    md = [f'# 直播源内容漂移检测 {stamp}', '',
          f'- 线路 {len(rows)} 条 / {args.rounds} 轮 / 间隔 {args.interval}s',
          f'- **A 类（同址异类型，广告注入嫌疑）：{nA}**',
          f'- B 类（帧指纹跳变 >45，仅供参考，正常换镜头也会触发）：{nB}',
          f'- C 类（全程不可用）：{nC}', '',
          '| 分组 | 频道 | 线路 | 各轮类型 | 帧差 | 判定 |', '|---|---|---|---|---|---|']
    for r in rows:
        if r[6]:
            md.append(f'| {r[0]} | {r[1]} | {r[2]} | {r[4]} | {r[5] if r[5] is not None else "-"} | {r[6]} |')
    md += ['', '> A 类=同一 URL 在不同轮次既给 HLS 又给 HTML/404，属"间歇性换内容"；',
           '> 这是单次探测抓不到的形态，须多轮采样。B 类噪音大（3 轮间隔 40s，正常节目换镜头即可超过 20），只有接近全片替换（>45）才值得看画面。']
    md_path = os.path.join(ROOT, 'reports', f'live_drift_{stamp}.md')
    io.open(md_path, 'w', encoding='utf-8', newline='\n').write('\n'.join(md) + '\n')

    print(f'\nA(同址异类型) {nA} / B(帧跳变) {nB} / C(全不可用) {nC}')
    print(f'报告: {md_path}\n      {csv_path}')
    if args.ci and (nA or nB):
        sys.exit(1)


if __name__ == '__main__':
    main()
