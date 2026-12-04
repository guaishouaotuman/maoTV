#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""点播链路 HTTP 级验收 + 赌博/引流域名检测。

背景（2026-12-04 真机实测）：
  真机走「搜索→详情→播放」时发现两类严重问题，且都**不在配置文件里**（源站运行时返回）：
    A. 播放地址被换成赌博引流页（实测 360资源 返回 hssl.104158.xyz 整页）
    B. 正常剧集底部叠加赌博字幕水印（实测 爱奇艺资源站 play.ly166.com 叠 104157.com 字幕）
  配置层无法拦截，只能靠「事前体检 + 剔除/降权源」。

本工具对 type=1（CMS JSON 接口）的源做全链路体检：
  1. 搜索关键词 → 取第一条结果（证明搜索可用）
  2. 按 id 取详情 → 解析 vod_play_url（证明详情可用）
  3. 取第一条播放地址，判断：
     - 域名是否命中赌博/引流黑名单 → **BAN**
     - 能否取到字节（HTTP 200 + 有 body）→ 可播性下限
  4. 汇总每个源的「链路完整率」，供剔除/降权决策

用法：
  python tools/check_vod_chain.py                       # 全部 type=1 源，关键词 庆余年
  python tools/check_vod_chain.py --word 狂飙 --limit 0
  python tools/check_vod_chain.py --ci                  # 有赌博域名命中则 exit 1
产物：
  reports/vod_chain_YYYYMMDD.csv / .md
