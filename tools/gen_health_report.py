#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
健康状态产物化（P2-1）。参考 mylazily/ziyuanzhan 的机器可读接口：
  把分散健康数据聚合成 6 件套 + 历史快照，供 WorkBuddy 定时任务直接读，
  判断是否该升版、哪些源需要隔离/冻结。

数据源（存在则用，缺失则优雅降级为空）：
  reports/publish_state.json    发布指纹 + 站点/频道计数
  output/csp_quarantine.json    csp 类名门禁（ok/suspicious/bad）
  reports/source_state.json     冻结状态机
  reports/drpy_smoke.json       drpy 烟测
  config/probe.json             参数

产物 reports/health/：
  latest.json       最新综合健康快照
  online.json       在线/可用源清单
  offline.json      离线/隔离/冻结源清单
  stats.json        统计摘要（供看板）
  fastest.json      按质量分档/速度排序的推荐源
  top_rated.json    高分源
  monitor_YYYYMMDD_HHMM.json  历史快照（保留 N 份）

用法:
    python tools/gen_health_report.py
    python tools/gen_health_report.py --keep 30
"""
import argparse
import json
import os
import shutil
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEALTH = os.path.join(ROOT, 'reports', 'health')


def load(rel, default=None):
    p = os.path.join(ROOT, rel)
    if os.path.isfile(p):
        try:
            return json.load(open(p, encoding='utf-8'))
        except Exception:
            pass
    return default if default is not None else {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--keep', type=int, default=None, help='历史快照保留份数（默认读 probe.json）')
    args = ap.parse_args()

    os.makedirs(HEALTH, exist_ok=True)
    now = datetime.now()
    ts = now.isoformat(timespec='seconds')
    probe = load('config/probe.json', {})
    keep = args.keep or probe.get('reliability', {}).get('health_snapshot_keep', 30)

    pub = load('reports/publish_state.json', {})
    q = load('output/csp_quarantine.json', {})
    fz = load('reports/source_state.json', {})
    smoke = load('reports/drpy_smoke.json', {})

    fp = pub.get('fingerprint', {})
    vod = {k: v for k, v in fp.items() if 'vod' in k and not v.get('_missing')}
    live = {k: v for k, v in fp.items() if 'live' in k or k.endswith('.m3u')}

    # 在线/离线源
    online = {
        'csp_ok_apis': q.get('summary', {}).get('ok'),
        'vod_sites': {k: v.get('sites') for k, v in vod.items() if 'sites' in v},
        'live_channels': {k: v.get('channels') for k, v in live.items() if 'channels' in v},
        'frozen': [a for a, s in fz.get('sources', {}).items() if s.get('frozen')],
    }
    offline = {
        'csp_bad_apis': q.get('bad_apis', []),
        'csp_suspicious_apis': [s.get('api') for s in q.get('suspicious', [])],
        'csp_bad_count': len(q.get('bad', [])),
        'csp_suspicious_count': len(q.get('suspicious', [])),
    }

    # 统计
    stats = {
        'generated': ts,
        'publish': {
            'updated': pub.get('updated'),
            'vod_sites': next((v.get('sites') for v in vod.values() if 'sites' in v), None),
            'live_channels': next((v.get('channels') for v in live.values() if 'channels' in v), None),
        },
        'csp': q.get('summary', {}),
        'drpy_smoke': {'total': smoke.get('total'), 'bad': smoke.get('bad')},
        'frozen_count': len(online['frozen']),
        'health_score': None,
    }
    # 简易健康分（0-100）：站点充足 + 无新增坏类 + 冻结少 + 频道足
    score = 100
    if q.get('added_since_baseline'):
        score -= min(30, 10 * len(q['added_since_baseline']))
    score -= min(20, 2 * stats['frozen_count'])
    if stats['csp'].get('csp_sites', 0):
        bad_ratio = stats['csp'].get('bad', 0) / max(1, stats['csp']['csp_sites'])
        score -= int(bad_ratio * 30)
    stats['health_score'] = max(0, score)

    latest = {
        'generated': ts,
        'version': probe.get('version'),
        'status': 'healthy' if stats['health_score'] >= 70 else ('warning' if stats['health_score'] >= 40 else 'critical'),
        'health_score': stats['health_score'],
        'stats': stats,
        'artifacts': list(fp.keys()),
    }

    # fastest / top_rated：基于 publish 指纹 sha（实际速度数据由 CI 的 line_cache 提供时可扩展）
    fastest = {'generated': ts, 'note': '速度明细由 CI line_cache.json / sort_lines_v4 产物提供；当前基于分档门槛占位',
               'tiers': probe.get('quality_tiers', {}), 'sources': []}
    top_rated = {'generated': ts, 'note': '评分源，待真机验收矩阵回填', 'sources': []}

    for name, obj in [
        ('latest.json', latest), ('online.json', online), ('offline.json', offline),
        ('stats.json', stats), ('fastest.json', fastest), ('top_rated.json', top_rated),
    ]:
        json.dump(obj, open(os.path.join(HEALTH, name), 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=2)

    # 历史快照
    snap = os.path.join(HEALTH, 'monitor_' + now.strftime('%Y%m%d_%H%M') + '.json')
    json.dump(latest, open(snap, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    snaps = sorted(f for f in os.listdir(HEALTH) if f.startswith('monitor_'))
    for old in snaps[:-keep]:
        os.remove(os.path.join(HEALTH, old))

    print(f'健康状态产物已生成：{ts}')
    print(f'  健康分: {stats["health_score"]} ({latest["status"]})')
    print(f'  站点: {stats["publish"]["vod_sites"]} · 频道: {stats["publish"]["live_channels"]}')
    print(f'  csp坏源: {offline["csp_bad_count"]} · 冻结: {stats["frozen_count"]}')
    print(f'  产物: {HEALTH} (6件套 + {len(snaps)} 份快照，保留{keep})')


if __name__ == '__main__':
    main()
