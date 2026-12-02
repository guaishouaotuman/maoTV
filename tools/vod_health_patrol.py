#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""点播健康度巡检（P1-7，按需手动触发，不做定时）。

用户明确要求：不设定时任务，只在「用户需要」或「本地电脑关机时由云端接手」手动跑。
因此本工具是纯命令行脚本，不注册 cron / Actions schedule。

判据（严格遵守铁律）：
  - HTTP 200 ≠ 可播。本工具只做 HTTP 可达性探测，结果一律标注「仅可达」。
  - type3(drpy) / csp 类的搜索与播放必须真机验证 → 本工具统一标 needs_device。
  - 并发一律 ≤8（读 config/probe.json 的 probe.workers，读不到默认 8）。
  - 32 并发曾制造 0.4% 可用率假象，禁止提高并发。

探测对象：output/vod_fongmi_v22.json（或 --config 指定）的 sites[].api。
  - http(s) URL：HEAD/Range 探测 → 200/206 判 reachable（仅可达）；其余 unreachable。
  - csp_* / 非 URL / drpy 脚本：标 needs_device（HTTP 层无法判断）。

产物：
  reports/health/vod_patrol_YYYYMMDD_HHMM.json  本次明细
  reports/status.json                            最新摘要（供看板读取，覆盖更新）
  reports/health/monitor_*.json                  由 gen_health_report.py 另管，本工具不覆盖

用法：
  python tools/vod_health_patrol.py                       # 全量巡检 493 站（较慢，按需）
  python tools/vod_health_patrol.py --limit 30            # 只测前 30 站（快速自检）
  python tools/vod_health_patrol.py --site 豆瓣 --site 🌀CNFLIX   # 只测指定站名
  python tools/vod_health_patrol.py --workers 4 --timeout 8      # 覆盖并发/超时（仍钳制 ≤8）
"""
import argparse
import concurrent.futures as cf
import datetime
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = 'Mozilla/5.0 (Linux; Android 9) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36'


def load(path, default=None):
    if os.path.isfile(path):
        try:
            return json.load(open(path, encoding='utf-8'))
        except Exception:
            pass
    return default if default is not None else {}


def clamp_workers(v):
    return max(1, min(8, int(v)))  # 铁律：≤8


def probe_site(site, timeout):
    """仅判 HTTP 可达；type3/csp 一律 needs_device。"""
    name = site.get('name') or site.get('key') or '(未命名)'
    api = site.get('api') or ''
    stype = site.get('type')
    if not re.match(r'^https?://', api, re.I):
        return {'name': name, 'api': api, 'type': stype, 'status': 'needs_device',
                'note': 'csp/drpy/非URL，HTTP 层无法判断，须真机验证'}
    try:
        r = subprocess.run(
            ['curl', '-sL', '-m', str(timeout), '-r', '0-2048', '-o', '/dev/null',
             '-A', UA, '-w', '%{http_code}', api],
            capture_output=True, timeout=timeout + 8)
        code = r.stdout.decode('ascii', 'ignore').strip().splitlines()[-1] if r.stdout else 'ERR'
        ok = code in ('200', '206')
        return {'name': name, 'api': api, 'type': stype, 'status': 'reachable' if ok else 'unreachable',
                'http_code': code, 'note': '仅 HTTP 可达，非可播（铁律）'}
    except Exception as e:
        return {'name': name, 'api': api, 'type': stype, 'status': 'unreachable',
                'http_code': 'ERR', 'note': str(e)[:60]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--config', default=os.path.join(ROOT, 'output', 'vod_fongmi_v22.json'))
    ap.add_argument('--workers', type=int, default=None, help='并发（钳制 ≤8，默认读 probe.json）')
    ap.add_argument('--timeout', type=int, default=None, help='单站超时秒（默认读 probe.json）')
    ap.add_argument('--limit', type=int, default=None, help='只测前 N 站（快速自检用）')
    ap.add_argument('--site', action='append', default=None, help='只测指定站名（可多次）')
    args = ap.parse_args()

    probe_cfg = load(os.path.join(ROOT, 'config', 'probe.json'), {}).get('probe', {})
    workers = clamp_workers(args.workers or probe_cfg.get('workers', 8))
    timeout = args.timeout or probe_cfg.get('timeout', 10)

    cfg = load(args.config, {})
    sites = cfg.get('sites', [])
    if not sites:
        print('配置无 sites，退出'); sys.exit(2)

    targets = sites
    if args.site:
        targets = [s for s in sites if any(k in (s.get('name') or '') or k in (s.get('key') or '') for k in args.site)]
    if args.limit:
        targets = targets[:args.limit]

    print(f'=== 点播健康度巡检（按需手动） ===', flush=True)
    print(f'配置: {os.path.relpath(args.config, ROOT)}', flush=True)
    print(f'站点: 全量 {len(sites)} → 本次 {len(targets)} · 并发 {workers}(≤8) · 超时 {timeout}s', flush=True)
    print('判据: HTTP 200 仅标「可达」；drpy/csp 标 needs_device（须真机）。\n', flush=True)

    results = []
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        for i, r in enumerate(ex.map(lambda s: probe_site(s, timeout), targets), 1):
            results.append(r)
            if i % 25 == 0:
                print(f'  已测 {i}/{len(targets)}', flush=True)

    counts = {}
    for r in results:
        counts[r['status']] = counts.get(r['status'], 0) + 1
    http_targets = counts.get('reachable', 0) + counts.get('unreachable', 0)
    reach_rate = round(counts.get('reachable', 0) * 100 / http_targets, 1) if http_targets else None

    now = datetime.datetime.now()
    ts = now.isoformat(timespec='seconds')
    stamp = now.strftime('%Y%m%d_%H%M')
    summary = {
        'generated': ts,
        'trigger': 'manual',  # 明确：非定时
        'config': os.path.relpath(args.config, ROOT),
        'scope': {'total_sites': len(sites), 'probed': len(targets), 'workers': workers, 'timeout': timeout},
        'counts': counts,
        'http_reachable_rate_pct': reach_rate,
        'caveat': 'HTTP 200 ≠ 可播。reachable 仅表示链路可达；needs_device 表示 drpy/csp 须真机验证搜索/播放/清晰度。',
        'first_site': sites[0].get('api') if sites else None,  # 豆瓣 sites[0] 校验
        'first_site_ok': (sites[0].get('api') == 'csp_Douban') if sites else False,
    }

    out_dir = os.path.join(ROOT, 'reports', 'health')
    os.makedirs(out_dir, exist_ok=True)
    detail_path = os.path.join(out_dir, f'vod_patrol_{stamp}.json')
    json.dump({'summary': summary, 'results': results}, open(detail_path, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=2)

    # status.json 覆盖更新（仅摘要，供看板读）
    status_path = os.path.join(ROOT, 'reports', 'status.json')
    json.dump(summary, open(status_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

    print(f'\n结果: 可达 {counts.get("reachable",0)} · 不可达 {counts.get("unreachable",0)} · 须真机 {counts.get("needs_device",0)}')
    if reach_rate is not None:
        print(f'HTTP 可达率: {reach_rate}%（仅链路，非可播）')
    print(f'豆瓣 sites[0]: {"OK" if summary["first_site_ok"] else "异常:" + str(summary["first_site"])}')
    print(f'明细: {os.path.relpath(detail_path, ROOT)}')
    print(f'摘要: {os.path.relpath(status_path, ROOT)}')


if __name__ == '__main__':
    main()
