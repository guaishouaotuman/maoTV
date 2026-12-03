# -*- coding: utf-8 -*-
"""无头链路验证 v2：搜索→详情→播放→分片，四步全链路（真机 V4/V5/V6 等价验证）。

v1 判据缺陷：m3u8 索引本身仅 100~118 字节，被误判为"播放失败"。
v2 修正：
  - 识别 #EXTM3U 索引 → 解析第一个分片 → 探测分片出流（真正能出画面的判据）
  - 二进制流（mp4/flv/ts）→ 有数据即通过
  - HTML 分享页（网盘/中转）→ 标记 NEEDS_CLIENT（真机需客户端解析，非本机可判）
  - 4xx/5xx/000/空 → 真失败
并发 ≤8（铁律）。只验证不改配置。
"""
import concurrent.futures as cf
import io
import json
import re
import subprocess
import time
from collections import Counter
from urllib.parse import quote, urlsplit, urlunsplit, parse_qsl, urlencode, urljoin

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
KW = '庆余年'
ROOT = r'D:\AI\WorkBuddy\2026-11-30-09-00-21'


def curl(url, t=15, extra=None, rng=None):
    args = ['curl', '-sL', '--compressed', '-m', str(t), '-A', UA]
    if rng:
        args += ['-r', rng]
    if extra:
        args += extra
    args += ['-w', '\n__HTTP__%{http_code}', url]
    try:
        r = subprocess.run(args, capture_output=True, timeout=t + 20)
    except subprocess.TimeoutExpired:
        return None, 'TIMEOUT'
    raw = r.stdout
    body, _, code = raw.rpartition(b'\n__HTTP__')
    return body, code.decode('ascii', 'ignore').strip()


def api_base(api):
    p = urlsplit(api)
    q = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True)
         if k.lower() not in ('ac', 'wd', 'pg', 'ids')]
    return urlunsplit((p.scheme, p.netloc, p.path, urlencode(q), ''))


def jget(body):
    if not body:
        return None
    try:
        return json.loads(body.decode('utf-8', 'ignore'))
    except Exception:
        m = re.search(rb'"total"\s*:\s*"?(\d+)', body)
        return {'_raw_total': int(m.group(1))} if m else None


def total_of(j):
    if not isinstance(j, dict):
        return None
    for k in ('total', 'total_count', 'count', '_raw_total'):
        if k in j:
            try:
                return int(str(j[k]).strip('"'))
            except Exception:
                pass
    lst = j.get('list')
    return len(lst) if isinstance(lst, list) else None


def first_item(j):
    if not isinstance(j, dict):
        return None
    lst = j.get('list') or j.get('data')
    return lst[0] if isinstance(lst, list) and lst else None


def play_urls(vod):
    out = []
    for key in ('vod_play_url', 'vod_play_list', 'play_url'):
        v = vod.get(key)
        if not v:
            continue
        if isinstance(v, list):
            for x in v:
                if isinstance(x, dict):
                    u = x.get('url') or x.get('play_url')
                    if u:
                        out.append(str(u))
                elif isinstance(x, str):
                    out.append(x)
        elif isinstance(v, str):
            for seg in re.split(r'[#\n]', v):
                if '$' in seg:
                    seg = seg.rsplit('$', 1)[-1]
                seg = seg.strip()
                if seg.startswith(('http://', 'https://')):
                    out.append(seg)
    return out


def probe_stream(url, referer='', depth=0):
    """探测播放地址，返回 (kind, ok, detail)。"""
    extra = ['-H', 'Referer: ' + referer] if referer else []
    body, code = curl(url, t=14, rng='0-16384', extra=extra)
    if not body:
        return 'EMPTY', False, f'code={code} bytes=0'
    head = body.lstrip()[:300]
    # m3u8 索引
    if head.startswith(b'#EXTM3U'):
        txt = body.decode('utf-8', 'ignore')
        lines = [l.strip() for l in txt.splitlines() if l.strip() and not l.startswith('#')]
        if not lines:
            return 'M3U8_EMPTY', False, '索引无分片'
        seg = urljoin(url, lines[0])
        if depth >= 1:
            return 'M3U8', True, f'索引含 {len(lines)} 分片'
        sbody, scode = curl(seg, t=14, rng='0-16384', extra=extra)
        if sbody and scode in ('200', '206') and len(sbody) > 512:
            return 'M3U8+SEGMENT', True, f'{len(lines)}分片, 分片{scode}/{len(sbody)}B'
        return 'M3U8_SEG_FAIL', False, f'分片{scode}/{len(sbody) if sbody else 0}B'
    # HTML（分享页/错误页）
    if head.lower().startswith((b'<!doctype', b'<html', b'<?xml', b'<head')):
        is_share = any(k in url.lower() for k in ('pan.', 'drive.', 'share/', '.com/s/', '123', 'uc.cn', 'quark'))
        return ('SHARE_PAGE' if is_share else 'HTML_ERROR'), False, f'code={code} html={len(body)}B'
    # 二进制流
    if code in ('200', '206') and len(body) >= 256:
        return 'BINARY_STREAM', True, f'{code}/{len(body)}B'
    return 'WEAK', False, f'code={code} bytes={len(body)}'


