#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成点播 v22（子任务C）：
  1. 从 v21 双端配置移除 242 个确认坏源（无内置类名 + 无自带 jar，加载必失败）
  2. 坏源完整信息写入隔离区 reports/quarantine_20261202.json（先隔离不硬删，可回滚）
  3. 壁纸换成科幻纯色渐变库 wallpapers_new/
  4. 保留豆瓣第一定律 + 7 平台源位置 + 其它字段完全不动
  5. 输出 vod_fongmi_v22.json / vod_tvbox_v22.json

三次检测机制：坏源进入隔离区后，freeze_source.py 状态机每轮探活，
连续 3 次仍失败（fail_streak>=3）则标记 frozen=true，后续生成脚本跳过；
确认无用的坏源已在本版移除，隔离区仅作回滚备份。

用法: python tools/build_v22.py
"""
import json
import os
import shutil
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'output')
REPORTS = os.path.join(ROOT, 'reports')

WALLPAPER = 'https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/wallpapers_new/01-nebula-blue.jpg'


def load(p):
    return json.load(open(p, encoding='utf-8'))


def main():
    recheck = load('/tmp/recheck.json') if os.path.isfile('/tmp/recheck.json') else None
    if not recheck:
        # 从环境/隔离清单重建：读 csp_quarantine + all_classes
        raise SystemExit('缺少 /tmp/recheck.json，请先运行复核')

    bad_apis = {s['api'] for s in recheck['still_bad']}
    rescued_apis = {s['api'] for s in recheck['rescued']}
    ts = datetime.now().isoformat(timespec='seconds')

    quarantine = {
        'generated': ts,
        'reason': '类名缺失（内置jar+vox.jar+自带jar均无）+ 无法加载 → 从v22移除；保留完整信息供回滚',
        'bad_api_count': len(bad_apis),
        'rescued_api_count': len(rescued_apis),
        'detection_policy': '进入隔离区后 freeze_source.py 每轮探活，连续3次失败(fail_streak>=3)标记frozen，长期无用则彻底清理',
        'sites': [],
    }

    summary = {}
    for variant in ('fongmi', 'tvbox'):
        src = os.path.join(OUT, f'vod_{variant}_v21.json')
        d = load(src)
        sites = d['sites']
        removed = [s for s in sites if s.get('api') in bad_apis]
        kept = [s for s in sites if s.get('api') not in bad_apis]

        # 记录隔离（含来源版本）
        for s in removed:
            quarantine['sites'].append({**s, '_from': variant, '_quarantined_at': ts})

        d['sites'] = kept
        d['wallpaper'] = WALLPAPER
        d['name'] = d.get('name', 'maoTV') + ' v22' if 'v22' not in str(d.get('name', '')) else d['name']

        dst = os.path.join(OUT, f'vod_{variant}_v22.json')
        json.dump(d, open(dst, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

        summary[variant] = {
            'before': len(sites), 'after': len(kept), 'removed': len(removed),
            'first_site': kept[0].get('name') if kept else '?',
            'douban_first': 'Douban' in str(kept[0].get('api')) if kept else False,
            'wallpaper': d['wallpaper'],
        }
        print(f'[{variant}] {len(sites)} → {len(kept)} (移除{len(removed)}) 豆瓣第一={summary[variant]["douban_first"]}')

    # 隔离区去重（双端重复 api 保留一条站点信息）
    seen = set()
    uniq = []
    for s in quarantine['sites']:
        key = (s.get('api'), s.get('name'))
        if key not in seen:
            seen.add(key)
            uniq.append(s)
    quarantine['sites'] = uniq
    quarantine['quarantined_site_count'] = len(uniq)
    qpath = os.path.join(REPORTS, 'quarantine_20261202.json')
    json.dump(quarantine, open(qpath, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

    # 报告
    lines = ['# 点播 v22 生成报告', '',
             f'- 生成时间：{ts}',
             '- 目标：移除确认坏源 + 换科幻渐变壁纸 + 保留豆瓣第一', '',
             '## 复核依据', '',
             f'- 内置 jar + 完整 vox.jar（1.9MB，89类）+ 自带 jar 合并后共 {len(recheck["all_classes"])} 个真实 spider 类',
             f'- 原判 274 坏源中：**{len(recheck["rescued"])} 个误杀**（类名在 vox.jar 中存在，已救回保留）',
             f'- 确认坏源：**{len(bad_apis)} 个唯一 api**（无内置类名 + 无自带 jar → 加载必失败）', '',
             '## 双端结果', '',
             '| 端 | v21 | v22 | 移除 | 豆瓣第一 |', '|---|---:|---:|---:|---|']
    for k, v in summary.items():
        lines.append(f'| {k} | {v["before"]} | {v["after"]} | {v["removed"]} | {"✅" if v["douban_first"] else "❌"} |')
    lines += ['', '## 壁纸', '',
              f'- 从单调实景照 → 科幻纯色渐变：`{WALLPAPER}`',
              '- 9 张主题（星云蓝/极光绿/赛博紫/星海粉/熔岩橙/冰川青/午夜靛/曙光金/矩阵墨），1920×1080，共 364KB（旧 3.1MB）', '',
              '## 隔离区（先隔离不硬删）', '',
              f'- `reports/quarantine_20261202.json`：{len(uniq)} 条完整站点信息，可回滚',
              '- 三次检测机制：坏源入隔离区后 `freeze_source.py` 每轮探活，连续 3 次失败(fail_streak≥3)标记 frozen，长期无用再彻底清理', '',
              '## 版本', '',
              '- 点播 v22（本版）；直播仍 v13 不动',
              '- 地址：FongMi `.../output/vod_fongmi_v22.json` · TVBox `.../output/vod_tvbox_v22.json`（不带 @main）']
    open(os.path.join(REPORTS, 'v22生成报告_20261202.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('\n报告: reports/v22生成报告_20261202.md')
    print(f'隔离区: reports/quarantine_20261202.json ({len(uniq)} 条)')


if __name__ == '__main__':
    main()
