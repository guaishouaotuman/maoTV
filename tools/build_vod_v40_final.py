#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""重建 v40（正式发版候选）。

基线：v39（183 站，远端已发布版本）。
变更：
  剔除 26 站 = 猫眼资源 + 25 个实证死源（type1 五源 0/3 命中；type3 二十源三通道全失败）
  恢复 1 站 = 爱奇艺资源站（门禁赌博规则已拆 HARD/SOFT，ly### 系列降为告警）
  新增 1 站 = 巨量资源（本轮实测 6/6 命中 1157ms，vod_play_url 直给 m3u8 + TS 分片可取）
  183 - 26 + 1 = 158 站

排序规则（2026-12-10 用户指示）：
  首屏门户站绝对位置不动（🔍豆瓣 + 🏆360 + 🌀×8 = 索引 0-9）
  尾部门户/官方站相对顺序不动（🏆×6 + 🌀×6 = 原索引 169-182）
  其余采集源按实测耗时与命中率重排（提权），压入首屏与尾部之间
"""
import io
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 26 个剔除项（key）
DROP = {
    '猫眼资源',            # 实机可看板块不可播；门禁播放地址 0/0B
    'site_mwek9i4l1p0tt',  # 闪电资源 0/3
    'site_mwekapidnvcvu',  # 丫丫资源 0/3
    '无尽资源',            # 0/3，且 403
    '天涯采集',            # 0/3
    'jisu',                # 极速资源 0/3，且 403
    'drpy_js_美视网', 'drpy_js_TVB云播', 'drpy_js_Fun4K', 'drpy_js_皮皮鸭',
    'drpy_js_996影视', 'drpy_js_有声小说', '有声小说js', 'drpy_js_量子资源',
    'drpy_js_NY影院', 'dr_童趣', 'drpy_js_童趣', 'drpy_js_有声小说吧',
    'drpy_js_4K电影网', 'drpy_js_KOK影院', '妮可动漫', 'drpy_js_喵次元',
    'drpy_js_NT动漫', 'drpy_js_Anime1动畫', 'drpy_js_美剧网', 'csp_qiumi',
}

# 采集源提权顺序（依据 reports/latency_probe_20261210.md 与本轮巨量实测）
PRIORITY = [
    'juliang',              # 巨量 1157ms 6/6 · 直给 m3u8
    'suonizy',              # 索尼 1364ms 3/3
    'ffzy',                 # 非凡 1421ms 3/3
    'taopian',              # 淘片 3776ms 3/3
    'mdzy',                 # 魔都 3967ms 2/3 · 用户截图证实
    '爬虫影视',              # 爬虫 2609ms 1/3
    '爱奇艺资源站',           # 恢复 · 用户实机可播（片头贴片广告）
    '金鹰资源',              # 1/3 慢源，保持原相对顺序
    '速播资源',
    'site_mwekdvp9jrvf5',   # 豪华
    '火狐',
    'yinghua',              # 樱花
]

ANCHOR_PREFIX = ('🔍 ', '🏆 ', '🌀 ')
HEAD_LOCK = 10  # 首屏门户站数量


def main():
    src = os.path.join(ROOT, 'output', 'vod_fongmi_v39.json')
    d = json.load(open(src, encoding='utf-8'))
    all_sites = d['sites']
    print(f'v39 基线：{len(all_sites)} 站')

    # 巨量配置取自 v41（categories 已剔除 3 个空分类）
    jul = None
    v41 = json.load(open(os.path.join(ROOT, 'output', 'vod_fongmi_v41.json'), encoding='utf-8'))
    for s in v41['sites']:
        if s.get('key') == 'juliang':
            jul = s
            break
    assert jul, 'v41 中未找到 juliang 配置'

    # 1) 剔除
    kept = [s for s in all_sites if s['key'] not in DROP]
    dropped = [s for s in all_sites if s['key'] in DROP]
    print(f'剔除 {len(dropped)} 站 → 剩 {len(kept)}')
    assert len(dropped) == len(DROP), f'剔除数不符：{len(dropped)} vs {len(DROP)}'

    # 2) 新增巨量（若基线已有则跳过）
    if not any(s['key'] == 'juliang' for s in kept):
        kept.append(jul)
        print('新增 巨量资源')
    print(f'合计 {len(kept)} 站')

    # 3) 排序：首屏锁定 + 采集源提权 + 尾部锚点保持
    anchors = [s for s in kept if s['name'][:2] in ANCHOR_PREFIX]
    head = anchors[:HEAD_LOCK]
    tail = anchors[HEAD_LOCK:]
    anchor_keys = {s['key'] for s in anchors}
    movers = [s for s in kept if s['key'] not in anchor_keys]

    rank = {k: i for i, k in enumerate(PRIORITY)}
    movers_sorted = sorted(movers, key=lambda s: (rank.get(s['key'], 10_000), kept.index(s)))
    ordered = head + movers_sorted + tail

    assert len(ordered) == len(kept), '排序后站点数不符'
    assert {s['key'] for s in ordered} == {s['key'] for s in kept}, '排序前后站点集合不符'

    d['sites'] = ordered
    d['name'] = ('maoTV 精品主库 v40（158 站·搜索 158·剔猫眼与 25 实证死源·'
                 '恢复爱奇艺资源站·并入巨量资源·首屏门户站不动）')

    out = json.dumps(d, ensure_ascii=False, separators=(',', ':'))
    for f in ('output/vod_fongmi_v40.json', 'output/vod_tvbox_v40.json'):
        io.open(os.path.join(ROOT, f), 'w', encoding='utf-8', newline='').write(out)

    print(f'\n写出 158 站双端文件')
    print('\n=== 前 20 位 ===')
    for i, s in enumerate(ordered[:20]):
        mark = s['name'][:2] if s['name'][:2] in ANCHOR_PREFIX else '  '
        print(f'{i:3} {mark} {s["name"]}')
    print('\n=== 尾部 14 位 ===')
    for i, s in enumerate(ordered[-14:], start=len(ordered) - 14):
        print(f'{i:3} {s["name"]}')


if __name__ == '__main__':
    main()
