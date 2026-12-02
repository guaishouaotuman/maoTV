# -*- coding: utf-8 -*-
"""聚合三轮小区宽带实测结果，给排序优化提供稳定性依据。

输入：
  reports/home_test_20261202_broadband.log / _r2.log / _r3.log
  reports/vod_fulltest_20261202_broadband_r1.csv / _r2.csv / _r3.csv

输出：
  reports/vod_rounds_aggregate_20261202.csv
  reports/三轮综合排序依据_20261202.md
"""
import csv
import datetime
import io
import json
import os
import re
import statistics

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, 'reports')
LIVE_LOGS = [
    os.path.join(R, 'home_test_20261202_broadband.log'),
    os.path.join(R, 'home_test_20261202_broadband_r2.log'),
    os.path.join(R, 'home_test_20261202_broadband_r3.log'),
]
VOD_CSVS = [
    os.path.join(R, 'vod_fulltest_20261202_broadband_r1.csv'),
    os.path.join(R, 'vod_fulltest_20261202_broadband_r2.csv'),
    os.path.join(R, 'vod_fulltest_20261202_broadband_r3.csv'),
]


def read(p):
    return io.open(p, encoding='utf-8-sig', errors='ignore').read()


def med(vals):
    vals = [v for v in vals if v is not None]
    return int(statistics.median(vals)) if vals else 0


def parse_live():
    rounds = []
    for p in LIVE_LOGS:
        s = read(p)
        d = {'file': os.path.basename(p)}
        m = re.search(r'直播精选源可出流:\s*(\d+)/(\d+)', s)
        d['live'] = (int(m.group(1)), int(m.group(2))) if m else (0, 0)
        for g in ('卫视', '央视'):
            m = re.search(rf'{g}:\s*(\d+)/(\d+)', s)
            d[g] = (int(m.group(1)), int(m.group(2))) if m else (0, 0)
        m = re.search(r'EPG 节目单可达:\s*(\d+) 字节', s)
        d['epg'] = int(m.group(1)) if m else 0
        m = re.search(r'CMS 真搜索源:\s*真 (\d+) 个｜假 (\d+)｜接口异常 (\d+)', s)
        d['search'] = tuple(map(int, m.groups())) if m else (0, 0, 0)
        m = re.search(r'死亡频道:\s*(.+)', s)
        d['dead'] = [x.strip() for x in m.group(1).split('、')] if m else []
        rounds.append(d)
    return rounds


def parse_vod():
    rounds = []
    for p in VOD_CSVS:
        rows = list(csv.DictReader(io.open(p, encoding='utf-8-sig')))
        rounds.append({r['key']: r for r in rows})
    keys = list(rounds[0].keys())
    return rounds, keys


def to_int(v):
    try:
        return int(v)
    except Exception:
        return 0


def load_sets():
    wl = json.load(io.open(os.path.join(R, 'search_whitelist_v20.json'), encoding='utf-8'))
    white = {str(x.get('key')) for x in wl.get('list', [])}
    classes = {x.strip() for x in read(os.path.join(R, 'spider_classes.txt')).splitlines() if x.strip()}
    return white, classes


def classify_ext_note(row):
    """返回 (tiny, hard)。"""
    note = row.get('note', '')
    if row.get('status') == 'OK':
        return False, False
    mb = re.search(r'ext (\d+)B', note)
    n = int(mb.group(1)) if mb else 0
    if 'HTTP 200' in note and n < 1000:
        return True, False
    if re.search(r'HTTP (000|400|404|502)', note):
        return False, True
    return False, False


def score_row(key, kind, agg, white, classes, api):
    if kind == 'CMS':
        sc = 100.0
        sc += 30.0 * agg['strict'] / 3
        sc += 25.0 * agg['play'] / 3
        sc += 0.5 * min(agg['classes_med'], 60)
        sc += 15.0 * min(agg['total_med'], 150000) / 150000
        sc -= 40.0 * agg['fake'] / 3
        sc -= 15.0 * agg['zero'] / 3
        sc -= 10.0 * agg['playfail'] / 3
        ms = agg['ms_med']
        if ms < 5000:
            sc += 5
        elif ms < 10000:
            pass
        elif ms < 20000:
            sc -= 5
        elif ms < 30000:
            sc -= 10
        else:
            sc -= 25
        if agg['ok'] == 0:
            sc -= 1000
        return round(sc, 1)
    if kind == 'PLATFORM':
        return round(200.0 + 20.0 * agg['ok'] / 3, 1)
    if kind in ('ENGINE_JS', 'PY'):
        sc = 20.0 * agg['ok'] / 3 - 30.0 * agg['tiny'] / 3 - 100.0 * agg['hard'] / 3
        if key in white:
            sc += 10
        return round(sc, 1)
    if kind == 'CSP':
        return 60 if api.startswith('csp_') and api[4:] in classes else -200
    return -300


