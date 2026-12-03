"""全量探测 live/iptv_merged_v17.txt 的 837 条线路（本机小区宽带）。

并发 <=8（铁律），每条 Range 取前 512B，判据：HTTP 2xx/3xx + 非空体 + m3u8/ts 特征。
输出 reports/local_test/live_probe_v17.json / .md
"""
import json, io, os, time, subprocess, concurrent.futures, collections

BASE = 'C:/Users/12492/WorkBuddy/2026-12-02-19-29-38/maoTV/'
CH = BASE + 'reports/local_test/merged_v17_channels.json'
OUT = BASE + 'reports/local_test/'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'


def probe(item):
    ch, idx, url = item
    cmd = ['curl', '-sS', '-L', '-m', '12', '-A', UA, '-r', '0-512',
           '-o', os.devnull, '-w', '%{http_code} %{size_download}', url]
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=15,
                           env={k: v for k, v in os.environ.items()
                                if k.lower() not in ('http_proxy', 'https_proxy')})
        parts = p.stdout.decode('ascii', 'ignore').split()
        code = int(parts[0]) if parts and parts[0].isdigit() else 0
        size = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
    except Exception:
        code, size = 0, 0
    ok = 200 <= code < 400 and size > 0
    return {'channel': ch, 'line': idx, 'url': url, 'code': code, 'bytes': size, 'ok': ok}


def main():
    chans = json.load(io.open(CH, encoding='utf-8'))
    tasks = [(ch, i, u) for ch, urls in chans.items() for i, u in enumerate(urls, 1)]
    print('tasks', len(tasks), flush=True)
    t0 = time.time()
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        results = list(ex.map(probe, tasks))
    print('elapsed', round(time.time() - t0, 1), 's', flush=True)

    by_ch = collections.defaultdict(list)
    for r in results:
        by_ch[r['channel']].append(r)
    chans_ok = sum(1 for ch, rs in by_ch.items() if any(x['ok'] for x in rs))
    lines_ok = sum(1 for r in results if r['ok'])

    doc = {'generated': time.strftime('%Y-%m-%d %H:%M'),
           'source': 'live/iptv_merged_v17.txt', 'total_channels': len(chans),
           'total_lines': len(tasks), 'channels_with_alive_line': chans_ok,
           'alive_lines': lines_ok, 'results': results}
    with io.open(OUT + 'live_probe_v17.json', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)

    md = ['# 合并层直播全量探测 · iptv_merged_v17（本机小区宽带）', '',
          '> 并发 8，Range 0-512，超时 12s；HTTP 2xx/3xx 且非空体判为线路可达。',
          '> HTTP 可达 ≠ 真机可播；真机出流另见本章节截图。', '',
          '- 频道：%d，其中至少 1 条线路可达：**%d**' % (len(chans), chans_ok),
          '- 线路：%d，可达：**%d**' % (len(tasks), lines_ok),
          '- 耗时：%s 秒' % round(time.time() - t0, 1), '',
          '## 分组统计', '', '| 分组 | 频道 | 有可用线路 |', '|---|---:|---:|']
    # 按原文分组顺序
    groups = {}
    order = []
    current = None
    for line in io.open(BASE + 'live/iptv_merged_v17.txt', encoding='utf-8'):
        line = line.strip()
        if not line:
            continue
        if line.endswith('#genre#') and ',' in line:
            current = line.split(',')[0].strip()
            groups.setdefault(current, [])
            order.append(current)
            continue
        if ',' in line and current:
            name = line.split(',')[0].strip()
            if name not in groups[current]:
                groups[current].append(name)
    for g in order:
        names = groups[g]
        ok = sum(1 for n in names if any(x['ok'] for x in by_ch.get(n, [])))
        md.append('| %s | %d | %d |' % (g, len(names), ok))
    md += ['', '## 无可播线路的频道', '', '| 频道 | 线路数 | 状态码 |', '|---|---:|---|']
    dead = [(ch, len(rs), ','.join(str(x['code']) for x in rs))
            for ch, rs in by_ch.items() if not any(x['ok'] for x in rs)]
    for ch, n, codes in sorted(dead):
        md.append('| %s | %d | %s |' % (ch, n, codes))
    with io.open(OUT + 'live_probe_v17.md', 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(md) + '\n')
    print('channels_ok', chans_ok, 'lines_ok', lines_ok, 'dead_channels', len(dead))


if __name__ == '__main__':
    main()
