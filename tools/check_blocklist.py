#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""合规拦截扫描（P0-3）：检查点播/直播配置里的源是否命中 config/blocklist.json。

私人家庭项目定位：防止成人/侵权/诈骗源误入，不做内容审查。
命中不自动删除（避免误杀），输出报告交人工确认；nsfw 命中在 --ci 下退出码 1。

用法：
  python tools/check_blocklist.py                       # 扫描 output/ 下全部配置
  python tools/check_blocklist.py <file.json>           # 指定配置
  python tools/check_blocklist.py --ci                  # CI 模式：nsfw 命中退出码 1
产物：
  reports/blocklist_hits.md
"""
import base64
import datetime
import fnmatch
import glob
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLOCKLIST = os.path.join(ROOT, 'config', 'blocklist.json')
REPORT = os.path.join(ROOT, 'reports', 'blocklist_hits.md')
FIELDS = ['name', 'key', 'api', 'ext', 'url', 'group']


def load_blocklist():
    d = json.load(open(BLOCKLIST, encoding='utf-8'))
    return d


def text_of(obj, fields):
    parts = []
    for f in fields:
        v = obj.get(f) if isinstance(obj, dict) else None
        if isinstance(v, str):
            parts.append(v)
        elif isinstance(v, dict):
            parts.extend(str(x) for x in v.values() if isinstance(x, str))
    return ' '.join(parts)


def iter_items(data):
    """产出配置里所有可扫描对象：sites / lives / 频道。"""
    if isinstance(data, dict):
        for key in ('sites', 'lives', 'sources'):
            for it in data.get(key, []) or []:
                yield key, it
    elif isinstance(data, list):
        for it in data:
            yield 'list', it


def decode_keywords(cfg):
    """解码 base64 中文关键词 + 保留英文词边界关键词。"""
    cn = []
    b64 = cfg.get('keywords_b64', '')
    if b64:
        try:
            cn = base64.b64decode(b64).decode('utf-8').split('|')
        except Exception:
            cn = []
    return cn, cfg.get('keywords_word_boundary', [])


def scan_file(path, bl):
    try:
        data = json.load(open(path, encoding='utf-8'))
    except Exception:
        return []
    hits = []
    fields = bl.get('scan_fields', FIELDS)
    for section, obj in iter_items(data):
        text = text_of(obj, fields).lower()
        for cat, cfg in bl.get('categories', {}).items():
            cn_kws, boundary_kws = decode_keywords(cfg)
            # 中文强特征词：子串匹配（名称字段足够特异）
            name_text = str(obj.get('name') or obj.get('key') or '').lower()
            for kw in cn_kws:
                if kw and kw.lower() in name_text:
                    hits.append({'file': os.path.relpath(path, ROOT), 'section': section,
                                 'name': obj.get('name') or obj.get('key') or '?',
                                 'category': cat, 'match': kw,
                                 'api': str(obj.get('api', ''))[:60]})
            # 英文短词：词边界匹配，避免 Xxxg / javscript 之类误伤
            for kw in boundary_kws:
                if re.search(r'\b' + re.escape(kw.lower()) + r'\b', text):
                    hits.append({'file': os.path.relpath(path, ROOT), 'section': section,
                                 'name': obj.get('name') or obj.get('key') or '?',
                                 'category': cat, 'match': 'word:' + kw,
                                 'api': str(obj.get('api', ''))[:60]})
            for dom in cfg.get('domains', []):
                if dom.lower() in text:
                    hits.append({'file': os.path.relpath(path, ROOT), 'section': section,
                                 'name': obj.get('name') or obj.get('key') or '?',
                                 'category': cat, 'match': 'domain:' + dom,
                                 'api': str(obj.get('api', ''))[:60]})
    return hits


def main():
    args = [a for a in sys.argv[1:]]
    ci = '--ci' in args
    args = [a for a in args if a != '--ci']
    bl = load_blocklist()

    if args:
        files = [os.path.abspath(a) if os.path.isabs(a) else os.path.join(ROOT, a) for a in args]
    else:
        files = sorted(glob.glob(os.path.join(ROOT, 'output', '*.json')))
    files = [f for f in files if os.path.isfile(f) and 'blocklist' not in f and 'quarantine' not in f]

    all_hits = []
    for f in files:
        all_hits += scan_file(f, bl)

    print(f'=== 合规拦截扫描 ===\n配置文件 {len(files)} 个，命中 {len(all_hits)} 条')
    for h in all_hits[:30]:
        print(f"  [{h['category']}] {h['name']} ← {h['match']} ({h['file']})")

    md = [f"# 合规拦截扫描报告（{datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}）", '',
          f"- 扫描配置：{len(files)} 个", f"- 命中：**{len(all_hits)}** 条", '',
          '> 命中不自动删除（避免误杀），请人工核实后决定是否从 sources 排除。', '',
          '| 类别 | 源名称 | 命中词 | 文件 |', '|---|---|---|---|']
    for h in all_hits:
        md.append(f"| {h['category']} | {h['name']} | `{h['match']}` | {h['file']} |")
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    io.open(REPORT, 'w', encoding='utf-8', newline='\n').write('\n'.join(md) + '\n')
    print(f'\n报告: {REPORT}')

    nsfw = [h for h in all_hits if h['category'] == 'nsfw']
    if ci and nsfw:
        print(f'\n[CI FAIL] 命中 {len(nsfw)} 条 NSFW，家庭环境零容忍', file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