def main():
    live = parse_live()
    rounds, keys = parse_vod()
    white, classes = load_sets()
    cfg = json.load(io.open(os.path.join(ROOT, 'output', 'vod_fongmi_v20.json'), encoding='utf-8'))
    meta = {s['key']: s for s in cfg['sites']}

    agg_rows = []
    for key in keys:
        rs = [r[key] for r in rounds if key in r]
        if not rs:
            continue
        first = rs[0]
        kind = first['kind']
        a = dict(key=key, name=first['name'], type=first['type'], kind=kind,
                 ok=0, fail=0, untested=0, strict=0, play=0, playfail=0,
                 dead=0, fake=0, zero=0, tiny=0, hard=0,
                 ms=[], classes=[], total=[], bytes=[])
        for r in rs:
            st = r.get('status', '')
            if st == 'OK':
                a['ok'] += 1
            elif st == 'FAIL' or st == 'DEAD':
                a['fail'] += 1
                if st == 'DEAD':
                    a['dead'] += 1
            else:
                a['untested'] += 1
            if r.get('strict') == 'YES':
                a['strict'] += 1
            if r.get('play') == 'OK':
                a['play'] += 1
            elif r.get('play') == 'FAIL':
                a['playfail'] += 1
            if kind == 'CMS':
                a['ms'].append(to_int(r.get('ms')))
                a['classes'].append(to_int(r.get('classes')))
                t = to_int(r.get('total'))
                a['total'].append(t)
                sa, sb = to_int(r.get('search_a')), to_int(r.get('search_b'))
                if r.get('strict') != 'YES' and ((sa > 1000 and sa >= 0.9 * t) or (sb > 1000 and sb >= 0.9 * t)):
                    a['fake'] += 1
                if sa == 0 and sb == 0:
                    a['zero'] += 1
            else:
                tiny, hard = classify_ext_note(r)
                a['tiny'] += int(tiny)
                a['hard'] += int(hard)
                a['bytes'].append(to_int(r.get('ms')))
        a['ms_med'] = med(a['ms']) if a['ms'] else 0
        a['classes_med'] = med(a['classes']) if a['classes'] else 0
        a['total_med'] = med(a['total']) if a['total'] else 0
        a['bytes_med'] = med(a['bytes']) if a['bytes'] else 0
        a['whitelist'] = int(key in white)
        api = str(meta.get(key, {}).get('api', ''))
        a['jar_class'] = int(api.startswith('csp_') and api[4:] in classes)
        a['score'] = score_row(key, kind, a, white, classes, api)
        if a['ok'] == 3:
            a['stability'] = '3/3 稳定'
        elif a['ok'] == 2:
            a['stability'] = '2/3 基本稳定'
        elif a['ok'] == 1:
            a['stability'] = '1/3 抖动'
        else:
            a['stability'] = '0/3 持续失败' if a['fail'] == 3 else '未覆盖/不可测'
        agg_rows.append(a)

    # 直播死亡次数
    dead_count = {}
    for r in live:
        for d in r['dead']:
            dead_count[d] = dead_count.get(d, 0) + 1

    # CSV
    csv_path = os.path.join(R, 'vod_rounds_aggregate_20261202.csv')
    cols = ['key', 'name', 'type', 'kind', 'ok', 'fail', 'untested', 'strict', 'play',
            'playfail', 'dead', 'fake', 'zero', 'tiny', 'hard', 'ms_med', 'classes_med',
            'total_med', 'bytes_med', 'whitelist', 'jar_class', 'score', 'stability']
    with io.open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for a in agg_rows:
            w.writerow({k: a.get(k, '') for k in cols})

    # 报告
    md = []
    md.append('# maoTV 三轮小区宽带实测综合排序依据（2026-12-02）')
    md.append('')
    md.append('> R1=19:45 首轮，R2=20:08，R3=20:14。判据：**3 次中 2 次及以上失败才视为稳定问题；单次失败只记抖动，不直接沉底。**')
    md.append('')
    md.append('## 一、直播三轮汇总')
    md.append('')
    md.append('| 轮次 | 出流 | 卫视 | 央视 | EPG 字节 | 真/假/异常 | 死亡线路 |')
    md.append('|---|---:|---:|---:|---:|---|---|')
    for r in live:
        md.append(f"| {r['file']} | {r['live'][0]}/{r['live'][1]} | {r['卫视'][0]}/{r['卫视'][1]} | {r['央视'][0]}/{r['央视'][1]} | {r['epg']} | {r['search'][0]}/{r['search'][1]}/{r['search'][2]} | {'、'.join(r['dead']) or '无'} |")
    md += ['', '### 直播线路稳定性', '']
    for d, n in sorted(dead_count.items(), key=lambda x: (-x[1], x[0])):
        tag = '稳定问题，沉底' if n >= 2 else '偶发抖动，保留但降权'
        md.append(f'- `{d}`：{n}/3 轮死亡 → {tag}')
    md += ['', '结论：央视 CCTV-3 (720p)、CCTV5+、天津卫视属于 2/3 稳定问题；福建海峡卫视仅 1/3，按抖动处理。EPG 三轮为 128KB / 0 / 9.7MB，属接口限速波动，不作为排序依据。', '']

    md += ['## 二、点播三轮汇总', '']
    cms = [a for a in agg_rows if a['kind'] == 'CMS']
    ext = [a for a in agg_rows if a['kind'] in ('ENGINE_JS', 'PY', 'PLATFORM')]
    stable_ok = [a for a in cms if a['ok'] == 3]
    stable_strict = [a for a in cms if a['strict'] == 3]
    stable_play = [a for a in cms if a['play'] >= 2]
    stable_dead = [a for a in cms if a['ok'] == 0]
    ext_stable = [a for a in ext if a['ok'] == 3]
    ext_hard = [a for a in ext if a['hard'] >= 2]
    ext_tiny = [a for a in ext if a['tiny'] >= 2]
    md += [
        f'- CMS：3/3 可达 {len(stable_ok)}/{len(cms)}；3/3 严格搜索 {len(stable_strict)}；≥2/3 首集播放 {len(stable_play)}；0/3 持续不可用 {len(stable_dead)}。',
        f'- 外链/平台 ext：3/3 可达 {len(ext_stable)}/{len(ext)}；≥2/3 硬失败 {len(ext_hard)}；≥2/3 小文件占位 {len(ext_tiny)}。',
        '- 7 个平台源三轮全部可达；豆瓣按铁律固定 sites[0]。',
        '',
        '### CMS 优先梯队（综合分 TOP 15）',
        '',
        '| 排名 | key | 可达 | 严格搜索 | 播放 | 中位耗时ms | 分类 | 库容 | 分数 |',
        '|---:|---|---:|---:|---:|---:|---:|---:|---:|',
    ]
    for i, a in enumerate(sorted(cms, key=lambda x: (-x['score'], x['key']))[:15], 1):
        md.append(f"| {i} | `{a['key']}` | {a['ok']}/3 | {a['strict']}/3 | {a['play']}/3 | {a['ms_med']} | {a['classes_med']} | {a['total_med']} | {a['score']} |")
    md += ['', '### 应沉底但保留', '', '**CMS 0/3：**']
    md.append('、'.join(f"`{a['key']}`" for a in stable_dead) or '无')
    md += ['', '**外链硬失败 ≥2/3（前 30）：**']
    md.append('、'.join(f"`{a['key']}`" for a in sorted(ext_hard, key=lambda x: (-x['hard'], x['key']))[:30]) or '无')
    md += ['', '**外链小文件占位 ≥2/3（轻扣，待真机）：**']
    md.append('、'.join(f"`{a['key']}`" for a in sorted(ext_tiny, key=lambda x: (-x['tiny'], x['key']))[:30]) or '无')
    md += [
        '',
        '## 三、排序原则',
        '',
        '1. 豆瓣 `sites[0]` 和 7 个 `plat_*` 的 `sites[1..7]` 固定不动。',
        '2. CMS 按三轮综合分排序：稳定可达 + 严格搜索 + 首集播放 + 响应 + 分类/库容；假搜索、0/3 持续失败沉底但保留。',
        '3. 外链 JS/PY 按 ext 三轮稳定性排序：3/3 可达优先；硬失败 ≥2/3 沉底；小文件占位轻扣但不删除。',
        '4. csp 按 jar 类存在性排序（存在 +60，不存在 -200 沉底），全部保留。',
        '5. 同分保持 v20 原顺序，保证幂等与零丢失。',
        '',
        f'逐源聚合明细：`reports/vod_rounds_aggregate_20261202.csv`',
    ]
    md_path = os.path.join(R, '三轮综合排序依据_20261202.md')
    io.open(md_path, 'w', encoding='utf-8', newline='\n').write('\n'.join(md) + '\n')
    print('聚合完成')
    print('CSV:', csv_path)
    print('报告:', md_path)
    print('CMS 3/3 可达:', len(stable_ok), '/', len(cms))
    print('CMS 3/3 严格搜索:', len(stable_strict), '/', len(cms))
    print('外链 3/3 可达:', len(ext_stable), '/', len(ext))


if __name__ == '__main__':
    main()
