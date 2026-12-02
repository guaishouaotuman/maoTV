# -*- coding: utf-8 -*-
"""直播频道健康检查：逐个探测 m3u 里的频道首条线路是否真能出流。

用法：
  python tools/check_live.py                     # 检查 output/iptv2_v11.m3u，输出报告
  python tools/check_live.py <m3u路径> [并发数]

判定：
  - m3u8 频道：HTTP 200 且响应体以 #EXTM3U 开头 → OK
  - flv 频道：HTTP 200 且读到的前若干字节非空 → OK（不判断画面）
  - 其余（403/404/超时/空响应）→ DEAD

产物：
  reports/live_check_YYYYMMDD.csv   每频道明细
  reports/live_check_YYYYMMDD.md    汇总（给定时任务用）
"""
import concurrent.futures as cf
import datetime
import io
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M3U = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'output', 'iptv2_v11.m3u')
WORKERS = int(sys.argv[2]) if len(sys.argv) > 2 else 16
UA = 'Mozilla/5.0 (Linux; Android 9) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36'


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


def probe(ch):
    url = ch['url']
    try:
        r = subprocess.run(
            ['curl', '-sL', '--compressed', '-m', '8', '-r', '0-4096',
             '-A', UA, '-w', '\n%{http_code}', url],
            capture_output=True, timeout=20)
        raw = r.stdout
        body, _, code = raw.rpartition(b'\n')
        code = code.decode('ascii', 'ignore').strip()
        ok = False
        if code in ('200', '206') and len(body) > 0:
            if body.lstrip()[:7] == b'#EXTM3U':
                ok = True
            elif not body.lstrip()[:1] == b'#':
                ok = True          # flv 二进制片段
        return dict(ch, code=code, bytes=len(body), ok=ok)
    except Exception as e:
        return dict(ch, code='ERR', bytes=0, ok=False, note=str(e)[:40])


def main():
    chans = parse_m3u(M3U)
    print(f'频道 {len(chans)} 条，来自 {M3U}')
    results = []
    with cf.ThreadPoolExecutor(max_workers=WORKERS) as ex:
        for i, r in enumerate(ex.map(probe, chans), 1):
            results.append(r)
            if i % 25 == 0:
                print(f'  已测 {i}/{len(chans)}', flush=True)

    stamp = datetime.date.today().strftime('%Y%m%d')
    os.makedirs(os.path.join(ROOT, 'reports'), exist_ok=True)
    csv_path = os.path.join(ROOT, 'reports', f'live_check_{stamp}.csv')
    with io.open(csv_path, 'w', encoding='utf-8', newline='') as f:
        f.write('频道,分组,状态码,字节,可用,地址\n')
        for r in results:
            f.write(f"{r['name']},{r['group']},{r['code']},{r['bytes']},{'OK' if r['ok'] else 'DEAD'},{r['url']}\n")

    ok = [r for r in results if r['ok']]
    dead = [r for r in results if not r['ok']]
    by_group = {}
    for r in results:
        g = r['group'] or '其他'
        a = by_group.setdefault(g, [0, 0])
        a[0] += 1
        if r['ok']:
            a[1] += 1

    lines = [f'# 直播频道健康检查 {stamp}', '',
             f'- 频道总数：{len(results)}',
             f'- 可用：{len(ok)}（{len(ok)*100//max(len(results),1)}%）',
             f'- 不可用：{len(dead)}', '',
             '| 分组 | 总数 | 可用 |', '|---|---|---|']
    for g, (t, a) in sorted(by_group.items(), key=lambda x: -x[1][0]):
        lines.append(f'| {g} | {t} | {a} |')
    if dead:
        lines += ['', '## 不可用频道（前 40）', '']
        for r in dead[:40]:
            lines.append(f"- {r['name']}（{r['group']}）{r['code']}")
    md = '\n'.join(lines) + '\n'
    md_path = os.path.join(ROOT, 'reports', f'live_check_{stamp}.md')
    io.open(md_path, 'w', encoding='utf-8', newline='\n').write(md)

    print(md)
    print('报告：', csv_path)


if __name__ == '__main__':
    main()
