#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v40 → v41：巨量改 type=3 JS 源 + 修复缺依赖引擎 + 剔除 TVBox 实机不可用源。

依据（TVBox 实机，2026-12-11）：
  1) 巨量 type=1 详情页在 TVBox 恒失败（type=1 解析层问题）；改 type=3 后首页/搜索/详情/起播四项通过。
  2) 141 个 type=3 源中，69 个 api 指向 vodlib/lib/drpy2.min.js —— 该目录缺 drpy-core-lite.min.js，
     引擎加载不起来；换 maoystv 完整分发后部分恢复。
  3) Python 源（*.py / py_*）在 TVBox spider 中不执行，实测 26/26 全废。
  4) 其余按两步实机判据（首页是否自有内容 + 分类页是否 404 占位图）裁定。
删除清单由 reports/v41_drop_list.json 提供，本脚本只做装配，不在这里编逻辑。
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'output', 'vod_tvbox_v40.json')
DROP = os.path.join(ROOT, 'reports', 'v41_drop_list.json')
ENGINE = ('https://gh-proxy.org/https://raw.githubusercontent.com/'
          'maoystv/api/refs/heads/main/JS/drpy2.min.js')
EXT = ('https://gh-proxy.org/https://raw.githubusercontent.com/'
       'guaishouaotuman/maoTV/main/drpy/juliang_js.js')
FIX_API = ['vodlib/lib/drpy2.min.js', 'vodlib/libs/js/drpy2.min.js', 'vodlib/js/drpy2.min.js']

cfg = json.load(open(SRC, encoding='utf-8'))
sites = cfg['sites']
drops = set(json.load(open(DROP, encoding='utf-8'))['drop_keys'])
assert 'juliang' not in drops, '巨量改在装配时原位替换，不应进删除清单'

out, fixed = [], 0
for s in sites:
    k = s.get('key')
    if k == 'juliang':
        # 原位把 type=1 巨量换成 type=3 JS 源（位置不变，避免首屏顺序变动）
        out.append({'key': 'juliang_js', 'name': '⚡ 巨量资源', 'type': 3, 'api': ENGINE,
                    'ext': EXT, 'searchable': 1, 'quickSearch': 1, 'changeable': 1,
                    'filterable': 0, 'timeout': 30})
        continue
    if k in drops:
        continue
    if s.get('type') == 3 and any(f in (s.get('api') or '') for f in FIX_API):
        s['api'] = ENGINE
        fixed += 1
    out.append(s)

# 首屏铁律：0=豆瓣、1=360资源
assert out[0].get('key') == '豆瓣' and out[1].get('key') == 'plat_360zy', '首屏门户站被动了'
cfg['sites'] = out

n_t3 = sum(1 for s in out if s.get('type') == 3)
print('sites %d (type3 %d) / parses %d / lives %d / 引擎修复 %d' % (
    len(out), n_t3, len(cfg['parses']), len(cfg['lives']), fixed))
for name in ('vod_tvbox_v41.json', 'vod_fongmi_v41.json'):
    with open(os.path.join(ROOT, 'output', name), 'w', encoding='utf-8') as f:
        json.dump(cfg, f, ensure_ascii=False, indent=1)
print('已写出 output/vod_tvbox_v41.json 与 output/vod_fongmi_v41.json')
