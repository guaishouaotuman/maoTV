# -*- coding: utf-8 -*-
"""家庭宽带点播源全量实测（HTTP 层，参考 tools/home_test.py 风格）。

用法：
  python tools/home_vod_fulltest.py [配置文件路径]

默认读取 output/vod_fongmi_v20.json，对 751 个 site 做分层覆盖：
  1) CMS(type1/type4)       : ac=list -> detail -> search -> 首集 m3u8 全链路 HTTP 探测
  2) 外链 drpy JS 规则      : 校验 ext 脚本可达（搜索/播放必须 App 真机）
  3) 平台自建源 plat_*      : 校验 ext 脚本可达（搜索/播放必须 App 真机）
  4) 内置 csp/PY 源         : HTTP 层无法执行，单列“未覆盖”，不计失败率

只依赖标准库 + curl。建议运行时显式清掉代理环境变量，确保走本机小区宽带直连：
  env -u http_proxy -u https_proxy -u HTTP_PROXY -u HTTPS_PROXY python tools/home_vod_fulltest.py
"""
import concurrent.futures as cf
import csv
import datetime
import io
import json
import os
import re
import subprocess
import sys
import time
from urllib.parse import parse_qsl, quote, urlencode, urlsplit, urlunsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_CFG = os.path.join(ROOT, 'output', 'vod_fongmi_v20.json')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36'
KEYWORDS = ['庆余年', '三体']
WORKERS = 12
TIMEOUT = 15
RESULTS = []


def curl(url, t=TIMEOUT, extra=None, raw=False):
    args = ['curl', '-sL', '-m', str(t), '-A', UA] + (extra or []) + [url]
    try:
        r = subprocess.run(args, capture_output=True, timeout=t + 10)
    except Exception as e:
        return (b'' if raw else ''), 'ERR', str(e)[:60]
    b = r.stdout or b''
    write_out = any(a in ('-w', '--write-out') for a in args)
    if write_out:
        body, sep, code = b.rpartition(b'\n')
        if sep:
            return (body if raw else body.decode('utf-8', 'ignore')), code.decode('ascii', 'ignore').strip(), ''
    return (b if raw else b.decode('utf-8', 'ignore')), '', ''


def set_ac(url, ac, **extra):
    u = urlsplit(url)
    q = [(k, v) for k, v in parse_qsl(u.query, keep_blank_values=True) if k != 'ac']
    q.append(('ac', ac))
    for k, v in extra.items():
        q = [(a, b) for a, b in q if a != k]
        q.append((k, str(v)))
    return urlunsplit((u.scheme, u.netloc, u.path, urlencode(q), u.fragment))


def parse_json(text):
    if not text:
        return None
    s = text.strip().lstrip('\ufeff')
    try:
        return json.loads(s)
    except Exception:
        m = re.search(r'\{[\s\S]*\}', s)
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                return None
    return None


def fetch_api(url, t=TIMEOUT, retries=1):
    last = ''
    for i in range(retries + 1):
        body, code, err = curl(url, t=t)
        d = parse_json(body)
        if d is not None:
            return d, code or '200', ''
        last = err or f'HTTP {code or "ERR"} / non-JSON {body[:40]!r}'
        if i < retries:
            time.sleep(0.4)
    return None, '', last


def classes_of(d):
    c = d.get('class') if isinstance(d, dict) else None
    if isinstance(c, list):
        return len(c), c[0].get('type_id') if c and isinstance(c[0], dict) else None
    if isinstance(c, dict):
        return len(c), next(iter(c.values())) if c else None
    if isinstance(c, str):
        parts = [x for x in c.split(',') if x]
        return len(parts), parts[0] if parts else None
    return 0, None


def first_detail(d):
    lst = d.get('list') if isinstance(d, dict) else None
    if isinstance(lst, list) and lst and isinstance(lst[0], dict):
        return lst[0]
    return None


def first_play_url(text):
    if not text:
        return ''
    m = re.search(r'https?://[^\s#$",\']+', text)
    return m.group(0) if m else ''


def probe_play(url):
    if not url:
        return 'NOURL', ''
    body, code, err = curl(url, t=12, extra=['-r', '0-256', '-w', '\n%{http_code}'])
    if err:
        return 'FAIL', err
    s = body.lstrip()
    if s[:7] == b'#EXTM3U':
        return 'OK', f'{code} m3u8'
    if code in ('200', '206') and len(body) > 0 and s[:1] != b'<':
        return 'OK', f'{code} binary'
    return 'FAIL', f'{code} non-m3u8'


