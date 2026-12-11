#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""push_release_v41.py — 推送 v41 发布包（点播 v41；直播沿用 v32 不变）

用法：echo <PAT> > .gh_token && python tools/push_release_v41.py && rm .gh_token
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gh_put import push, ROOT

MSG_VOD = 'release(vod): v41 双端产物（巨量改 type=3·修复缺依赖引擎·剔除实机不可用源）'

FILES = [
    ('output/vod_tvbox_v41.json', 'output/vod_tvbox_v41.json', MSG_VOD),
    ('output/vod_fongmi_v41.json', 'output/vod_fongmi_v41.json', None),
    ('docs/双端实机测试规范.md', 'docs/双端实机测试规范.md',
     'docs: 补首页/分类页模板判据与引擎依赖门禁'),
    ('docs/迭代升级要求.md', 'docs/迭代升级要求.md',
     'docs: 补 §7 双端实机验证三条铁律'),
    ('tools/build_v41_from_v40.py', 'tools/build_v41_from_v40.py',
     'tools: v41 装配脚本（巨量 type=3 + 引擎修复 + 剔除）'),
    ('tools/gh_put.py', 'tools/gh_put.py', None),
    ('tools/push_release_v41.py', 'tools/push_release_v41.py', None),
    ('reports/maoTV_v41源体检与保留结论_20261211.md',
     'reports/maoTV_v41源体检与保留结论_20261211.md', None),
    ('reports/maoTV_v41变更清单_20261211.md', 'reports/maoTV_v41变更清单_20261211.md', None),
    ('reports/maoTV_巨量改JS源_20261211.md', 'reports/maoTV_巨量改JS源_20261211.md',
     'reports: 巨量 type=3 接入说明（三项坑处置 + 五项实机证据）'),
    ('reports/v41_drop_list.json', 'reports/v41_drop_list.json',
     'reports: v41 逐源保留/删除清单（可复核）'),
    ('config/current.json', 'config/current.json', 'chore(config): current.json 指向 v41'),
]


def main():
    ok = fail = 0
    for local, repo_path, msg in FILES:
        p = os.path.join(ROOT, local)
        if not os.path.exists(p):
            print('SKIP 缺失 %s' % local)
            continue
        if push(p, repo_path, msg or ('release(v41): %s' % os.path.basename(repo_path))):
            ok += 1
        else:
            fail += 1
    print('推送完成 ok=%d fail=%d' % (ok, fail))
    return 0 if fail == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