"""
import argparse
import concurrent.futures as cf
import csv
import datetime
import io
import json
import os
import re
import subprocess
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = 'Mozilla/5.0 (Linux; Android 9) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36'

# 赌博/引流域名特征（实机复现过 104157.com 字幕水印、104158.xyz 整页跳转）
GAMBLING_PATTERNS = [
    r'1041\d{2}\.(com|xyz|net|cc|top)',      # 104157.com / 104158.xyz
    r'(^|\.)ly\d{3}\.(com|top|xyz|cc)([:/]|$)',  # play.ly166.com 一类（带端口/路径）
    r'(^|\.)(bet|casino|slot|poker)\d*\.',
    r'(^|\.)\d{3,}\.xyz([:/]|$)',
]
GAMBLING_KW = ['注册即送', '棋牌', '捕鱼', '电子游艺', '真人荷官', '首存', '送彩金', '赞助播出']


def is_gambling(text):
    t = (text or '').lower()
    # 去掉端口，否则 play.ly166.com:65 这类匹配不到
    t_noport = re.sub(r'(https?://[^/:]+):\d+', r'\1', t)
    for p in GAMBLING_PATTERNS:
        if re.search(p, t) or re.search(p, t_noport):
            return True
    return any(k in (text or '') for k in GAMBLING_KW)


def curl(url, timeout=10, rng=None):
    args = ['curl', '-sSL', '-A', UA, '-m', str(timeout), '--connect-timeout', '6',
            '-w', '\n__C__%{http_code}|%{size_download}']
    if rng:
        args += ['-r', rng]
    args.append(url)
    try:
        p = subprocess.run(args, capture_output=True, timeout=timeout + 5)
    except subprocess.TimeoutExpired:
        return 0, 0, b''
    out = p.stdout
    i = out.rfind(b'\n__C__')
    if i < 0:
        return 0, 0, b''
    meta = out[i + 6:].decode('utf-8', 'ignore').split('|')
    try:
        code = int(meta[0])
        size = int(meta[1])
    except Exception:
        code, size = 0, 0
    return code, size, out[:i]


def jget(url, timeout=12):
    code, size, body = curl(url, timeout)
    if code != 200 or not body:
        return None
    try:
        return json.loads(body.decode('utf-8', 'ignore'))
    except Exception:
        return None


def check_site(site, word):
    api = (site.get('api') or '').rstrip('/')
    r = {'name': site.get('name'), 'key': site.get('key'), 'search': 0, 'detail': 0,
         'play_url': '', 'play_domain': '', 'playable': '', 'gambling': '', 'note': ''}
    if not api.startswith('http'):
        r['note'] = 'api 非 http'
        return r
    base = api + ('&' if '?' in api else '?')
    # 1) 搜索
    lst = jget(f'{base}ac=videolist&wd={urllib.parse.quote(word)}&pg=1')
    if not lst or not lst.get('list'):
        r['note'] = '搜索无结果'
        return r
    r['search'] = 1
    vod = lst['list'][0]
    vid = vod.get('vod_id')
    # 2) 详情
    det = jget(f'{base}ac=detail&ids={vid}')
    if not det or not det.get('list'):
        det = jget(f'{base}ac=videolist&ids={vid}')
    if not det or not det.get('list'):
        r['note'] = '详情取不到'
        return r
    r['detail'] = 1
    d0 = det['list'][0]
    purl = d0.get('vod_play_url') or ''
    first = ''
    # vod_play_url 结构： 集名$地址#集名$地址  ；多线路用 $$$ 分隔
    for grp in purl.split('$$$'):
        for item in grp.split('#'):
            if '$' in item:
                cand = item.split('$', 1)[1].strip()
                if cand.startswith('http'):
                    first = cand
                    break
        if first:
            break
    r['play_url'] = first[:160]
    if first:
        m = re.match(r'https?://([^/]+)', first)
        r['play_domain'] = m.group(1) if m else ''
    # 3) 赌博判定 + 可播性
    if first and is_gambling(first):
        r['gambling'] = 'BAN-URL'
    else:
        code, size, body = curl(first, 10, rng='0-262143') if first else (0, 0, b'')
        r['playable'] = f'{code}/{size}B' if first else ''
        blob = (body or b'')[:4000].decode('utf-8', 'ignore')
        if first and (is_gambling(blob) or is_gambling(r['play_domain'])):
            r['gambling'] = 'BAN-CONTENT'
    # 剧名一致性
    if d0.get('vod_name') and word not in d0.get('vod_name', '') and d0.get('vod_name') not in word:
        r['note'] = f"片名:{d0.get('vod_name')}"
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--config', default=None)
    ap.add_argument('--word', default='庆余年')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--ci', action='store_true')
    args = ap.parse_args()

    cur = json.load(open(os.path.join(ROOT, 'config', 'current.json'), encoding='utf-8'))
    cfg = json.load(open(os.path.join(ROOT, cur['vod']['tvbox']), encoding='utf-8'))
    sites = [s for s in cfg['sites'] if s.get('type') == 1 and str(s.get('api', '')).startswith('http')]
    if args.limit:
        sites = sites[:args.limit]
    print(f'=== 点播链路体检 === 关键词「{args.word}」 源 {len(sites)} 个\n')

    rows = []
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        for r in ex.map(lambda s: check_site(s, args.word), sites):
            rows.append(r)
            flag = '⛔' if r['gambling'] else ('✅' if r['playable'] and r['playable'].startswith('200') else '⚠')
            print(f"{flag} {r['name'][:14]:16} 搜索{r['search']} 详情{r['detail']} "
                  f"{r['play_domain'][:26]:28} {r['playable']:12} {r['gambling']} {r['note']}", flush=True)

    stamp = datetime.date.today().strftime('%Y%m%d')
    p = os.path.join(ROOT, 'reports', f'vod_chain_{stamp}.csv')
    with io.open(p, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['源名', 'key', '搜索', '详情', '播放域名', '可播性', '赌博命中', '备注', '播放地址'])
        for r in rows:
            w.writerow([r['name'], r['key'], r['search'], r['detail'], r['play_domain'],
                        r['playable'], r['gambling'], r['note'], r['play_url']])

    ok = sum(1 for r in rows if r['detail'] and r['playable'].startswith('200'))
    ban = [r for r in rows if r['gambling']]
    std = [r for r in rows if r['detail'] and not r['playable']]
    md = [f'# 点播链路体检 {stamp}', '',
          f'- 关键词：`{args.word}`　源数：{len(rows)}',
          f'- 详情可取且首条播放地址 200：**{ok}**（{ok/max(len(rows),1):.0%}）',
          f'- **赌博/引流命中：{len(ban)}**', '',
          '| 源 | 搜索 | 详情 | 播放域名 | 可播性 | 赌博 | 备注 |', '|---|---|---|---|---|---|---|']
    for r in rows:
        md.append(f"| {r['name']} | {r['search']} | {r['detail']} | {r['play_domain'][:30]} | "
                  f"{r['playable']} | {r['gambling']} | {r['note']} |")
    md += ['', '> 赌博域名特征：1041xx.com/xyz（实机复现 104157 字幕水印、104158 整页跳转）、'
           'ly###.com、关键词「注册即送/棋牌/捕鱼/赞助播出」。这些域名由源站运行时返回，不在配置文件里。']
    mp = os.path.join(ROOT, 'reports', f'vod_chain_{stamp}.md')
    io.open(mp, 'w', encoding='utf-8', newline='\n').write('\n'.join(md) + '\n')
    print(f'\n详情+可播 {ok}/{len(rows)}，赌博命中 {len(ban)}')
    print(f'报告: {mp}\n      {p}')
    if args.ci and ban:
        sys.exit(1)


if __name__ == '__main__':
    main()
