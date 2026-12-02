#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
EPG 自动提取 + 台标回退候选（P2-2）。参考 Guovin open_subscribe_epg / open_subscribe_logo：
  - 从 m3u 头部 #EXTM3U 的 x-tvg-url / url-tvg 属性自动提取 EPG 源
  - 同时扫描正文中的 epg 域名作为候选 EPG 源
  - 台标：优先用订阅源 tvg-logo，缺失则从候选频道名匹配台标库（仅产出候选）

⚠️ 历史铁律：「台标必须全部取消，列表才整齐」。本工具**默认不写入 tvg-logo**，
   仅产出候选报告，需用户明确确认后才可启用（--enable-logo）。

用法:
    python tools/epg_enhance.py --input output/iptv2_v13.m3u
    python tools/epg_enhance.py --input output/iptv2_v13.m3u --enable-logo   # 仅生成候选文件，不改原m3u
产物:
    reports/epg_candidates.json     EPG 源候选 + 台标候选
    reports/epg_enhance_report.md   决策报告
"""
import argparse
import json
import os
import re
from datetime import datetime
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EPG_DOMAINS = ('epg.pw', 'epg.51zmt', 'tvg.cn', 'livepgc', 'epg', 'xmltv')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--input', default=os.path.join(ROOT, 'output', 'iptv2_v13.m3u'))
    ap.add_argument('--enable-logo', action='store_true', help='生成台标候选（默认关闭，遵守取消台标铁律）')
    args = ap.parse_args()

    txt = open(args.input, encoding='utf-8').read()
    lines = txt.splitlines()

    # 1. 头部属性提取
    header_epg = []
    for line in lines[:5]:
        if line.startswith('#EXTM3U'):
            for attr in ('x-tvg-url', 'url-tvg', 'tvg-url'):
                m = re.search(attr + r'="([^"]+)"', line, re.I)
                if m:
                    header_epg += [u.strip() for u in m.group(1).split(',') if u.strip()]

    # 2. 正文 EPG 源扫描：只认 XML/XMLTV 类型，排除 epg.pw/stream/*.m3u8（那是频道直播流，不是EPG）
    body_epg = []
    for line in lines:
        u = line.strip()
        if not u or u.startswith('#'):
            continue
        low = u.lower()
        host = urlparse(u).netloc.lower()
        is_xml = bool(re.search(r'\.xml(\.gz|\.zip)?($|[?#])', low))
        is_stream = ('/stream/' in low or low.endswith('.m3u8') or low.endswith('.m3u'))
        if is_xml and not is_stream:
            body_epg.append(u)
        elif any(d in host for d in ('x-tvg-url', 'epg.xml', 'xmltv')) and not is_stream:
            body_epg.append(u)

    epg_sources = []
    seen = set()
    for u in header_epg + body_epg:
        if u not in seen:
            seen.add(u)
            epg_sources.append({'url': u, 'from': 'header' if u in header_epg else 'body-scan'})

    # 3. 台标候选（仅当用户要求）
    logo_candidates = []
    if args.enable_logo:
        for line in lines:
            if line.startswith('#EXTINF'):
                m = re.search(r'tvg-logo="([^"]+)"', line)
                if m:
                    name = line.split(',', 1)[-1]
                    logo_candidates.append({'channel': name, 'logo': m.group(1), 'source': 'subscription'})

    result = {
        'generated': datetime.now().isoformat(timespec='seconds'),
        'input': os.path.basename(args.input),
        'epg_sources': epg_sources,
        'epg_count': len(epg_sources),
        'logo_candidates': logo_candidates,
        'logo_enabled': args.enable_logo,
        'note': 'EPG源候选供人工确认并入配置；台标默认不写入（历史铁律：取消台标列表才整齐）',
    }
    json.dump(result, open(os.path.join(ROOT, 'reports', 'epg_candidates.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=2)

    lines_out = ['# EPG 自动提取 + 台标回退候选报告', '',
                 f'- 生成时间：{result["generated"]}',
                 f'- 输入：{os.path.basename(args.input)}',
                 f'- EPG 源候选：{len(epg_sources)} 个',
                 f'- 台标候选：{len(logo_candidates)} 个（{"已启用生成" if args.enable_logo else "默认关闭，遵守取消台标铁律"}）', '',
                 '## EPG 源候选', '']
    if epg_sources:
        lines_out += ['| 来源 | URL |', '|---|---|']
        lines_out += [f'| {e["from"]} | `{e["url"][:100]}` |' for e in epg_sources[:20]]
    else:
        lines_out += ['- 未在头部发现 x-tvg-url 声明；正文扫描结果见 JSON']
    lines_out += ['', '## 台标候选', '']
    if logo_candidates:
        lines_out += [f'- {c["channel"]}: `{c["logo"][:80]}`' for c in logo_candidates[:15]]
    else:
        lines_out += ['- 无（默认不启用 tvg-logo）']
    lines_out += ['', '> 本工具只产出候选，不改正式 m3u。EPG 并入需人工确认；台标开启需用户明确授权。']
    open(os.path.join(ROOT, 'reports', 'epg_enhance_report.md'), 'w', encoding='utf-8').write('\n'.join(lines_out) + '\n')

    print('\n'.join(lines_out[:9]))


if __name__ == '__main__':
    main()
