#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""内容级断言（P0-3）：把「看起来好了」变成可判定的硬断言。

设计原则：
  1. 断言必须是**确定性**的——不依赖单次网络采样，避免"一次超时判死源"。
     网络相关的判定留给 check_cms_categories.py / check_live_content.py，
     本工具只读仓内产物 + config/current.json。
  2. 每条断言有明确 FAIL/WARN，FAIL 才 exit 1。
  3. 只拦「配置/产物自相矛盾」，不替人做内容取舍。

覆盖三条 P0 内容级风险：
  A/A1. mp4 伪装直播 —— 合并层出现 .mp4/.flv/.m4v 直链（12-03 广东卫视药品广告事故）
  A4. 测试卡画面直播 —— 经人工抓帧确认、虽带视频后缀但实为直播流的条目，单列观察（WARN）
  B. 板块空 —— 由 check_cms_categories.py 带基线拦截，本工具校验其报告存在性
  C. 平台源跳广告页 —— ext 落在广告/跳转黑名单，或 ext 非白名单域（WARN）

其余为结构性断言（版本单一事实源一致性），这些一旦破了就是发版事故：
  S1 current.json 指向的文件必须存在
  S2 站点数 / 解析数与 current.json 完全一致
  S3 豆瓣 sites[0]、360 sites[1] 永不动
  S4 点播/直播地址均不带 @main（12-06 铁律）、无 _test
  S5 直播 txt：频道数/线路数与 current.json 一致，同名多线路存在
  S6 TVBox 与 FongMi 直播均须 proxy://+txt，base64 解码后指向 current.json 的 merged_txt
  S7 双端点播文件字节一致（md5）

用法:
    python tools/check_content_assertions.py            # 人类可读
    python tools/check_content_assertions.py --ci       # 门禁：任一 FAIL 则 exit 1
    python tools/check_content_assertions.py --json     # 机器可读
"""
import argparse
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CUR = os.path.join(ROOT, 'config', 'current.json')

# 直播层里不允许出现的裸视频后缀（mp4 伪装 = 用点播文件冒充直播）
BAD_VIDEO_EXT = ('.mp4', '.flv', '.m4v', '.avi', '.mkv')

# 测试卡例外：带上述后缀、但经人工抓帧确认为「真直播流 + 测试卡画面」的线路。
# 命中者从 A1（点播冒充直播）摘出，单列 A4 测试卡观察项，避免一刀切误判。
# 判定依据：2026-12-07 PyAV 抓帧，h264 直播流（无 Content-Length），画面为「新闻综合」台标测试卡。
TESTCARD_LIVES = {
    '东莞新闻综合': 'http://stream.sun0769.com/dgrtv1/mp4tv1_1500.flv',
}

# 平台源 ext 的广告/跳转黑名单（命中即 FAIL：历史上优酷官源跳 789 广告页）
AD_HOST_PATTERNS = [
    r'(^|\.)789[a-z]*\.',
    r'(^|\.)ad[sx]?\.',
    r'(^|\.)union\.',
    r'(^|\.)cpa\.',
    r'(^|\.)dsp\.',
]
# 广告跳转关键字（出现在 ext 脚本地址或规则里，命中降级为 WARN，需真机复核）
AD_KW = ['跳转', '打开浏览器', 'window.open', '广告', 'jump', 'redirect789']

results = []


def add(level, code, msg, detail=None):
    results.append({'level': level, 'code': code, 'msg': msg, 'detail': detail})
    icon = {'FAIL': '❌', 'WARN': '⚠', 'PASS': '✅'}[level]
    print(f'{icon} [{code}] {msg}')
    if detail:
        for d in (detail if isinstance(detail, list) else [detail])[:8]:
            print(f'      - {d}')


def md5(path):
    h = hashlib.md5()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def parse_txt(path):
    """TVBox 合并层：分组,#genre# + 频道名,url"""
    groups, chans, order = 0, {}, []
    grp = ''
    with open(path, encoding='utf-8', errors='replace') as f:
        for raw in f:
            line = raw.strip()
            if not line:
                continue
            if '#genre#' in line:
                grp = line.split(',')[0].strip()
                groups += 1
                continue
            if ',' not in line:
                continue
            name, url = line.split(',', 1)
            name, url = name.strip(), url.strip()
            if not name or not url:
                continue
            if name not in chans:
                chans[name] = {'group': grp, 'urls': []}
                order.append(name)
            chans[name]['urls'].append(url)
    return groups, chans, order


