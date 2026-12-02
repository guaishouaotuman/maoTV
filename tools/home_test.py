# -*- coding: utf-8 -*-
"""家庭电脑一键实测（HTTP 层，不需要电视盒）。

用法：
  python tools/home_test.py            # 全部测试
  python tools/home_test.py live      # 只测直播
  python tools/home_test.py search    # 只测搜索白名单
  python tools/home_test.py filter    # 只测 360 筛选
  python tools/home_test.py cnflix    # 只测 CNFLIX 全集
  python tools/home_test.py subs      # 只测订阅与平台源可达性

只依赖标准库 + curl。跑完把控制台最后的「汇总」截图或复制发回来即可。
"""
import concurrent.futures as cf
import io
import json
import os
import re
import subprocess
import sys
import time
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36'
PIN = '2600cea2e6c753e3249fc90fe2564b764149a304'
V20_URL = f'https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@{PIN}/output/vod_fongmi_v20.json'
RESULTS = []


def curl(url, t=15, extra=None, raw=False):
    args = ['curl', '-sL', '--compressed', '-m', str(t), '-A', UA] + (extra or []) + [url]
    r = subprocess.run(args, capture_output=True, timeout=t + 15)
    b = r.stdout
    return b if raw else b.decode('utf-8', 'ignore')


def rec(name, ok, detail):
    RESULTS.append((name, bool(ok), detail))
    print(f"  [{'✓' if ok else '✗'}] {name}  {detail}")


def test_live():
    print('\n== T1 直播精选源（48 频道逐条出流探测） ==')
    m3u_path = os.path.join(ROOT, 'live', 'iptv_cctv_ws.m3u')
    if os.path.exists(m3u_path):
        m3u = io.open(m3u_path, encoding='utf-8', errors='ignore').read()
    else:
        m3u = curl(f'https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@{PIN}/live/iptv_cctv_ws.m3u', 20)
    if '#EXTM3U' not in m3u[:20]:
        rec('直播精选源获取', False, '本地与线上都没拿到 m3u')
        return
    chans, name, group = [], None, ''
    for line in io.StringIO(m3u):
        line = line.strip()
        if line.startswith('#EXTINF'):
            g = re.search(r'group-title="([^"]*)"', line)
            group = g.group(1) if g else ''
            name = line.split(',')[-1].strip()
        elif line.startswith('#') or not line:
            continue
        elif name:
            chans.append({'name': name, 'group': group, 'url': line})
            name = None

    def probe(c):
        try:
            raw = curl(c['url'], t=8, extra=['-r', '0-4096', '-w', '\n%{http_code}'], raw=True)
            body, _, code = raw.rpartition(b'\n')
            code = code.decode('ascii', 'ignore').strip()
            ok = code in ('200', '206') and len(body) > 0 and (body.lstrip()[:7] == b'#EXTM3U' or body.lstrip()[:1] != b'<')
            return c, ok, code
        except Exception:
            return c, False, 'ERR'

    t0 = time.time()
    with cf.ThreadPoolExecutor(max_workers=16) as ex:
        probed = list(ex.map(probe, chans))
    ok = [c for c, good, _ in probed if good]
    dead = [(c, code) for c, good, code in probed if not good]
    rec('直播精选源可出流', len(ok) >= len(chans) * 0.7,
        f'{len(ok)}/{len(chans)} 频道（{time.time()-t0:.0f}s）')
    by = {}
    for c, good, _ in probed:
        a = by.setdefault(c['group'] or '其他', [0, 0])
        a[0] += 1
        if good:
            a[1] += 1
    for g, (t, a) in sorted(by.items(), key=lambda x: -x[1][0]):
        print(f"    {g}: {a}/{t}")
    if dead:
        print('    死亡频道: ' + '、'.join(f"{c['name']}({code})" for c, code in dead[:12]))

    print('  -- EPG --')
    b = curl('https://epg.pw/xmltv/epg_CN.xml', t=40, raw=True)
    rec('EPG 节目单可达', b[:5] in (b'<?xml', b'<tv') or b[:2] == b'<?', f'{len(b)} 字节')


