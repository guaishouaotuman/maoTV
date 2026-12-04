#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""分析广告捕集结果：按「台标缺失」挑出广告嫌疑帧。

原理：
  台标是频道恒定的叠加物（位置、形状、颜色长期不变），而医疗/购物广告是满屏图文、无台标。
  于是对每个频道：
    1. 取该频道全部采样的四角指纹，逐位置求中位数 → 该频道的「台标基准」；
    2. 每个样本与基准算平均差（4bit/像素，0–15 刻度）；
    3. 四个角里**最匹配的那个角**的差值仍很大 → 该帧没有任何一角像台标 → 无台标 → 广告嫌疑。
  用「最匹配的角」而不是固定角，兼容不同频道台标在左上/右上/左下/右下。

用法：
  python tools/analyze_ad_frames.py                     # 默认读 work/adwatch/samples.csv
  python tools/analyze_ad_frames.py --min-samples 5 --threshold 3.0
  python tools/analyze_ad_frames.py --montage 24        # 生成嫌疑帧拼图，便于人工确认
产物：
  work/adwatch/suspects.csv
  work/adwatch/montage_*.jpg（可选）
"""
import argparse
import csv
import io
import os
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, '..', 'work', 'adwatch')
CSV_PATH = os.path.join(OUT, 'samples.csv')
THUMBS = os.path.join(OUT, 'thumbs')
CORNERS = ['TL', 'TR', 'BL', 'BR']


def vec(hexs):
    """128 位十六进制串 → 64 个 4bit 值"""
    if not hexs or len(hexs) < 64:
        return None
    try:
        return [int(c, 16) for c in hexs[:64]]
    except ValueError:
        return None


def load(path):
    rows = []
    with io.open(path, encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            if not r.get('TL'):
                continue
            rows.append(r)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--csv', default=CSV_PATH)
    ap.add_argument('--min-samples', type=int, default=4, help='频道至少这么多有效采样才做基准')
    ap.add_argument('--threshold', type=float, default=3.0, help='四角最小差 > 阈值 判无台标')
    ap.add_argument('--montage', type=int, default=0, help='生成前 N 条嫌疑帧拼图')
    args = ap.parse_args()

    rows = load(args.csv)
    if not rows:
        sys.exit('没有有效采样数据')

    bych = {}
    for r in rows:
        bych.setdefault((r['分组'], r['频道']), []).append(r)

    suspects = []
    covered = 0
    for (g, c), rs in bych.items():
        if len(rs) < args.min_samples:
            continue
        covered += 1
        refs = {}
        for k in CORNERS:
            vs = [vec(r[k]) for r in rs]
            vs = [v for v in vs if v]
            if len(vs) < args.min_samples:
                continue
            refs[k] = [statistics.median(v[i] for v in vs) for i in range(64)]
        if len(refs) < len(CORNERS):
            continue
        for r in rs:
            best = None
            bestk = ''
            for k in CORNERS:
                v = vec(r[k])
                if not v:
                    continue
                d = sum(abs(v[i] - refs[k][i]) for i in range(64)) / 64.0
                if best is None or d < best:
                    best, bestk = d, k
            if best is None:
                continue
            r['_logo_dist'] = round(best, 2)
            r['_best_corner'] = bestk
            if best > args.threshold:
                suspects.append(r)

    suspects.sort(key=lambda r: -r['_logo_dist'])

    out = os.path.join(OUT, 'suspects.csv')
    with io.open(out, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['时间', '分组', '频道', '线路', '台标距离', '最匹配角', 'red', 'edge', 'motion', '地址'])
        for r in suspects:
            w.writerow([r['时间'], r['分组'], r['频道'], r['线路'], r['_logo_dist'],
                        r['_best_corner'], r.get('red'), r.get('edge'), r.get('motion'), r['地址']])

    print(f'有效采样 {len(rows)} 条，覆盖频道 {covered} 个')
    print(f'无台标嫌疑 {len(suspects)} 条 → {out}')
    for r in suspects[:15]:
        print(f"  {r['时间']} {r['分组']}/{r['频道']} L{r['线路']} 台标距离={r['_logo_dist']} red={r.get('red')}")

    if args.montage and suspects:
        try:
            from PIL import Image, ImageDraw
            sel = suspects[:args.montage]
            cols = 4
            rows_n = (len(sel) + cols - 1) // cols
            W, H = 240, 135
            sheet = Image.new('RGB', (W * cols, (H + 16) * rows_n), 'black')
            d = ImageDraw.Draw(sheet)
            import datetime
            for i, r in enumerate(sel):
                safe = f"{datetime.datetime.strptime(r['时间'], '%Y-%m-%d %H:%M:%S').strftime('%m%d_%H%M')}_{r['分组']}_{r['频道']}_L{r['线路']}".replace('/', '_').replace(' ', '').replace('|', '_')
                p = os.path.join(THUMBS, safe + '.jpg')
                if not os.path.exists(p):
                    continue
                im = Image.open(p).resize((W, H))
                x, y = (i % cols) * W, (i // cols) * (H + 16)
                sheet.paste(im, (x, y))
                d.text((x + 3, y + H + 2), f"{r['频道'][:10]} L{r['线路']} d={r['_logo_dist']}", fill=(255, 255, 0))
            mp = os.path.join(OUT, 'montage_suspects.jpg')
            sheet.save(mp, quality=80)
            print(f'拼图: {mp}')
        except Exception as e:
            print('拼图失败:', e)


if __name__ == '__main__':
    main()
