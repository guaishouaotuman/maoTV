#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CMS 源分类名一致性检查（防优酷门户坑复发）。

背景：优酷门户源 API 本身有内容（44 分类、搜索"庆余年"8 条正片），但配置里
categories 写的是"电视剧/综艺/动漫"通用别名，源站实际分类是"连续剧/国产剧/
港澳剧"，分类名对不上导致电视端板块全部为空。用户实测"板块基本都是空的"。

本工具校验：配置里 type=1 且带 categories 的源，其 categories 名能否在源站
ac=list 返回的 type_name 里找到，并用该名字拉 ac=videolist&t=<name> 确认 total>0。
不一致即告警（exit 1 仅 --ci 模式）。

用法:
    python tools/check_cms_categories.py                       # 检查当前正式点播配置
    python tools/check_cms_categories.py --config output/vod_fongmi_v32.json
    python tools/check_cms_categories.py --site yk_portal      # 只查指定源
    python tools/check_cms_categories.py --ci                  # CI 门禁：不一致 exit 1
    python tools/check_cms_categories.py --ci --baseline config/gate_baseline.json
                                                              # CI 门禁：只拦「新增/恶化」的缺口

基线机制（--baseline）：
    v32 存在 16 个源的历史分类缺口（存量欠债）。若一律 exit 1，CI 会永久飘红，
    门禁就退化成噪音。基线记录每个源当前缺口数；2026-12-15 起回归判定改为
    「相对增幅 + 绝对增量」双条件（cur-allowed>=5 且 cur>allowed*1.5），
    避免源站波动导致持续误报。请求失败（网络抖动）只 WARN，不判死源。

产物: reports/cms_category_check.md
"""
import argparse
import concurrent.futures as cf
import json
import os
import sys
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = 'Mozilla/5.0 (Linux; Android 9) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36'
DEFAULT = 'output/vod_fongmi_v32.json'


def fetch(url, timeout=12):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': UA})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode('utf-8', 'ignore'))
    except Exception as e:
        return {'_error': str(e)}


def check_site(site):
    api = site.get('api', '')
    cats = site.get('categories', [])
    if not api.startswith('http') or not cats:
        return None
    base = api.rstrip('/') + '/'
    lst = fetch(base + '?ac=list')
    if '_error' in lst:
        return {'key': site.get('key'), 'name': site.get('name'), 'error': lst['_error']}
    types = {}
    for c in lst.get('class', []):
        if isinstance(c, dict):
            types[c.get('type_name', '')] = c.get('type_id')
    matched, missing = [], []
    for cat in cats:
        tid = types.get(cat)
        if tid is None:
            missing.append(cat)
            continue
        data = fetch(base + '?ac=videolist&t=' + urllib.parse.quote(str(tid)))
        total = data.get('total', 0) if isinstance(data, dict) else 0
        if total and total > 0:
            matched.append((cat, tid, total))
        else:
            missing.append(cat + '(空)')
    return {
        'key': site.get('key'), 'name': site.get('name'),
        'matched': matched, 'missing': missing,
        'source_types': list(types.keys()),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--config', default=DEFAULT)
    ap.add_argument('--site', action='append')
    ap.add_argument('--ci', action='store_true')
    ap.add_argument('--baseline', help='基线文件（只拦新增/恶化缺口）')
    args = ap.parse_args()

    path = args.config if os.path.isabs(args.config) else os.path.join(ROOT, args.config)
    d = json.load(open(path, encoding='utf-8'))
    sites = d.get('sites', [])
    if args.site:
        sites = [s for s in sites if s.get('key') in args.site or s.get('name') in args.site]

    targets = [s for s in sites if s.get('type') == 1 and s.get('categories')]
    results = []
    # 并发≤8（铁律），每源内部还串行请求 list + 各分类，故设 8 worker
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(check_site, s): s for s in targets}
        for fut in cf.as_completed(futs):
            try:
                r = fut.result()
                if r:
                    results.append(r)
            except Exception:
                pass
    results.sort(key=lambda r: (r.get('key') or ''))

    bad = [r for r in results if r.get('missing') or r.get('error')]

    # ---- 基线比对：区分「存量欠债」与「新增/恶化」 ----
    baseline = {}
    if args.baseline:
        bp = args.baseline if os.path.isabs(args.baseline) else os.path.join(ROOT, args.baseline)
        try:
            baseline = json.load(open(bp, encoding='utf-8')).get('cms_categories', {})
        except Exception as e:
            print(f'⚠ 基线文件读取失败（按无基线处理）: {e}')
    # 2026-12-15 修正：静态数字 + 单点比较在源站波动时会持续误报。
    # 三轮实测同一源缺口数 5/7/9、25/超时/30，故改「相对增幅 + 绝对增量」双条件：
    #   判回归需同时满足 cur > allowed、cur-allowed >= MIN_ABS_DELTA、cur > allowed*REL_FACTOR。
    # allowed=0 的新源缺口仍需 MIN_ABS_DELTA 才拦截，避免偶发一次小缺口判死。
    MIN_ABS_DELTA = 5
    REL_FACTOR = 1.5
    regressions, errors, debt = [], [], []
    for r in results:
        key = r.get('key') or ''
        if r.get('error'):
            errors.append(r)          # 网络抖动：只告警，不判死源（铁律：不因一次采样判死）
            continue
        cur = len(r.get('missing') or [])
        if cur == 0:
            continue
        allowed = baseline.get(key, 0) if args.baseline else 0
        is_regression = (cur > allowed and
                         cur - allowed >= MIN_ABS_DELTA and
                         cur > allowed * REL_FACTOR)
        if is_regression:
            regressions.append((r, cur, allowed))
        else:
            debt.append((r, cur, allowed))

    lines = ['# CMS 分类名一致性检查', '', f'配置: `{args.config}`',
             f'检查源数: {len(results)}，异常: {len(bad)}', '']
    if args.baseline:
        lines += [f'基线: `{args.baseline}`',
                  f'- 新增/恶化（拦截）：**{len(regressions)}**',
                  f'- 存量欠债（放行）：{len(debt)}',
                  f'- 请求失败（告警）：{len(errors)}', '']
    for r in results:
        flag = '❌' if (r.get('missing') or r.get('error')) else '✅'
        lines.append(f'## {flag} {r.get("name")} ({r.get("key")})')
        if r.get('error'):
            lines.append(f'- 请求失败: {r["error"]}')
        else:
            lines.append(f'- 匹配: {r["matched"]}')
            lines.append(f'- 不匹配: {r["missing"]}')
            lines.append(f'- 源站分类: {r["source_types"]}')
        lines.append('')
    out = os.path.join(ROOT, 'reports', 'cms_category_check.md')
    open(out, 'w', encoding='utf-8').write('\n'.join(lines))
    print(f'检查 {len(results)} 源，异常 {len(bad)}，报告: {out}')
    for r in bad:
        print(f'  ❌ {r.get("name")}: missing={r.get("missing")} error={r.get("error")}')
    if args.baseline:
        for r, cur, allowed in regressions:
            print(f'  ⛔ 新增/恶化: {r.get("name")} 缺口 {cur} > 基线 {allowed}（增幅≥{MIN_ABS_DELTA}且>{REL_FACTOR}倍）')
        print(f'  合计：新增/恶化 {len(regressions)} / 存量欠债 {len(debt)} / 请求失败 {len(errors)}')
        if args.ci and regressions:
            sys.exit(1)
        return
    if args.ci and bad:
        sys.exit(1)


if __name__ == '__main__':
    main()
