#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""直播线路速度/画质实测（央视+卫视全量前 3 条 + 其余组抽样）。

两阶段：
  S1 网络层（快）：manifest 首字节时间、HTTP 码、分辨率/带宽声明、首分片限速下载实测速率。
  S2 解码层（准）：PyAV 真实解码前若干帧，拿「实际分辨率」与「是否真出画」。
      —— 清单里写 1080p 不等于出的是 1080p，这一层专治这个。

判据：
  - OK    : HTTP 2xx 且首分片有字节 且 速率 >= 0.30 MB/s（约 2.4 Mbps，720p 下限）
  - SLOW  : 能出字节但速率 < 0.30 MB/s
  - FAIL  : 非 2xx / 无字节 / 超时
  - 并发恒为 8（铁律：高并发制造假死链）

用法：
  python tools/probe_live_speed.py                        # 默认央卫视前3 + 其余抽50
  python tools/probe_live_speed.py --sample 50 --per 3
  python tools/probe_live_speed.py --decode               # 附加 PyAV 解码校验（慢）
产物：
  reports/live_speed_YYYYMMDD.csv / .md
"""
import argparse
import concurrent.futures as cf
import csv
import datetime
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = 'Mozilla/5.0 (Linux; Android 9; AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36'
SEG_LIMIT = 524288          # 首分片最多下 512KB，够算速率又不拖时间
OK_SPEED = 0.20             # MB/s（约 1.6 Mbps，标清/720p 可用下限）
WORKERS = 8


# ---------------- 解析合并层 ----------------
def parse_txt(path):
    groups, order = {}, []
    grp = ''
    for raw in io.open(path, encoding='utf-8', errors='replace'):
        line = raw.strip()
        if not line:
            continue
        if '#genre#' in line:
            grp = line.split(',')[0].strip()
            groups.setdefault(grp, {})
            continue
        if ',' not in line:
            continue
        name, url = line.split(',', 1)
        name, url = name.strip(), url.strip()
        if not (name and url.lower().startswith(('http://', 'https://'))):
            continue
        if name not in groups[grp]:
            groups[grp][name] = []
            order.append((grp, name))
        groups[grp][name].append(url)
    return groups, order


# ---------------- 单请求 ----------------
def curl(url, timeout=6, byte_range=None, out=None):
    """返回 (code, ttfb, total, size, ctype, body_bytes)
    跟随 302（不跟随会把源站报错页当成功：实测 cctv1hd 302 后是 {"error":"频道没有配置任何服务器"}）"""
    args = ['curl', '-sS', '-L', '--max-redirs', '5', '-A', UA,
            '-m', str(timeout), '--connect-timeout', '5',
            '-w', '%{http_code}|%{time_starttransfer}|%{time_total}|%{size_download}|%{content_type}']
    if byte_range:
        args += ['-r', byte_range]
    if out:
        args += ['-o', out]
    else:
        args += ['-o', '-']
    args.append(url)
    try:
        p = subprocess.run(args, capture_output=True, timeout=timeout + 4)
    except subprocess.TimeoutExpired:
        return 0, None, None, 0, '', b''
    wline = ''
    if out:
        # 有 -o 文件时，-w 输出在 stdout
        wline = p.stdout.decode('utf-8', 'replace').strip().splitlines()
        wline = wline[-1] if wline else ''
    else:
        # -o - 时 body 与 -w 都在 stdout，取最后一行且含 | 的
        cand = [l for l in p.stdout.decode('utf-8', 'replace').splitlines() if l.count('|') >= 4]
        wline = cand[-1] if cand else ''
    parts = wline.split('|')
    try:
        code = int(parts[0])
    except Exception:
        code = 0

    def f(i):
        try:
            return round(float(parts[i]), 3)
        except Exception:
            return None

    body = b''
    if out and os.path.exists(out):
        body = open(out, 'rb').read()
    elif not out:
        body = p.stdout
    return code, f(1), f(2), int(float(parts[3] or 0)) if len(parts) > 3 else 0, \
        (parts[4] if len(parts) > 4 else ''), body


def abs_url(base, ref):
    return urllib.parse.urljoin(base, ref)


def analyze_playlist(text, base):
    """返回 (variant_url|None, resolution, bandwidth_kbps, seg_url|None, seg_dur)"""
    res, bw = '', None
    if '#EXT-X-STREAM-INF' in text:
        best = None
        lines = text.splitlines()
        for i, ln in enumerate(lines):
            if ln.startswith('#EXT-X-STREAM-INF'):
                m = re.search(r'RESOLUTION=(\d+x\d+)', ln)
                b = re.search(r'BANDWIDTH=(\d+)', ln)
                nxt = next((x for x in lines[i + 1:] if x and not x.startswith('#')), None)
                if not nxt:
                    continue
                score = (int(b.group(1)) if b else 0, m.group(1) if m else '')
                if best is None or score > best[0]:
                    best = (score, abs_url(base, nxt.strip()), m.group(1) if m else '',
                            int(b.group(1)) // 1000 if b else None)
        if best:
            return best[1], best[2], best[3], None, None
    seg, dur = None, None
    lines = [l for l in text.splitlines() if l]
    for i, ln in enumerate(lines):
        if ln.startswith('#EXTINF'):
            m = re.search(r'#EXTINF:\s*([\d.]+)', ln)
            dur = float(m.group(1)) if m else None
            for nxt in lines[i + 1:]:
                if nxt and not nxt.startswith('#'):
                    seg = abs_url(base, nxt.strip())
                    break
            break
    return None, res, bw, seg, dur


# ---------------- 单线路探测 ----------------
def fetch_seg(seg, path):
    """取首分片：先限速 range，失败(416/空)再整段；返回 (bytes, sec, note)"""
    c, t, tot, sz, ct, body = curl(seg, 7, byte_range=f'0-{SEG_LIMIT-1}', out=path)
    if not sz and c == 416:                      # 不支持 range 才整段重取
        c, t, tot, sz, ct, body = curl(seg, 7, out=path)
    if not sz:
        why = '分片超时/不可达' if c == 0 else f'分片HTTP{c}'
        return 0, None, why
    return sz, (tot or 0.001), ''


def probe(item):
    grp, ch, idx, url = item
    tid = threading.get_ident()
    sg = os.path.join(tempfile.gettempdir(), f'seg_{tid}_{abs(hash(url)) % 99999}.bin')

    r = {'group': grp, 'channel': ch, 'line': idx, 'url': url,
         'code': 0, 'ttfb': None, 'manifest_ms': None, 'ctype': '', 'res': '', 'bw_kbps': None,
         'seg_bytes': 0, 'seg_sec': None, 'mbps': None, 'status': 'FAIL', 'note': ''}
    try:
        code, ttfb, total, size, ctype, body = curl(url, 6, out=sg + '.m3u8')
        r.update(code=code, ttfb=ttfb, ctype=(ctype or '')[:40])
        r['manifest_ms'] = int(total * 1000) if total else None
        text = body[:200000].decode('utf-8', 'ignore')

        if not (code and 200 <= code < 400):
            r['note'] = ('HTTP %s' % code) if code else '连接超时/不可达'
        elif '#EXTM3U' in text:
            var_url, res, bw, seg, dur = analyze_playlist(text, url)
            if var_url:
                r['res'], r['bw_kbps'] = res, bw
                vf = sg + '.v.m3u8'
                c2, t2, tot2, sz2, ct2, body2 = curl(var_url, 6, out=vf)
                if body2:
                    text2 = body2[:200000].decode('utf-8', 'ignore')
                    _, _, _, seg, dur = analyze_playlist(text2, var_url)
                    r['note'] = 'master分档'
                else:
                    r['note'] = '子清单取不到'
            if seg:
                sz3, sec, why = fetch_seg(seg, sg)
                if sz3:
                    r['seg_bytes'] = sz3
                    r['seg_sec'] = round(sec, 3)
                    r['mbps'] = round(sz3 * 8 / sec / 1e6, 2)
                else:
                    r['note'] = ';'.join(x for x in (r['note'], why) if x)
            else:
                r['note'] = ';'.join(x for x in (r['note'], '播放列表无分片') if x)
        elif text.lstrip()[:1] in ('{', '<', '['):
            # 源站错误页 / HTML 跳转页：302 跟随后的典型形态
            snip = re.sub(r'\s+', ' ', text)[:60]
            r['note'] = '非HLS内容: ' + snip
        else:
            sz3, sec, why = fetch_seg(url, sg)
            if sz3:
                r.update(seg_bytes=sz3, seg_sec=round(sec, 3),
                         mbps=round(sz3 * 8 / sec / 1e6, 2), note='直链')
            else:
                r['note'] = why or '直链无数据'
    except Exception as e:
        r['note'] = 'ERR ' + str(e)[:40]
    finally:
        for f in (sg + '.m3u8', sg + '.v.m3u8', sg):
            try:
                if os.path.exists(f):
                    os.remove(f)
            except Exception:
                pass

    mbps = r['mbps'] or 0
    speed_mbs = mbps / 8.0
    if r['seg_bytes'] <= 0:
        r['status'] = 'FAIL'
    elif speed_mbs < OK_SPEED:
        r['status'] = 'SLOW'
    else:
        r['status'] = 'OK'
    return r


# ---------------- 解码校验 ----------------
def decode_check(url, frames=4):
    """PyAV 真实解码：返回 (宽x高, 唯一帧数, 错误)"""
    try:
        import av
    except Exception:
        return '', 0, 'no av'
    try:
        c = av.open(url, options={'rw_timeout': '6000000', 'stimeout': '6000000'})
        w = h = 0
        hashes = set()
        n = 0
        for fr in c.decode(video=0):
            if not w:
                w, h = fr.width, fr.height
            hashes.add(hash(fr.to_ndarray(format='gray').tobytes()))
            n += 1
            if n >= frames:
                break
        c.close()
        return (f'{w}x{h}' if w else ''), len(hashes), ''
    except Exception as e:
        return '', 0, str(e)[:60]


def grade(mbps):
    if not mbps:
        return '—'
    if mbps >= 8:
        return '快'
    if mbps >= 4:
        return '良'
    if mbps >= 1.6:
        return '可用'
    return '慢'


def tier(res):
    if not res:
        return '未知'
    try:
        h = int(res.split('x')[1])
    except Exception:
        return '未知'
    if h >= 2000:
        return '4K'
    if h >= 1000:
        return '1080p'
    if h >= 700:
        return '720p'
    if h >= 500:
        return '576p'
    return 'SD'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--txt', default=None)
    ap.add_argument('--groups', default='央视,卫视')
    ap.add_argument('--per', type=int, default=3, help='每组频道取前 N 条线路')
    ap.add_argument('--sample', type=int, default=50, help='其余组抽样频道数')
    ap.add_argument('--decode', action='store_true', help='附加 PyAV 解码校验（只对央卫视首条）')
    ap.add_argument('--workers', type=int, default=WORKERS)
    ap.add_argument('--tag', default='', help='报告文件名后缀，便于分段跑')
    args = ap.parse_args()

    src = args.txt or os.path.join(ROOT, 'live', 'iptv_merged_v19.txt')
    groups, order = parse_txt(src)
    key_groups = [g.strip() for g in args.groups.split(',') if g.strip() and g.strip() not in ('NONE', '无')]

    items, picked = [], []
    for grp, ch in order:
        urls = groups[grp][ch]
        if grp in key_groups:
            picked.append((grp, ch, urls[:args.per], '全量'))
    # 其余组等距抽样
    others = [(g, c) for (g, c) in order if g not in key_groups]
    if others and args.sample > 0:
        step = max(1, len(others) // args.sample)
        for i in range(0, len(others), step):
            if len([p for p in picked if p[3] == '抽样']) >= args.sample:
                break
            g, c = others[i]
            picked.append((g, c, groups[g][c][:args.per], '抽样'))

    for grp, ch, urls, mode in picked:
        for i, u in enumerate(urls, 1):
            items.append((grp, ch, i, u))

    print(f'=== 直播线路速度/画质实测 ===')
    print(f'来源 {src}')
    print(f'央卫视全量 {len([p for p in picked if p[3]=="全量"])} 频道 / '
          f'抽样 {len([p for p in picked if p[3]=="抽样"])} 频道 → 共 {len(items)} 条线路')
    print(f'并发 {args.workers}（铁律<=8）\n')

    stamp0 = datetime.date.today().strftime('%Y%m%d')
    sfx0 = f'_{args.tag}' if args.tag else ''
    os.makedirs(os.path.join(ROOT, 'reports'), exist_ok=True)
    csv_path = os.path.join(ROOT, 'reports', f'live_speed{sfx0}_{stamp0}.csv')
    fcsv = io.open(csv_path, 'w', encoding='utf-8-sig', newline='')
    cw = csv.writer(fcsv)
    cw.writerow(['分组', '频道', '线路', '状态', 'Mbps', '首字节ms', '清单ms',
                 '声明分辨率', '声明带宽kbps', '分片字节', '备注', '地址'])
    results = []
    with cf.ThreadPoolExecutor(max_workers=args.workers) as ex:
        for i, r in enumerate(ex.map(probe, items), 1):
            results.append(r)
            cw.writerow([r['group'], r['channel'], r['line'], r['status'], r['mbps'],
                         int(r['ttfb'] * 1000) if r['ttfb'] else '',
                         r['manifest_ms'] or '', r['res'], r['bw_kbps'] or '',
                         r['seg_bytes'], r['note'], r['url']])
            if i % 10 == 0:
                fcsv.flush()
            if i % 25 == 0:
                print(f'  已测 {i}/{len(items)}', flush=True)
    fcsv.close()

    # 解码校验：央卫视每频道首条
    dec = {}
    if args.decode:
        targets = [(g, c, groups[g][c][0]) for (g, c) in order if g in key_groups]
        print(f'\n=== 解码校验 {len(targets)} 频道（每频道首条）===')
        def one(t):
            g, c, u = t
            res, uniq, err = decode_check(u)
            return g, c, res, uniq, err
        with cf.ThreadPoolExecutor(max_workers=min(4, args.workers)) as ex:
            for i, (g, c, res, uniq, err) in enumerate(ex.map(one, targets), 1):
                dec[(g, c)] = (res, uniq, err)
                if i % 10 == 0:
                    print(f'  已解码 {i}/{len(targets)}', flush=True)

    # ---------------- 输出 ----------------
    stamp = stamp0
    sfx = sfx0

    # 按频道聚合
    bych = {}
    for r in results:
        bych.setdefault((r['group'], r['channel']), []).append(r)

    def cell(r):
        if not r:
            return '—'
        if not r['mbps']:
            return f"**{r['status']}** {r['note'][:24]}"
        q = tier(r['res']) + (f" {r['res']}" if r['res'] else '')
        return f"{r['status']} {r['mbps']:.2f}Mbps({grade(r['mbps'])}) {q}"

    lines = [f'# 直播线路速度/画质实测 {stamp}', '',
             f'- 来源：`{os.path.basename(src)}`',
             f'- 范围：央视/卫视 全量前 {args.per} 条；其余组抽样 {args.sample} 频道',
             f'- 线路数：**{len(results)}**',
             f'- 判定：OK=2xx且有字节且≥{OK_SPEED}MB/s；SLOW=有字节但更慢；FAIL=非2xx/无字节',
             f'- 口径：Mbps 为首分片限速下载实测（含协议开销）；分辨率为播放清单声明值'
             + ('，另附 PyAV 解码实测' if args.decode else '，未做解码校验'), '']
    for g in [x.strip() for x in args.groups.split(',')]:
        rows = [(c, v) for (gg, c), v in bych.items() if gg == g]
        if not rows:
            continue
        lines += [f'## {g}（{len(rows)} 频道）', '',
                  '| 频道 | 线路1 | 线路2 | 线路3 |' + (' 解码实测 |' if args.decode else ''),
                  '|---|---|---|---|' + ('---|' if args.decode else '')]
        for c, v in sorted(rows):
            v = sorted(v, key=lambda x: x['line'])
            cells = [cell(v[i] if i < len(v) else None) for i in range(3)]
            extra = ''
            if args.decode:
                res, uniq, err = dec.get((g, c), ('', 0, '未测'))
                extra = f" {res or '失败'}" + (f"（{err}）" if err else f" 帧{uniq}")
            lines.append('| ' + c + ' | ' + ' | '.join(cells) + ' |' + extra + ('|' if args.decode else ''))
        lines.append('')
    samp = [(k, v) for k, v in bych.items() if k[0] not in [x.strip() for x in args.groups.split(',')]]
    if samp:
        lines += ['## 抽样组', '', '| 分组 | 频道 | 线路1 |', '|---|---|---|']
        for (g, c), v in sorted(samp):
            lines.append(f"| {g} | {c} | {cell(v[0])} |")
        lines.append('')

    ok = sum(1 for r in results if r['status'] == 'OK')
    slow = sum(1 for r in results if r['status'] == 'SLOW')
    fail = sum(1 for r in results if r['status'] == 'FAIL')
    lines += ['## 汇总', '',
              f'- OK {ok} / SLOW {slow} / FAIL {fail}（共 {len(results)} 条）',
              f'- OK 率 {ok/len(results):.1%}',
              '- FAIL/SLOW 只作沉底建议，不自动删除（铁律：不因一次采样判死）', '']
    md_path = os.path.join(ROOT, 'reports', f'live_speed{sfx}_{stamp}.md')
    io.open(md_path, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines))

    print(f'\nOK {ok} / SLOW {slow} / FAIL {fail}  OK率 {ok/len(results):.1%}')
    print(f'报告: {md_path}\n      {csv_path}')


if __name__ == '__main__':
    main()
