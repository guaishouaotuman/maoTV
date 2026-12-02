#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
失效源冻结-回归-解冻闭环（P1-4）。参考 Guovin/iptv-api 的 open_auto_disable_source：
  连续失败 N 次 → 冻结（避免每次都探活已知死源，省流量+提稳定性）
  冻结满 frozen_days → 自动回归探活一次（避免因临时故障永久误杀）
  回归成功 → 解冻；失败 → 续冻一个周期。

状态机存在 reports/source_state.json，不改正式配置；工具只输出"应冻结/应解冻"清单，
供生成脚本 sources.json 的 health 字段消费（或人工确认）。

用法:
    python tools/freeze_source.py --observe results.json   #  입력本轮探测结果 {api: ok/fail}
    python tools/freeze_source.py --list                    # 查看当前冻结清单
    python tools/freeze_source.py --reset                   # 清空状态（谨慎）
产物:
    reports/source_state.json     {api: {fail_streak, frozen, frozen_until, last_check, note}}
    reports/freeze_report.md
"""
import argparse
import json
import os
import sys
from datetime import datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, 'reports', 'source_state.json')
REPORT = os.path.join(ROOT, 'reports', 'freeze_report.md')


def load_params():
    p = os.path.join(ROOT, 'config', 'probe.json')
    d = {}
    if os.path.isfile(p):
        try:
            d = json.load(open(p, encoding='utf-8'))
        except Exception:
            pass
    probe = d.get('probe', {})
    rel = d.get('reliability', {})
    return {
        'threshold': probe.get('consecutive_failures_threshold', 3),
        'frozen_days': probe.get('frozen_days', 7),
        'unfreeze_interval': rel.get('unfreeze_probe_interval_days', 1),
    }


def load_state():
    if os.path.isfile(STATE):
        try:
            return json.load(open(STATE, encoding='utf-8'))
        except Exception:
            pass
    return {'updated': None, 'sources': {}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--observe', help='本轮探测结果 JSON: {"api": true/false} 或 {"api": {"ok": true}}')
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--reset', action='store_true')
    args = ap.parse_args()

    P = load_params()
    state = load_state()
    srcs = state['sources']
    now = datetime.now()

    if args.reset:
        json.dump({'updated': None, 'sources': {}}, open(STATE, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
        print('状态已清空')
        return

    actions = {'frozen': [], 'unfrozen': [], 'still_frozen': [], 'active': []}

    if args.observe:
        obs = json.load(open(args.observe, encoding='utf-8'))
        # 规范化观察值
        for api, val in obs.items():
            ok = val if isinstance(val, bool) else (val.get('ok') if isinstance(val, dict) else bool(val))
            st = srcs.setdefault(api, {'fail_streak': 0, 'frozen': False,
                                       'frozen_until': None, 'last_check': None, 'note': ''})
            st['last_check'] = now.isoformat(timespec='seconds')

            if st.get('frozen'):
                # 冻结态：只在到期时回归探活
                until = datetime.fromisoformat(st['frozen_until']) if st.get('frozen_until') else now
                if now < until:
                    continue  # 未到期，跳过
                # 到期回归
                if ok:
                    st['frozen'] = False
                    st['fail_streak'] = 0
                    st['frozen_until'] = None
                    st['note'] = '回归探活成功，已解冻'
                    actions['unfrozen'].append(api)
                else:
                    st['frozen_until'] = (now + timedelta(days=P['frozen_days'])).isoformat(timespec='seconds')
                    st['note'] = '回归仍失败，续冻'
                    actions['still_frozen'].append(api)
            else:
                # 活跃态：累计失败
                if ok:
                    st['fail_streak'] = 0
                    st['note'] = '活跃-探测成功'
                    actions['active'].append(api)
                else:
                    st['fail_streak'] += 1
                    if st['fail_streak'] >= P['threshold']:
                        st['frozen'] = True
                        st['frozen_until'] = (now + timedelta(days=P['frozen_days'])).isoformat(timespec='seconds')
                        st['note'] = f'连续失败{st["fail_streak"]}次，冻结{P["frozen_days"]}天'
                        actions['frozen'].append(api)
                    else:
                        st['note'] = f'连续失败{st["fail_streak"]}次（未达阈值{P["threshold"]}）'

        state['updated'] = now.isoformat(timespec='seconds')
        json.dump(state, open(STATE, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

    # 报告
    frozen_now = [a for a, s in srcs.items() if s.get('frozen')]
    lines = ['# 失效源冻结-回归-解冻报告', '',
             f'- 生成时间：{now.isoformat(timespec="seconds")}',
             f'- 参数：连续失败阈值 {P["threshold"]} 次 · 冻结 {P["frozen_days"]} 天 · 回归间隔 {P["unfreeze_interval"]} 天',
             f'- 当前冻结总数：{len(frozen_now)}', '',
             '## 本轮动作', '',
             f'- 新冻结：{len(actions["frozen"])}',
             f'- 解冻：{len(actions["unfrozen"])}',
             f'- 回归仍失败续冻：{len(actions["still_frozen"])}',
             f'- 活跃正常：{len(actions["active"])}', '']
    if actions['unfrozen']:
        lines += ['### 已解冻（回归成功）', ''] + [f'- ✅ `{a}`' for a in actions['unfrozen']] + ['']
    if actions['frozen']:
        lines += ['### 新冻结', ''] + [f'- ❄️ `{a}` — {srcs[a].get("note")}' for a in actions['frozen']] + ['']
    lines += ['## 当前冻结清单', '']
    if frozen_now:
        lines += ['| api | 连续失败 | 冻结至 | 备注 |', '|---|---:|---|---|']
        for a in frozen_now:
            s = srcs[a]
            lines.append(f'| `{a}` | {s.get("fail_streak")} | {s.get("frozen_until")} | {s.get("note")} |')
    else:
        lines += ['- 无']
    lines += ['', '> 冻结仅输出清单，不改正式配置。生成脚本据 `frozen:true` 决定跳过探活或移入冻结区。']
    open(REPORT, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')

    if args.list:
        print(f'当前冻结 {len(frozen_now)} 个:')
        for a in frozen_now:
            print(f'  ❄️ {a} 至 {srcs[a].get("frozen_until")}')
        return
    print('\n'.join(lines[:9]))


if __name__ == '__main__':
    main()
