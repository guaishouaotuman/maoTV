#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按实测结果重排直播合并层「同一频道内的线路顺序」。

排序键（稳定排序，不增不删线路）：
  1) 实测状态：OK > SLOW > FAIL > 未测
  2) 同级内按实测 Mbps 降序（低时延/高带宽优先）
  3) 仍未分出先后的，保持原顺序

为什么不是「速度最快就一定第一」：
  HTTP 实测会因 UA/Referer 误判（CCTV-4 中文国际 curl 全失败但真机能播），
  所以 FAIL 只降到末尾、不删除；真机已验证可播的频道若没有 OK 线路，原序保留。

用法：
  python tools/reorder_live_by_measure.py --csv reports/live_speed_all4_20261204.csv \
      --in live/iptv_merged_v19.txt --out live/iptv_merged_v20.txt
产物：
  <out>.txt / <out>.m3u（同名）+ reports/live_reorder_YYYYMMDD.md
"""
import argparse
import csv
import io
import json
import os
import sys
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RANK = {'OK': 0, 'SLOW': 1, 'FAIL': 2}


def parse_txt(path):
    groups = OrderedDict()      # group -> OrderedDict(chan -> [urls])
    grp = None
    for raw in io.open(path, encoding='utf-8', errors='replace'):
        line = raw.rstrip('\n')
        s = line.strip()
        if not s:
            continue
        if '#genre#' in s:
            grp = s.split(',')[0].strip()
            groups.setdefault(grp, OrderedDict())
            continue
        if ',' not in s:
            continue
        name, url = s.split(',', 1)
        name, url = name.strip(), url.strip()
        if not (name and url):
            continue
        groups.setdefault(grp, OrderedDict()).setdefault(name, []).append(url)
    return groups


def load_measure(csv_paths):
    """多轮实测聚合：(分组,频道,地址) -> (最好状态, 该状态下的最大 Mbps)
    单次采样波动大（同一线路两次测出 2.79 与 0.41），故取多轮最优。"""
    m = {}
    for csv_path in csv_paths:
        if not os.path.exists(csv_path):
            print(f'  跳过不存在的实测文件: {csv_path}')
            continue
        with io.open(csv_path, encoding='utf-8-sig') as f:
            for r in csv.DictReader(f):
                url = (r.get('地址') or '').strip()
                if not url:
                    continue
                try:
                    mbps = float(r.get('Mbps') or 0)
                except ValueError:
                    mbps = 0.0
                k = (r.get('分组', '').strip(), r.get('频道', '').strip(), url)
                st = r.get('状态', '')
                old = m.get(k)
                if old is None:
                    m[k] = (st, mbps)
                else:
                    os_, om = old
                    if RANK.get(st, 3) < RANK.get(os_, 3):
                        m[k] = (st, mbps)
                    elif RANK.get(st, 3) == RANK.get(os_, 3):
                        m[k] = (os_, max(om, mbps))
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--csv', required=True, nargs='+', help='可传多份实测 CSV，按多轮取最优')
    ap.add_argument('--in', dest='inp', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--report-tag', default='')
    args = ap.parse_args()

    src = os.path.join(ROOT, args.inp)
    groups = parse_txt(src)
    meas = load_measure([os.path.join(ROOT, c) for c in args.csv])

    changes, rows = [], []
    total_lines = changed_channels = 0
    for grp, chans in groups.items():
        for ch, urls in chans.items():
            total_lines += len(urls)
            # 保守策略：只把「实测 OK」的线路按 Mbps 降序提到前面；
            # SLOW/FAIL/未测保持原有相对顺序追加在后。
            # 理由：SLOW 可能只有 0.01Mbps（比死链更糟），单次采样也不可靠，
            #       而真机上原首条大概率是能播的，不该被"看起来更快"的线路顶掉。
            ok = []
            rest = []
            for i, u in enumerate(urls):
                st, mbps = meas.get((grp, ch, u), ('', 0.0))
                if st == 'OK':
                    ok.append((-mbps, i, u))
                else:
                    rest.append((i, u))
            new = [u for _, _, u in sorted(ok)] + [u for _, u in rest]
            if new != urls:
                changed_channels += 1
                changes.append((grp, ch, urls[0], new[0],
                                meas.get((grp, ch, urls[0]), ('未测', 0))[0],
                                meas.get((grp, ch, new[0]), ('未测', 0))[0],
                                round(meas.get((grp, ch, new[0]), ('', 0))[1], 2)))
            chans[ch] = new
            rows.append((grp, ch, len(urls)))

    # ---------- 写 txt ----------
    out_txt = os.path.join(ROOT, args.out)
    if not out_txt.endswith('.txt'):
        out_txt += '.txt'
    with io.open(out_txt, 'w', encoding='utf-8', newline='\n') as f:
        for grp, chans in groups.items():
            f.write(f'{grp},#genre#\n')
            for ch, urls in chans.items():
                for u in urls:
                    f.write(f'{ch},{u}\n')

    # ---------- 写 m3u（一 EXTINF 多 URL）----------
    out_m3u = out_txt[:-4] + '.m3u'
    with io.open(out_m3u, 'w', encoding='utf-8', newline='\n') as f:
        f.write('#EXTM3U x-tvg-url="https://epg.pw/xmltv/epg_CN.xml"\n')
        for grp, chans in groups.items():
            for ch, urls in chans.items():
                f.write(f'#EXTINF:-1 tvg-name="{ch}" group-title="{grp}",{ch}\n')
                for u in urls:
                    f.write(u + '\n')

    # ---------- 报告 ----------
    import datetime
    stamp = datetime.date.today().strftime('%Y%m%d')
    p = os.path.join(ROOT, 'reports', f'直播源重排{("_" + args.report_tag) if args.report_tag else ""}_{stamp}.md')
    md = [f'# 直播源按实测重排 {stamp}', '',
          f'- 输入：`{args.inp}`　实测：{args.csv}',
          f'- 输出：`{os.path.relpath(out_txt, ROOT)}` / `{os.path.relpath(out_m3u, ROOT)}`',
          f'- 频道 {len(rows)} 个 / 线路 {total_lines} 条；**首条发生变化的频道 {changed_channels} 个**',
          '- 排序键：**仅实测 OK 的线路按 Mbps 降序前置**，其余（SLOW/FAIL/未测）保持原序；不增不删',
          '- **不增不删线路**；FAIL 只沉底，不删除（HTTP 探测有 UA 误判，真机为准）', '',
          '## 首条变化的频道', '',
          '| 分组 | 频道 | 原首条状态 | 新首条状态 | 新首条 Mbps |', '|---|---|---|---|---|']
    for grp, ch, old, new, ost, nst, nmb in changes:
        md.append(f'| {grp} | {ch} | {ost} | {nst} | {nmb} |')
    md += ['', '## 说明', '',
           '- 新首条即 TVBox/FongMi 首切播放的线路，直接决定"首切命中"体验。',
           '- 若某频道全部线路实测 FAIL 但真机可播（UA 分流），其首条保持不变。']
    io.open(p, 'w', encoding='utf-8', newline='\n').write('\n'.join(md) + '\n')

    print(f'频道 {len(rows)}，线路 {total_lines}，首条变化 {changed_channels}')
    print(f'txt: {out_txt}')
    print(f'm3u: {out_m3u}')
    print(f'报告: {p}')


if __name__ == '__main__':
    main()