def test_search():
    print('\n== T2 搜索白名单严格复验（wd=庆余年） ==')
    wl = os.path.join(ROOT, 'reports', 'search_whitelist_v20.json')
    d = json.load(io.open(wl, encoding='utf-8'))
    cms = [x for x in d['list'] if x['type'] in (1, 4)]
    v20 = json.load(io.open(os.path.join(ROOT, 'output', 'vod_fongmi_v20.json'), encoding='utf-8'))
    sites = {s['key']: s for s in v20['sites']}
    KW = quote('庆余年')
    real, fake, dead = 0, [], []
    for x in cms:
        s = sites.get(x['key'])
        if not s:
            continue
        api = s['api']
        sep = '&' if '?' in api else '?'
        try:
            j = json.loads(curl(api.rstrip('&') + sep + f'ac=detail&wd={KW}&pg=1', t=12))
            lst = j.get('list') or []
            hit = sum(1 for i in lst if '庆' in str(i.get('vod_name', '')))
            tot = j.get('total') or 0
            base = x.get('total') or tot
            if hit > 0 or (tot and base and tot < base * 0.5):
                real += 1
            else:
                fake.append(x['name'])
        except Exception as e:
            dead.append(f"{x['name']}({str(e)[:16]})")
    rec('CMS 真搜索源', real >= 15, f'真 {real} 个｜假 {len(fake)}｜接口异常 {len(dead)}')
    if fake:
        print('    假搜索（应从白名单剔除）: ' + '、'.join(fake[:10]))
    if dead:
        print('    接口异常: ' + '、'.join(dead[:8]))
    print('    注：type3 平台源（B站/虎牙/CNFLIX 等）的搜索要用 App 真机测，HTTP 层测不了')


def test_filter():
    print('\n== T3 360 筛选参数 ==')
    api = 'https://www.360zy.com/api.php/provide/vod/'
    base = json.loads(curl(api + '?ac=detail&t=6&pg=1', t=12)).get('total')
    y = json.loads(curl(api + '?ac=detail&t=6&pg=1&year=2025', t=12)).get('total')
    h = json.loads(curl(api + '?ac=detail&t=6&pg=1&h=24', t=12)).get('total')
    rec('年份筛选 year=2025', y is not None and base and y < base * 0.5, f'{base} → {y}')
    rec('更新时间 h=24', h is not None and base and h < base, f'{base} → {h}')


def test_cnflix():
    print('\n== T4 CNFLIX 全集（剧集 622622 应有 34 集） ==')
    try:
        h = curl('https://www.cnflix.tv/detail/622622/', t=20,
                 extra=['-H', 'Referer: https://www.cnflix.tv/'])
        links = re.findall(r'/play/\d+-(\d+)-(\d+)/', h)
        eps = sorted({int(a) for a, b in links})
        rec('CNFLIX 详情可达', bool(links), f'分集链接 {len(links)} 条')
        rec('CNFLIX 全集', len(eps) >= 30, f'集数 1..{max(eps) if eps else 0}（共 {len(eps)} 集）')
    except Exception as e:
        rec('CNFLIX 详情', False, str(e)[:40])


def test_subs():
    print('\n== T5 订阅与平台源可达性 ==')
    try:
        v20 = json.loads(curl(V20_URL, t=30))
        n_search = sum(1 for s in v20['sites'] if s.get('searchable') == 1)
        rec('v20 订阅可达', len(v20['sites']) == 751, f'{len(v20["sites"])} 站，searchable {n_search}')
    except Exception as e:
        rec('v20 订阅可达', False, str(e)[:50])
        return
    pins = {
        'plat_bili': 'drpy/bilibili_vod.js', 'plat_huya': 'drpy/huya_vod.js',
        'plat_kpl': 'drpy/kpl_vod.js', 'plat_cnflix': 'drpy/cnflix.js',
        'plat_360zy': 'drpy/s360_vod.js', 'plat_kuaiche': 'drpy/kuaiche_vod.js',
        'plat_bililive': 'drpy/bilibili_live_v6.js',
    }
    bad = []
    for s in v20['sites']:
        if s['key'] in pins:
            try:
                b = curl(s['ext'], t=25, raw=True)
                if len(b) < 1000:
                    bad.append(s['key'])
            except Exception:
                bad.append(s['key'])
    rec('7 个平台源 ext 可达', not bad, ('全部 200' if not bad else '异常: ' + '、'.join(bad)))
    print('    注：ext 是 jsDelivr 文件，偶发 0 字节时重跑一次即可')


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else 'all'
    os.chdir(ROOT)
    print('maoTV 家庭电脑实测 ·', time.strftime('%Y-%m-%d %H:%M'))
    if only in ('all', 'subs'):
        test_subs()
    if only in ('all', 'live'):
        test_live()
    if only in ('all', 'search'):
        test_search()
    if only in ('all', 'filter'):
        test_filter()
    if only in ('all', 'cnflix'):
        test_cnflix()
    print('\n===== 汇总 =====')
    npass = 0
    for name, ok, detail in RESULTS:
        print(f"[{'✓' if ok else '✗'}] {name}: {detail}")
        npass += ok
    print(f'\n通过 {npass}/{len(RESULTS)}。把这一段截图或复制发给工作区即可。')


if __name__ == '__main__':
    main()