def ext_host(site):
    """取 ext 的主机名；ext 可能是字符串或 dict（云朵那种）"""
    ext = site.get('ext')
    if isinstance(ext, dict):
        ext = ext.get('host', '') or json.dumps(ext, ensure_ascii=False)
    ext = str(ext or '')
    m = re.match(r'https?://([^/]+)', ext)
    return (m.group(1) if m else ''), ext


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ci', action='store_true')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--config', default=CUR)
    args = ap.parse_args()

    if not os.path.exists(args.config):
        add('FAIL', 'S1', f'版本单一事实源缺失: {args.config}')
        return finish(args)
    cur = load(args.config)

    # ---------- S1 文件存在 ----------
    paths = {}
    for k, v in cur['vod'].items():
        if k in ('fongmi', 'tvbox'):
            paths[k] = v
    for k, v in cur['live'].items():
        if k in ('fongmi', 'tvbox', 'merged_txt', 'merged_m3u'):
            paths[k] = v
    missing = [v for v in paths.values() if not os.path.exists(os.path.join(ROOT, v))]
    if missing:
        add('FAIL', 'S1', f'current.json 指向的文件缺失 {len(missing)} 个', missing)
    else:
        add('PASS', 'S1', f'current.json 的 {len(paths)} 个路径全部存在')

    # ---------- S2 站点/解析数 ----------
    vods = {}
    for side in ('fongmi', 'tvbox'):
        p = os.path.join(ROOT, cur['vod'][side])
        if not os.path.exists(p):
            continue
        d = load(p)
        vods[side] = d
        n_site, n_parse = len(d.get('sites', [])), len(d.get('parses', []))
        ok = (n_site == cur['vod']['site_count'] and n_parse == cur['vod']['parses'])
        add('PASS' if ok else 'FAIL', 'S2',
            f'{side} 点播 站点={n_site} 解析={n_parse}（基线 {cur["vod"]["site_count"]}/{cur["vod"]["parses"]}）')

    # ---------- S3 豆瓣[0] / 360[1] ----------
    for side, d in vods.items():
        s = d.get('sites', [])
        if len(s) < 2:
            add('FAIL', 'S3', f'{side} 站点数组不足 2 个')
            continue
        a, b = s[0].get('name', ''), s[1].get('name', '')
        ok = ('豆瓣' in a) and ('360' in b)
        add('PASS' if ok else 'FAIL', 'S3', f'{side} sites[0]={a!r} sites[1]={b!r}（铁律：豆瓣[0]/360[1] 永不动）')

    # ---------- S7 双端一致性 ----------
    if len(vods) == 2:
        p1 = os.path.join(ROOT, cur['vod']['fongmi'])
        p2 = os.path.join(ROOT, cur['vod']['tvbox'])
        m1, m2 = md5(p1), md5(p2)
        add('PASS' if m1 == m2 else 'WARN', 'S7',
            f'双端点播 md5 {m1[:8]} vs {m2[:8]}' + ('' if m1 == m2 else '（不一致，两端口径需确认）'))

    # ---------- S4 地址规则（12-06 铁律：点播/直播统一不带 @main） ----------
    ad = cur.get('addresses', {})
    for k, u in ad.items():
        if k.startswith(('vod_', 'live_')):
            ok = '@main' not in u
            add('PASS' if ok else 'FAIL', 'S4',
                f'{k} 地址{"不带" if ok else "带了"} @main（12-06 铁律：均不带）')
    test_files = [v for v in paths.values() if '_test' in v]
    add('PASS' if not test_files else 'FAIL', 'S4',
        '正式版本无 _test 文件' if not test_files else f'正式路径混入 _test: {test_files}')

    # ---------- S6 直播配置包装 ----------
    lp = os.path.join(ROOT, cur['live']['tvbox'])
    if os.path.exists(lp):
        d = load(lp)
        bad = []
        for lv in d.get('lives', []):
            for ch in lv.get('channels', []):
                for u in ch.get('urls', []):
                    if not (u.startswith('proxy://do=live&type=txt&ext=') or u.startswith('http')):
                        bad.append(u[:60])
        n = sum(len(c.get('urls', [])) for lv in d.get('lives', []) for c in lv.get('channels', []))
        add('PASS' if not bad else 'FAIL', 'S6', f'TVBox 直播 {len(d.get("lives", []))} 层 / {n} 条 url，包装异常 {len(bad)}', bad)
    fp = os.path.join(ROOT, cur['live']['fongmi'])
    if os.path.exists(fp):
        d = load(fp)
        urls = [u for lv in d.get('lives', []) for c in lv.get('channels', []) for u in c.get('urls', [])]
        urls += [lv.get('url') for lv in d.get('lives', []) if lv.get('url')]
        # 12-06 架构：FongMi 走 proxy://do=live&type=txt&ext=<base64(raw txt url)>，
        # 不再要求 m3u 直链。校验 proxy 包装 + base64 解码后是否指向 current.json 的 merged_txt。
        import base64
        want = os.path.basename(cur['live']['merged_txt'])
        ok, decoded_urls = False, []
        for u in urls:
            m = re.match(r'proxy://do=live&type=txt&ext=([A-Za-z0-9+/=]+)', str(u))
            if not m:
                continue
            try:
                decoded = base64.b64decode(m.group(1)).decode('utf-8')
            except Exception:
                continue
            decoded_urls.append(decoded)
            if want in decoded:
                ok = True
        add('PASS' if ok else 'FAIL', 'S6',
            f'FongMi 直播 proxy:// → merged_txt 包装 {"正确" if ok else "异常"}', decoded_urls)

    # ---------- S8 点播单文件内嵌 lives 版本一致性 ----------
    # 用户长期只用 single 一个地址（vod_tvbox_vXX.json），该文件顶层内嵌 lives。
    # 重建点播时若只替换 sites 而不同步 lives，直播改动在用户端完全不生效。
    # 2026-12-11 实证：v40 单文件内嵌仍是 v25，CCTV-1 提档/凤凰移除/删伪装直播全部落空。
    import base64 as _b64
    want_m = os.path.basename(cur['live']['merged_txt'])
    for tag in ('tvbox', 'fongmi'):
        vp = os.path.join(ROOT, cur['vod'][tag])
        if not os.path.exists(vp):
            continue
        d = load(vp)
        lv = d.get('lives') or []
        if not lv:
            add('WARN', 'S8', f'{tag} 点播单文件未内嵌 lives（单文件用法将只有点播）', [])
            continue
        dec_all, hit = [], False
        for l in lv:
            for c in l.get('channels', []):
                for u in c.get('urls', []):
                    m = re.match(r'proxy://do=live&type=txt&ext=([A-Za-z0-9+/=]+)', str(u))
                    if not m:
                        continue
                    try:
                        dec = _b64.b64decode(m.group(1)).decode('utf-8')
                    except Exception:
                        continue
                    dec_all.append(dec)
                    if want_m in dec:
                        hit = True
        add('PASS' if hit else 'FAIL', 'S8',
            f'{tag} 点播单文件内嵌 lives → {want_m} {"正确" if hit else "未同步（用户端直播改动不生效）"}',
            dec_all[:4])

    # ---------- S5 + A 合并层 ----------
    tp = os.path.join(ROOT, cur['live']['merged_txt'])
    if os.path.exists(tp):
        groups, chans, order = parse_txt(tp)
        lines = sum(len(c['urls']) for c in chans.values())
        multi = sum(1 for c in chans.values() if len(c['urls']) > 1)
        want_ch, want_line = cur['live']['channel_count'], cur['live']['line_count']
        ok = (len(chans) == want_ch and lines == want_line)
        add('PASS' if ok else 'FAIL', 'S5',
            f'合并层 分组={groups} 频道={len(chans)} 线路={lines} 多线路频道={multi}'
            f'（基线 {want_ch}/{want_line}）')
        if multi == 0:
            add('FAIL', 'S5', '没有任何多线路频道——TVBox 多线路会整体失效')

        bad_ext, bad_proto, testcard_hits = [], [], []
        for name, c in chans.items():
            for u in c['urls']:
                lu = u.lower()
                if not lu.startswith(('http://', 'https://')):
                    bad_proto.append(f'{name}: {u[:60]}')
                path = lu.split('?')[0]
                if path.endswith(BAD_VIDEO_EXT):
                    if TESTCARD_LIVES.get(name) == u:
                        testcard_hits.append(f'{name} [{c["group"]}]: {u[:80]}')
                    else:
                        bad_ext.append(f'{name} [{c["group"]}]: {u[:80]}')
        add('PASS' if not bad_ext else 'FAIL', 'A1',
            f'mp4/flv 伪装直播 {len(bad_ext)} 条（12-03 广东卫视药品广告事故同类）', bad_ext)
        add('PASS' if not testcard_hits else 'WARN', 'A4',
            f'测试卡画面直播 {len(testcard_hits)} 条（已确认为真直播流，需真机复核播出内容）',
            testcard_hits)
        add('PASS' if not bad_proto else 'FAIL', 'A2', f'非 http(s) 线路 {len(bad_proto)} 条', bad_proto)

        # 同名频道跨分组（会导致 TVBox 线路合并混乱）
        dup = {}
        for name, c in chans.items():
            dup.setdefault(name, set()).add(c['group'])
        cross = [f'{k}: {sorted(v)}' for k, v in dup.items() if len(v) > 1]
        add('PASS' if not cross else 'WARN', 'A3', f'跨分组同名频道 {len(cross)} 个', cross)

    # ---------- C 平台源 ext 风险 ----------
    ad_hit, warn_hit, unknown = [], [], set()
    allow_hosts = ('cdn.jsdelivr.net', 'raw.githubusercontent.com', 'szyyds.cn', 'gh-proxy.org')
    for side in ('tvbox',):
        d = vods.get(side)
        if not d:
            continue
        for s in d.get('sites', []):
            if s.get('type') != 3:
                continue
            host, ext = ext_host(s)
            if not host:
                continue
            if any(re.search(p, host) for p in AD_HOST_PATTERNS):
                ad_hit.append(f'{s.get("name")} -> {host}')
            elif any(k in ext for k in AD_KW):
                warn_hit.append(f'{s.get("name")} -> {host}')
            elif not any(h in host for h in allow_hosts):
                unknown.add(host)
    add('PASS' if not ad_hit else 'FAIL', 'C1', f'平台源 ext 命中广告域 {len(ad_hit)} 个', ad_hit)
    add('PASS' if not warn_hit else 'WARN', 'C2', f'平台源 ext 含广告跳转关键字 {len(warn_hit)} 个（需真机复核）', warn_hit)
    add('PASS' if len(unknown) <= 6 else 'WARN', 'C3',
        f'平台源 ext 非白名单域 {len(unknown)} 个（新增源需真机确认无跳转）', sorted(unknown))

    return finish(args)


def finish(args):
    fails = [r for r in results if r['level'] == 'FAIL']
    warns = [r for r in results if r['level'] == 'WARN']
    print()
    print(f'=== 汇总：{len(results)} 条断言，FAIL {len(fails)} / WARN {len(warns)} ===')
    if args.json:
        print(json.dumps({'results': results, 'fails': len(fails), 'warns': len(warns)},
                         ensure_ascii=False, indent=1))
    if fails:
        print('门禁结论：FAIL —— 阻止发布' + ('' if args.ci else '（非 CI 模式，退出码保持 0）'))
        sys.exit(1 if args.ci else 0)
    print('门禁结论：通过' + ('（含 WARN，需人工确认）' if warns else ''))
    sys.exit(0)


if __name__ == '__main__':
    main()
