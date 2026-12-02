#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
科幻渐变壁纸生成器（子任务A）。用户反馈现有9张实景照片单调不好看，
改用科幻/纯色渐变风格：竖向线性渐变 + 径向光晕 + 稀疏星点，
体积更小（几十KB vs 几百KB）、耐看、电视端不抢内容注意力。

生成 9 张 1920x1080 JPG + index.json（FongMi/TVBox 壁纸库格式）。
不依赖外部图片，纯 PIL 生成，可复现。

用法:
    python tools/gen_wallpapers.py --out wallpapers_new
"""
import argparse
import json
import math
import os
import random
from datetime import datetime

from PIL import Image, ImageDraw, ImageFilter

W, H = 1920, 1080

# (文件名, 中文名, 顶部色, 底部色, 光晕色, 星点密度)
THEMES = [
    ('01-nebula-blue',   '星云蓝',   (10, 20, 55),   (30, 80, 140),  (80, 160, 230), 0.00035),
    ('02-aurora-green',  '极光绿',   (8, 30, 40),    (20, 100, 90),   (80, 220, 180), 0.00030),
    ('03-cyber-purple',  '赛博紫',   (25, 10, 50),   (90, 40, 130),   (180, 100, 230),0.00040),
    ('04-stellar-pink',  '星海粉',   (40, 15, 45),   (130, 50, 100),  (240, 140, 190),0.00035),
    ('05-magma-orange',  '熔岩橙',   (45, 15, 10),   (150, 70, 30),   (255, 160, 80), 0.00025),
    ('06-glacier-cyan',  '冰川青',   (8, 35, 45),    (30, 120, 140),  (120, 220, 240),0.00030),
    ('07-midnight-indigo','午夜靛',  (12, 12, 40),   (50, 50, 120),   (110, 130, 220),0.00045),
    ('08-dawn-gold',     '曙光金',   (40, 30, 15),   (140, 110, 50),  (255, 210, 120),0.00025),
    ('09-matrix-dark',   '矩阵墨',   (8, 12, 12),    (25, 45, 40),    (90, 200, 150), 0.00035),
]


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def make_wallpaper(theme, seed):
    fn, name, top, bottom, glow, star_density = theme
    rng = random.Random(seed)
    # 1. 竖向渐变（逐行，高效）
    img = Image.new('RGB', (W, H))
    px = img.load()
    for y in range(H):
        t = y / (H - 1)
        # 轻微 S 曲线让过渡更自然
        tt = t * t * (3 - 2 * t)
        c = lerp(top, bottom, tt)
        for x in range(W):
            px[x, y] = c
    # 2. 径向光晕（叠加层，柔和）
    glow_layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow_layer)
    gx, gy = int(W * rng.uniform(0.25, 0.75)), int(H * rng.uniform(0.2, 0.6))
    for r in range(500, 0, -12):
        alpha = int(18 * (1 - r / 500) ** 1.5)
        gd.ellipse([gx - r, gy - r, gx + r, gy + r], fill=(*glow, alpha))
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(40))
    img = Image.alpha_composite(img.convert('RGBA'), glow_layer).convert('RGB')
    # 3. 稀疏星点（上半部更密）
    draw = ImageDraw.Draw(img)
    n = int(W * H * star_density)
    for _ in range(n):
        x = rng.randint(0, W - 1)
        y = rng.randint(0, int(H * 0.75))
        brightness = rng.uniform(0.35, 1.0)
        if brightness > 0.7:
            draw.ellipse([x, y, x + 1, y + 1], fill=tuple(int(glow[i] * brightness + 200 * (1 - brightness)) for i in range(3)))
    # 4. 极淡底部暗角提升文字可读性
    vignette = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vignette)
    for y in range(int(H * 0.7), H):
        alpha = int(40 * (y - H * 0.7) / (H * 0.3))
        vd.line([(0, y), (W, y)], fill=(0, 0, 0, alpha))
    img = Image.alpha_composite(img.convert('RGBA'), vignette).convert('RGB')
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'wallpapers_new'))
    ap.add_argument('--quality', type=int, default=88)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    entries = []
    for i, theme in enumerate(THEMES):
        fn = theme[0] + '.jpg'
        img = make_wallpaper(theme, seed=1000 + i)
        path = os.path.join(args.out, fn)
        img.save(path, 'JPEG', quality=args.quality, optimize=True)
        size = os.path.getsize(path)
        entries.append({
            'name': theme[1],
            'file': fn,
            'url': 'https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/wallpapers_new/' + fn,
            'size': size,
        })
        print(f'  [{i+1}/9] {fn}: {size//1024}KB')

    index = {
        'generated': datetime.now().isoformat(timespec='seconds'),
        'style': '科幻纯色渐变（径向光晕+星点），替换单调实景照片',
        'count': len(entries),
        'wallpapers': entries,
    }
    json.dump(index, open(os.path.join(args.out, 'index.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=2)
    print(f'\n完成：{len(entries)} 张壁纸 + index.json → {args.out}')


if __name__ == '__main__':
    main()
