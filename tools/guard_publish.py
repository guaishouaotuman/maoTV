#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
幂等发布守卫（P1-1）。参考 azhansy/ds-tvbox 发布链路实践：
  - 每次发布计算产物内容指纹（文件清单 + sha256 + 关键计数）
  - 与上次成功发布状态比对，异常波动（站点/频道数骤变超阈值）拒绝提交
  - 校验产物结构合法性（JSON 可解析、m3u 有频道、点播 sites 首位/直播分离）
  - 失败时保留上次状态不覆盖，标记异常

用法:
    python tools/guard_publish.py                     # 报告模式：生成指纹 + 告警
    python tools/guard_publish.py --ci               # CI 门禁：异常则 exit 1
    python tools/guard_publish.py --baseline         # 强制把当前产物设为基线
    python tools/guard_publish.py --config config/probe.json

产物:
    reports/publish_state.json        上次成功发布指纹（基线）
    reports/publish_check.md          本次校验报告
退出码: 0 正常 / 1 异常（仅 --ci）
"""
import argparse
import hashlib
import json
import os
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 需要纳入指纹的产物（相对 ROOT）
def _load_watch():
    """从 config/current.json 读当前正式版本路径，实现版本解耦。
    读不到则回退到内置列表（兼容旧环境）。"""
    try:
        cur = json.load(open(os.path.join(ROOT, 'config', 'current.json'), encoding='utf-8'))
        paths = [
            cur['vod']['fongmi'], cur['vod']['tvbox'],
            cur['live']['fongmi'], cur['live']['tvbox'],
            cur['live']['merged_txt'], cur['live']['merged_m3u'],
        ] + cur.get('rollbacks', [])
        return [p for p in paths if p and os.path.exists(os.path.join(ROOT, p))]
    except Exception:
        return [
            "output/vod_fongmi_v32.json", "output/vod_tvbox_v32.json",
            "output/fongmi_live_v17.json", "output/tvbox_live_v20.json",
            "live/iptv_merged_v19.txt", "live/iptv_merged_v19.m3u",
        ]

WATCH = _load_watch()

# 判定文件类型与关键计数
def count_key(path, data=None):
    name = os.path.basename(path)
    full = path if os.path.isabs(path) else os.path.join(ROOT, path)
    try:
        if name.endswith('.json'):
            d = data if data is not None else json.load(open(full, encoding='utf-8'))
            out = {}
            if 'sites' in d:
                out['sites'] = len(d['sites'])
                out['parses'] = len(d.get('parses', []))
                # 豆瓣第一定律
                first = d['sites'][0] if d['sites'] else {}
                out['first_site'] = first.get('api') or first.get('name') or '?'
            if 'lives' in d:
                out['lives_groups'] = len(d['lives'])
                out['lives_urls'] = sum(len(g.get('urls', [])) for g in d['lives'])
            return out
        if name.endswith('.m3u'):
            txt = open(full, encoding='utf-8').read()
            return {'channels': sum(1 for l in txt.splitlines() if l.startswith('#EXTINF'))}
    except Exception as e:
        return {'_error': str(e)[:80]}
    return {}


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def build_fingerprint():
    fp = {}
    for rel in WATCH:
        p = os.path.join(ROOT, rel)
        if not os.path.isfile(p):
            fp[rel] = {'_missing': True}
            continue
        fp[rel] = {
            'sha256': sha256(p),
            'size': os.path.getsize(p),
            **count_key(rel),
        }
    return fp


def load_thresholds():
    p = os.path.join(ROOT, 'config', 'probe.json')
    default = 20
    if os.path.isfile(p):
        try:
            d = json.load(open(p, encoding='utf-8'))
            return d.get('reliability', {}).get('publish_drop_threshold_pct', default)
        except Exception:
            pass
    return default


def check_structure(fp):
    """结构合法性校验，返回问题列表。"""
    problems = []
    for rel, info in fp.items():
        if info.get('_missing'):
            # 缺失产物仅告警不判失败：本地测试数据可能不全，CI 上由前置步骤保证存在
            continue
        if info.get('_error'):
            problems.append(f'产物解析失败: {rel} ({info["_error"]})')
    # 按内容特征自动识别（不再硬编码版本号）：含 sites 的按点播校验，含 channels 的按直播校验
    for rel, info in fp.items():
        if info.get('_missing') or info.get('_error'):
            continue
        if 'sites' in info:  # 点播配置
            first = str(info.get('first_site', ''))
            if first and 'Douban' not in first and '豆瓣' not in first:
                problems.append(f'{rel} 首位非豆瓣: {first}（违反豆瓣第一定律）')
            if info.get('sites', 0) < 50:
                problems.append(f'{rel} 站点数过少: {info.get("sites")}')
        if 'channels' in info:  # m3u 直播源
            if info.get('channels', 0) < 100:
                problems.append(f'{rel} 频道数异常: {info.get("channels")}')
    return problems


def diff_report(prev, cur, threshold):
    """对比两次指纹，返回异常列表。"""
    problems = []
    count_fields = ('sites', 'parses', 'channels', 'lives_groups', 'lives_urls')
    for rel, info in cur.items():
        old = prev.get(rel)
        if not old or old.get('_missing'):
            continue  # 新产物或上次缺失，不判异常
        if info.get('_missing'):
            problems.append(f'产物被删: {rel}')
            continue
        for f in count_fields:
            a, b = old.get(f), info.get(f)
            if isinstance(a, int) and isinstance(b, int) and a > 0:
                pct = abs(b - a) * 100.0 / a
                if pct > threshold:
                    problems.append(f'{rel} {f}: {a} → {b}（波动 {pct:.0f}% > {threshold}%）')
        # 内容变了但计数没变——记录但不判异常（正常微调）
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ci', action='store_true', help='CI 门禁模式：异常 exit 1')
    ap.add_argument('--baseline', action='store_true', help='强制把当前产物设为基线')
    ap.add_argument('--config', default=os.path.join(ROOT, 'config', 'probe.json'))
    args = ap.parse_args()

    threshold = load_thresholds()
    cur = build_fingerprint()
    state_path = os.path.join(ROOT, 'reports', 'publish_state.json')
    report_path = os.path.join(ROOT, 'reports', 'publish_check.md')
    os.makedirs(os.path.dirname(state_path), exist_ok=True)

    prev = {}
    if os.path.isfile(state_path):
        try:
            prev = json.load(open(state_path, encoding='utf-8')).get('fingerprint', {})
        except Exception:
            pass

    struct_problems = check_structure(cur)
    diff_problems = [] if args.baseline else diff_report(prev, cur, threshold)
    all_problems = struct_problems + diff_problems

    # 报告
    lines = [
        '# 发布守卫校验报告',
        '',
        f'- 生成时间：{datetime.now().isoformat(timespec="seconds")}',
        f'- 模式：{"强制基线" if args.baseline else ("CI门禁" if args.ci else "报告")} · 波动阈值 {threshold}%',
        f'- 校验结果：**{"异常 " + str(len(all_problems)) + " 项" if all_problems else "通过"}**',
        '',
        '## 本次指纹',
        '',
        '| 产物 | 大小 | 关键计数 | sha256(前12) |',
        '|---|---:|---|---|',
    ]
    for rel, info in cur.items():
        if info.get('_missing'):
            lines.append(f'| {rel} | — | **缺失** | — |')
            continue
        counts = ', '.join(f'{k}={v}' for k, v in info.items()
                           if k in ('sites', 'parses', 'channels', 'lives_groups', 'lives_urls', 'first_site')) or '—'
        lines.append(f'| {rel} | {info.get("size", 0)}B | {counts} | {info.get("sha256", "")[:12]} |')
    lines += ['', '## 异常', '']
    if all_problems:
        lines += [f'- ❌ {p}' for p in all_problems]
    else:
        lines += ['- ✅ 无异常，产物结构与波动均正常']
    open(report_path, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')

    # 写基线：正常或强制时更新；异常时保留上次（失败不覆盖）
    if not all_problems or args.baseline:
        json.dump({
            'updated': datetime.now().isoformat(timespec='seconds'),
            'threshold_pct': threshold,
            'fingerprint': cur,
        }, open(state_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

    print('\n'.join(lines[:8]))
    for p in all_problems:
        print('  ⚠', p, file=sys.stderr)
    if args.ci and all_problems:
        sys.exit(1)


if __name__ == '__main__':
    main()