def classify(site):
    api = str(site.get('api', ''))
    ext = str(site.get('ext', ''))
    key = str(site.get('key', ''))
    is_js = ext.lower().endswith('.js') or api.lower().endswith('.js') or 'drpy2.min.js' in api
    is_py = (api.startswith('py_') or ext.lower().endswith('.py') or
             api.lower().endswith('.py') or '/py/' in api.lower())
    if key.startswith('plat_'):
        return 'PLATFORM'
    if is_js:
        return 'ENGINE_JS'
    if api.startswith('csp_'):
        return 'CSP'
    if is_py:
        return 'PY'
    if site.get('type') in (1, 4) and api.startswith('http'):
        return 'CMS'
    return 'OTHER'


def validate_ext(site, kind):
    url = str(site.get('ext') or site.get('api') or '')
    if not url.startswith('http'):
        return 'NOURL', 0, 'ext/api 非 URL'
    body, code, err = curl(url, t=20, extra=['-w', '\n%{http_code}'], raw=True)
    n = len(body)
    if err:
        return 'FAIL', n, err
    if code not in ('200', '') or n < 1000:
        return 'FAIL', n, f'HTTP {code or "ERR"} / {n}B'
    return 'OK', n, kind


def test_cms(site):
    t0 = time.time()
    api = str(site.get('api', ''))
    row = dict(idx=site.get('_idx', 0), key=site.get('key', ''), name=site.get('name', ''),
               type=site.get('type', ''), kind='CMS', classes=0, total=0,
               search_a=0, search_b=0, strict='NO', play='SKIP',
               ms=0, status='DEAD', detail='', note='')
    d, code, err = fetch_api(set_ac(api, 'list'), retries=1)
    if d is None:
        row['note'] = 'ac=list 失败: ' + err
        row['ms'] = int((time.time() - t0) * 1000)
        return row
    ncls, tid = classes_of(d)
    row['classes'] = ncls
    row['total'] = int(d.get('total') or 0)
    base_total = row['total']
    if not ncls or not base_total:
        row['note'] = 'list 无分类或无总量'
        row['ms'] = int((time.time() - t0) * 1000)
        return row

    dd, _, derr = fetch_api(set_ac(api, 'detail', t=tid or 1, pg=1), retries=1)
    item = first_detail(dd) if dd else None
    if item:
        vid = item.get('vod_id', '')
        row['detail'] = str(vid)[:40]
        pd, _, _ = fetch_api(set_ac(api, 'detail', ids=vid), retries=0)
        pitem = first_detail(pd) if pd else item
        purl = first_play_url(str(pitem.get('vod_play_url', '')) if pitem else '')
        if '.m3u8' in purl:
            row['play'], pnote = probe_play(purl)
            row['note'] = pnote

    strict_hits = 0
    for i, kw in enumerate(KEYWORDS):
        sd, _, _ = fetch_api(set_ac(api, 'detail', wd=quote(kw), pg=1), retries=0)
        if not sd:
            continue
        s_total = int(sd.get('total') or 0)
        si = first_detail(sd)
        hit = bool(si and kw in str(si.get('vod_name', '')))
        ok = hit or (s_total and base_total and s_total < base_total * 0.5)
        row[f'search_{"a" if i == 0 else "b"}'] = int(s_total)
        if ok:
            strict_hits += 1
    row['strict'] = 'YES' if strict_hits else 'NO'
    row['ms'] = int((time.time() - t0) * 1000)
    row['status'] = 'OK' if ncls and base_total else 'DEAD'
    return row


def test_site(site):
    kind = classify(site)
    if kind == 'CMS':
        return test_cms(site)
    row = dict(idx=site.get('_idx', 0), key=site.get('key', ''), name=site.get('name', ''),
               type=site.get('type', ''), kind=kind, classes=0, total=0,
               search_a=0, search_b=0, strict='NA', play='NA',
               ms=0, status='', detail='', note='')
    if kind in ('ENGINE_JS', 'PLATFORM', 'PY'):
        st, n, note = validate_ext(site, kind)
        row['status'] = st
        row['note'] = f'ext {n}B / {note}（搜索与播放需真机）'
        row['ms'] = n
    elif kind == 'CSP':
        row['status'] = 'UNTESTED'
        row['note'] = '内置 csp spider，HTTP 层无法执行'
    else:
        row['status'] = 'UNTESTED'
        row['note'] = '未知形态，需真机'
    return row