def verify(site):
    name = site.get('name', '')
    api = site.get('api', '')
    base = api_base(api)
    sp = urlsplit(api)
    referer = sp.scheme + '://' + sp.netloc + '/'
    r = {'name': name, 'type': site.get('type'), 'api': api}
    sep = '&' if '?' in base else '?'
    # V4 搜索
    body, code = curl(base + sep + 'ac=detail&wd=' + quote(KW) + '&pg=1', t=14)
    j = jget(body)
    st = total_of(j)
    item = first_item(j)
    titles = [str(x.get('vod_name', '')) for x in (j.get('list') or [])[:8] if isinstance(x, dict)] if isinstance(j, dict) else []
    hit = sum(1 for t in titles if KW[:2] in t)
    bbody, _ = curl(base + sep + 'ac=detail&pg=1', t=12)
    bt = total_of(jget(bbody))
    real = bool(hit > 0 or (bt and st and st < bt * 0.6))
    r['search'] = {'code': code, 'total': st, 'base_total': bt, 'hit': hit, 'real': real, 'sample': titles[:3]}
    if not item:
        r['verdict'] = 'V4_FAIL'
        return r
    # V5 详情
    vid = item.get('vod_id') or item.get('id')
    if not vid:
        r['verdict'] = 'V5_NOID'
        return r
    dbody, dcode = curl(base + sep + 'ac=detail&ids=' + str(vid), t=12)
    ditem = first_item(jget(dbody))
    urls = play_urls(ditem) if ditem else []
    r['detail'] = {'code': dcode, 'id': str(vid)[:60], 'play_count': len(urls)}
    if not urls:
        r['verdict'] = 'V5_FAIL'
        return r
    # V6 播放（最多试 3 条线路）
    attempts = []
    best = None
    for u in urls[:3]:
        kind, ok, detail = probe_stream(u, referer)
        attempts.append({'url': u[:130], 'kind': kind, 'ok': ok, 'detail': detail})
        if ok:
            best = attempts[-1]
            break
        if kind == 'SHARE_PAGE':
            best = attempts[-1]
            break
    r['play'] = {'attempts': attempts}
    if any(a['ok'] for a in attempts):
        r['verdict'] = 'PASS'
    elif best and best['kind'] == 'SHARE_PAGE':
        r['verdict'] = 'NEEDS_CLIENT'
    elif not real:
        r['verdict'] = 'SEARCH_FAKE'
    else:
        r['verdict'] = 'PLAY_FAIL'
    return r


def main():
    d = json.load(io.open(ROOT + r'\maotv_repo\output\vod_fongmi_v23.json', encoding='utf-8'))
    sites = [s for s in d['sites'] if s.get('searchable') == 1 and s.get('type') in (1, 4)]
    print(f'无头链路验证 v2：{len(sites)} 个源，关键词={KW}，并发=6')
    t0 = time.time()
    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        results = list(ex.map(verify, sites))
    out = ROOT + r'\maotv_tmp\headless_verify_v2_result.json'
    io.open(out, 'w', encoding='utf-8').write(json.dumps(results, ensure_ascii=False, indent=2))
    c = Counter(x['verdict'] for x in results)
    print(f'\n用时 {time.time()-t0:.0f}s  结果: {dict(c)}')
    for x in results:
        plays = x.get('play', {}).get('attempts', [])
        p = plays[0] if plays else {}
        print(f"  {x['verdict']:12} {x['name'][:20]:22} 搜{x['search']['total']}/{x['search']['base_total']} "
              f"详情{x.get('detail',{}).get('play_count','-')}路 播放{p.get('kind','-'):14} {p.get('detail','')[:40]}")
    print('明细:', out)


if __name__ == '__main__':
    main()
