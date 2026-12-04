#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""直播源广告捕集器 v2：以「台标缺失」为主判据。

判据来源（2026-12-04 用户实测经验）：
  「此类广告最显著的区别就是没有台标，整个页面都是广告内容」
  —— 台标是频道恒定的叠加物，医疗/购物广告是满屏图文，通常没有台标。

实现：
  1. 每次采样，对画面**四个角**各取一块 8×8 灰度指纹，外加整帧指纹与三项特征
     （红字占比 / 边缘密度 / 帧间运动量），并存一张缩略图。
  2. 事后由 analyze_ad_frames.py 以「同频道多数样本」为基准：
     四角都与基准显著不一致 → 无台标 → 广告嫌疑。
     （用多数样本自校准，避免不同频道台标位置/样式不同的问题）
  3. 只花几十 MB 磁盘存缩略图，换来全程可回溯，不必在采样时猜。

用法（常驻，3 小时）：
  python tools/watch_live_ads.py --groups 央视,卫视 --lines 99 --rounds 18 --interval 600
产物：
  work/adwatch/samples.csv   每采样一行的特征与指纹
  work/adwatch/thumbs/       每采样一张缩略图（192×108）
  work/adwatch/watch.log
"""
import argparse
import concurrent.futures as cf
import csv
import datetime
import io
import os
import subprocess
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, '..', 'work', 'adwatch')
THUMBS = os.path.join(OUT, 'thumbs')
CSV_PATH = os.path.join(OUT, 'samples.csv')
LOG_PATH = os.path.join(OUT, 'watch.log')
WORKERS = 6

_log_lock = threading.Lock()


def log(msg):
    ts = datetime.datetime.now().strftime('%H:%M:%S')
    line = f'[{ts}] {msg}'
    with _log_lock:
        print(line, flush=True)
        try:
            with io.open(LOG_PATH, 'a', encoding='utf-8') as f:
                f.write(line + '\n')
        except Exception:
            pass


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


# 子进程：抓帧 → 四角指纹 + 特征 + 缩略图。PyAV 挂死可被 timeout 杀掉。
PROBE_PY = r'''
import av, sys, json
url, thumb = sys.argv[1], sys.argv[2]
res = {"ok": False}
try:
    import numpy as np
    c = av.open(url, options={'rw_timeout': '5000000', 'stimeout': '5000000'})
    frames = []
    for f in c.decode(video=0):
        frames.append(f.to_ndarray(format='rgb24'))
        if len(frames) >= 2:
            break
    c.close()
    if not frames:
        print(json.dumps(res)); sys.exit(0)
    a = frames[0].astype(np.int16)
    h, w = a.shape[:2]
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    red = ((r > 150) & (g < 90) & (b < 90)).mean()
    gray = (0.299 * r + 0.587 * g + 0.114 * b)
    edge = (np.abs(np.diff(gray, axis=1)).mean() + np.abs(np.diff(gray, axis=0)).mean()) / 2
    motion = float(np.abs(frames[-1].astype(np.int16) - a).mean()) if len(frames) > 1 else 0.0

    def block(x0, y0, x1, y1):
        """8x8 灰度均值池化 → 128 位十六进制串（每像素 4bit）"""
        sub = gray[int(y0*h):int(y1*h), int(x0*w):int(x1*w)]
        if sub.size == 0:
            return "0" * 128
        ys = np.linspace(0, sub.shape[0], 9).astype(int)
        xs = np.linspace(0, sub.shape[1], 9).astype(int)
        out = []
        for i in range(8):
            for j in range(8):
                y1i = ys[i+1] if ys[i+1] > ys[i] else ys[i] + 1
                x1i = xs[j+1] if xs[j+1] > xs[j] else xs[j] + 1
                cell = sub[ys[i]:y1i, xs[j]:x1i]
                v = int(cell.mean()) if cell.size else 0
                out.append("%x" % max(0, min(15, v // 16)))
        return "".join(out)
    res.update(ok=True, w=int(w), h=int(h),
               red=round(float(red), 4), edge=round(float(edge), 2),
               motion=round(float(motion), 2),
               TL=block(0.0, 0.0, 0.26, 0.22), TR=block(0.74, 0.0, 1.0, 0.22),
               BL=block(0.0, 0.78, 0.26, 1.0), BR=block(0.74, 0.78, 1.0, 1.0),
               FULL=block(0.0, 0.0, 1.0, 1.0))
    try:
        from PIL import Image
        Image.fromarray(frames[0].astype('uint8')).resize((192, 108)).save(thumb, quality=70)
        res["thumb"] = True
    except Exception:
        res["thumb"] = False
except Exception as e:
    res["err"] = str(e)[:60]
print(json.dumps(res))
'''


def probe(item):
    import json
    grp, ch, idx, url, thumb = item
    try:
        p = subprocess.run([sys.executable, '-c', PROBE_PY, url, thumb],
                           capture_output=True, timeout=22)
        out = p.stdout.decode('utf-8', 'replace').strip().splitlines()
        d = json.loads(out[-1]) if out else {'ok': False}
    except subprocess.TimeoutExpired:
        d = {'ok': False, 'err': 'timeout'}
    except Exception as e:
        d = {'ok': False, 'err': str(e)[:40]}
    d.update(group=grp, channel=ch, line=idx, url=url)
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--txt', default='live/iptv_merged_v20.txt')
    ap.add_argument('--groups', default='央视,卫视')
    ap.add_argument('--lines', type=int, default=99)
    ap.add_argument('--rounds', type=int, default=18)
    ap.add_argument('--interval', type=int, default=600)
    args = ap.parse_args()

    os.makedirs(THUMBS, exist_ok=True)
    groups, order = parse_txt(os.path.join(ROOT, args.txt))
    want = set(g.strip() for g in args.groups.split(',') if g.strip())
    targets = []
    for g, c in order:
        if g not in want:
            continue
        for i, u in enumerate(groups[g][c][:args.lines], 1):
            targets.append((g, c, i, u))

    log(f'=== 广告捕集 v2（台标判据）启动 === {len(targets)} 条线路，{args.rounds} 轮 × {args.interval}s')
    new = not os.path.exists(CSV_PATH)
    fcsv = io.open(CSV_PATH, 'a', encoding='utf-8-sig', newline='')
    cw = csv.writer(fcsv)
    if new:
        cw.writerow(['时间', '分组', '频道', '线路', 'red', 'edge', 'motion',
                     'TL', 'TR', 'BL', 'BR', 'FULL', '缩略图', '地址'])

    for r in range(args.rounds):
        t0 = time.time()
        stamp = datetime.datetime.now()
        tag = stamp.strftime('%m%d_%H%M')
        items = []
        for g, c, i, u in targets:
            safe = f"{tag}_{g}_{c}_L{i}".replace('/', '_').replace(' ', '').replace('|', '_')
            items.append((g, c, i, u, os.path.join(THUMBS, safe + '.jpg')))
        results = []
        with cf.ThreadPoolExecutor(max_workers=WORKERS) as ex:
            for d in ex.map(probe, items):
                results.append(d)
        ok = 0
        for d in results:
            if d.get('ok'):
                ok += 1
            cw.writerow([stamp.strftime('%Y-%m-%d %H:%M:%S'), d['group'], d['channel'], d['line'],
                         d.get('red', ''), d.get('edge', ''), d.get('motion', ''),
                         d.get('TL', ''), d.get('TR', ''), d.get('BL', ''), d.get('BR', ''),
                         d.get('FULL', ''), 1 if d.get('thumb') else 0, d['url']])
        fcsv.flush()
        log(f'第 {r+1}/{args.rounds} 轮 完成 {time.time()-t0:.0f}s，可用 {ok}/{len(targets)}')
        if r < args.rounds - 1:
            time.sleep(max(0, args.interval - (time.time() - t0)))

    fcsv.close()
    log('=== 采样结束，等 analyze_ad_frames.py 分析 ===')


if __name__ == '__main__':
    main()