def write_reports(rows, cfg):
    stamp = datetime.date.today().strftime('%Y%m%d')
    os.makedirs(os.path.join(ROOT, 'reports'), exist_ok=True)
    csv_path = os.path.join(ROOT, 'reports', f'vod_fulltest_{stamp}_broadband.csv')
    md_path = os.path.join(ROOT, 'reports', f'vod_fulltest_{stamp}_broadband.md')
    cols = ['idx', 'key', 'name', 'type', 'kind', 'status', 'classes', 'total',
            'search_a', 'search_b', 'strict', 'play', 'ms', 'detail', 'note']
    with io.open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, '') for k in cols})

    by_kind = {}
    for r in rows:
        a = by_kind.setdefault(r['kind'], {'n': 0, 'ok': 0, 'fail': 0, 'untested': 0})
        a['n'] += 1
        if r['status'] == 'OK':
            a['ok'] += 1
        elif r['status'] == 'FAIL':
            a['fail'] += 1
        else:
            a['untested'] += 1
    cms = [r for r in rows if r['kind'] == 'CMS']
    cms_ok = [r for r in cms if r['status'] == 'OK']
    strict_ok = [r for r in cms if r['strict'] == 'YES']
    play_ok = [r for r in cms if r['play'] == 'OK']
    ext_rows = [r for r in rows if r['kind'] in ('ENGINE_JS', 'PLATFORM', 'PY')]
    ext_ok = [r for r in ext_rows if r['status'] == 'OK']
    ext_fail = [r for r in ext_rows if r['status'] == 'FAIL']

    lines = [
        f'# 点播源全量实测 · 小区宽带 · {datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}',
        '',
        f'- 配置：`{os.path.relpath(cfg, ROOT)}`',
        f'- 环境：本机小区宽带直连（运行时清除 http_proxy/https_proxy）',
        f'- 源总数：**{len(rows)}**',
        '',
        '## 分层覆盖',
        '',
        '| 类型 | 数量 | HTTP 可达/通过 | 失败 | 未覆盖 | 说明 |',
        '|---|---:|---:|---:|---:|---|',
    ]
    desc = {
        'CMS': 'ac=list/detail/search + 首集 m3u8 全链路 HTTP 实测',
        'ENGINE_JS': '仅校验 ext 脚本可达；搜索/播放需 App drpy2 引擎',
        'PLATFORM': '仅校验 ext 脚本可达；搜索/播放需真机',
        'PY': '仅校验 ext 可达；PY 蜘蛛执行需真机',
        'CSP': '内置 spider，HTTP 层无法执行，不计失败率',
        'OTHER': '未知形态，需真机',
    }
    for k, a in sorted(by_kind.items(), key=lambda x: -x[1]['n']):
        lines.append(f'| {k} | {a["n"]} | {a["ok"]} | {a["fail"]} | {a["untested"]} | {desc.get(k, "")} |')
    lines += [
        '',
        '## 关键结论',
        '',
        f'- CMS 采集接口：{len(cms_ok)}/{len(cms)} 可拉到合法 JSON 且分类/总量非空。',
        f'- 严格搜索（庆余年/三体，命中或 total 显著下降）：{len(strict_ok)}/{len(cms)}。',
        f'- 首集播放探测：{len(play_ok)}/{len(cms)} 返回 m3u8 或非空二进制。',
        f'- 外链脚本/平台源 ext：{len(ext_ok)}/{len(ext_rows)} 可达，失败 {len(ext_fail)}。',
        '- 内置 csp 与 PY 源不纳入 HTTP 通过率分母；type3 搜索/播放必须真机判读。',
        '',
        '## 失败明细（前 30）',
        '',
    ]
    bad = [r for r in rows if r['status'] == 'FAIL'][:30]
    if bad:
        for r in bad:
            lines.append(f"- `{r['key']}` {r['name']}：{r['note']}")
    else:
        lines.append('- 无')
    io.open(md_path, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
    return csv_path, md_path, lines


def main():
    cfg = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_CFG
    d = json.load(io.open(cfg, encoding='utf-8'))
    sites = d['sites']
    for i, s in enumerate(sites, 1):
        s['_idx'] = i
    print(f'点播源全量实测 · {len(sites)} 站 · {time.strftime("%Y-%m-%d %H:%M")}')
    t0 = time.time()
    with cf.ThreadPoolExecutor(max_workers=WORKERS) as ex:
        for i, row in enumerate(ex.map(test_site, sites), 1):
            RESULTS.append(row)
            if i % 50 == 0:
                print(f'  已测 {i}/{len(sites)}', flush=True)
    csv_path, md_path, lines = write_reports(RESULTS, cfg)
    print('\n' + '\n'.join(lines))
    print(f'\n耗时 {time.time()-t0:.0f}s')
    print('明细：', csv_path)
    print('报告：', md_path)


if __name__ == '__main__':
    main()
