#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
降权保留池（P1-2）。呼应 P0-1 csp 隔离的兜底：
  csp 类名门禁会隔离坏源，但隔离后若某类能力（如搜索源）骤减甚至变空，
  会导致「搜不到」。本工具从隔离清单按优先级回补候选到配置末尾并标记 ⚠️，
  走候选→实测→发布流程，不硬删、可回滚、不覆盖正式配置。

回补优先级（越靠前越优先回补）：
  1. suspicious 灰区（自带 jar，可能可用）
  2. bad 中 searchable=1（搜索能力，直接关系到「搜不到」）
  3. bad 中其他（按原 idx 顺序）

用法:
    python tools/demote_pool.py   # 生成候选配置 + 报告
    python tools/demote_pool.py --min-search 5 --max-restore 20
产物:
    reports/candidate_restored.json    回补后的候选配置（供实测）
    reports/demote_pool_report.md      决策报告
"""
import argparse
import json
import os
import shutil
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_json(path):
    return json.load(open(path, encoding='utf-8'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--config', default=os.path.join(ROOT, 'output', 'vod_fongmi_v21.json'))
    ap.add_argument('--quarantine', default=os.path.join(ROOT, 'output', 'csp_quarantine.json'))
    ap.add_argument('--min-search', type=int, default=5, help='搜索源低于此数则触发回补')
    ap.add_argument('--max-restore', type=int, default=20, help='最多回补多少个候选')
    args = ap.parse_args()

    cfg = load_json(args.config)
    q = load_json(args.quarantine)
    sites = cfg.get('sites', [])
    existing_apis = {s.get('api') for s in sites}
    searchable_now = sum(1 for s in sites if s.get('searchable') == 1)

    # 构建回补候选池（去重、排除已在配置中的）
    pool = []
    for item in q.get('suspicious', []):
        if item.get('api') not in existing_apis:
            pool.append((0, item, '灰区(自带jar)'))
    for item in q.get('bad', []):
        if item.get('api') not in existing_apis:
            prio = 1 if item.get('searchable') == 1 else 2
            pool.append((prio, item, '坏源-搜索' if prio == 1 else '坏源-普通'))
    pool.sort(key=lambda x: (x[0], x[1].get('idx', 9999)))

    # 判定是否触发回补
    need = max(0, args.min_search - searchable_now)
    triggered = searchable_now < args.min_search
    restore_n = min(need if triggered else 0, args.max_restore, len(pool))

    restored = []
    cfg2 = json.loads(json.dumps(cfg))  # deep copy
    for prio, item, tag in pool[:restore_n]:
        # 从原始配置找不到该 api（它已被隔离），用隔离清单信息 + 保守字段重建
        new_site = {
            'key': item.get('key') or item.get('class') or 'restored',
            'name': '⚠️ ' + (item.get('name') or item.get('class') or '恢复候选'),
            'type': 3,
            'api': item.get('api'),
            'searchable': 1 if prio <= 1 else 0,
            'changeable': 0,
            '_restored_tag': tag,
            '_restored_reason': '降权保留池回补，需真机实测确认可用后再转正',
        }
        cfg2['sites'].append(new_site)
        restored.append({'name': new_site['name'], 'api': item.get('api'), 'tag': tag})

    # 写候选配置（不覆盖正式）
    cand = os.path.join(ROOT, 'reports', 'candidate_restored.json')
    json.dump(cfg2, open(cand, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

    # 报告
    lines = [
        '# 降权保留池决策报告', '',
        f'- 生成时间：{datetime.now().isoformat(timespec="seconds")}',
        f'- 当前配置：{os.path.basename(args.config)}',
        f'- 当前站点数：{len(sites)} · 可搜索源：{searchable_now}（阈值 {args.min_search}）',
        f'- 回补触发：{"是" if triggered else "否"} · 本次回补：{restore_n} 个',
        f'- 候选输出：`reports/candidate_restored.json`（{len(cfg2["sites"])} 站点）', '',
        '## 判定', '',
    ]
    if triggered:
        lines += [
            f'- ⚠️ 可搜索源 {searchable_now} < {args.min_search}，触发回补。',
            '- 回补项已加 `⚠️` 前缀 + `_restored_tag`，排在配置末尾，不影响原有排序。',
            '- **必须真机实测**：能从搜索框搜到内容、能进详情播放，才可转正；否则维持隔离。',
        ]
    else:
        lines += ['- ✅ 可搜索源充足，无需回补。隔离清单保持不变。']
    lines += ['', '## 回补候选', '']
    if restored:
        lines += [f'| 名称 | api | 来源 |', '|---|---|---|']
        lines += [f'| {r["name"]} | `{r["api"]}` | {r["tag"]} |' for r in restored]
    else:
        lines += ['- 无']
    lines += ['', '## 池统计', '',
              f'- 灰区(suspicious)：{sum(1 for p in pool if p[0]==0)}',
              f'- 坏源-搜索(bad+searchable)：{sum(1 for p in pool if p[0]==1)}',
              f'- 坏源-普通(bad)：{sum(1 for p in pool if p[0]==2)}',
              f'- 已排除{len(existing_apis)}个仍在配置中的 api（避免重复回补）']
    open(os.path.join(ROOT, 'reports', 'demote_pool_report.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')

    print('\n'.join(lines[:7]))
    print(f'\n候选配置: {cand}')


if __name__ == '__main__':
    main()
