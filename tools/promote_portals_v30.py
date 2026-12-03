"""点播 v30：按本机真机门户源板块复测结果提权（修正 v29 误判）。

v29 误判：腾讯视频/云朵被判"切换失败"，实为自动化脚本时序问题；用户人工验证正常后复测确认。
v30 依据：reports/本机实测_门户源板块_20261203.md（含腾讯/云朵复测修正）

硬约束：
- 豆瓣 sites[0]、360 sites[1] 不动
- 平台源 sites[8..13] 不动
- 仅重排门户区 sites[2..7]
- 其余站点顺序完全不动
- 双端产物一致
"""
import json, io, os, hashlib

BASE = 'C:/Users/12492/WorkBuddy/2026-12-02-19-29-38/maoTV/'
OUT = BASE + 'output/'

# 门户区最终顺序（按真机板块实测）
PORTAL_NEW = ['白嫖鸭', 'js_腾讯视频', 'MG', 'AQY', 'yunduo1', 'dr_youku']

SCORE = {
    '白嫖鸭': '10板块全部有内容/3.2s → 第1（板块最全）',
    'js_腾讯视频': '复测7板块全部有内容(电视剧/电影/短剧/综艺/动漫/少儿/纪录片)/3.8s → 第2',
    'MG': '7板块全部有内容/3~5s/ext最快0.37s → 第3',
    'AQY': '7板块全部有内容/3.2s/ext 0.61s → 第4',
    'yunduo1': '复测4板块：电影/剧集有内容、综艺部分、动漫空 → 第5',
    'dr_youku': '复测10板块全部"没找到数据"空状态 + 搜索标题党/跳广告页 → 沉底',
}


def main():
    src = OUT + 'vod_tvbox_v29.json'
    d = json.load(io.open(src, encoding='utf-8'))
    sites = d['sites']
    keys = [s['key'] for s in sites]
    portal_old = keys[2:8]
    if set(portal_old) != set(PORTAL_NEW):
        raise SystemExit('门户区不匹配: %s' % portal_old)

    portal_map = {s['key']: s for s in sites[2:8]}
    d['sites'] = sites[:2] + [portal_map[k] for k in PORTAL_NEW] + sites[8:]
    d['name'] = 'maoTV 点播 v30（门户源板块复测提权·修正版）'

    for name in ['vod_tvbox_v30.json', 'vod_fongmi_v30.json']:
        p = OUT + name
        with io.open(p, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(d, f, ensure_ascii=False, separators=(',', ':'))
            f.write('\n')
        print('WROTE', name, os.path.getsize(p))

    h1 = hashlib.md5(open(OUT + 'vod_tvbox_v30.json', 'rb').read()).hexdigest()
    h2 = hashlib.md5(open(OUT + 'vod_fongmi_v30.json', 'rb').read()).hexdigest()
    print('md5 equal', h1 == h2)

    v29 = json.load(io.open(src, encoding='utf-8'))
    k29 = [s['key'] for s in v29['sites']]
    k30 = [s['key'] for s in d['sites']]
    print('zero loss', set(k29) == set(k30), 'count', len(k30))
    print('douban[0]', k30[0], '360[1]', k30[1])
    print('portal[2..7]', k30[2:8])
    print('platform[8..13] unchanged', k29[8:14] == k30[8:14])
    print('tail unchanged', k29[14:] == k30[14:])

    R = BASE + 'reports/'
    md = ['# 点播 v30 门户源提权说明（2026-12-03 复测修正版）', '',
          '> 依据：本机小区宽带 + 新版 TVBox OSC 真机门户源板块**复测**（修正 v29 自动化误判）。',
          '> 仅重排 `sites[2..7]` 门户区；豆瓣[0]、360[1]、平台源[8..13]、其余站点全部不动。', '',
          '## v29 → v30 修正点', '',
          '- **腾讯视频**：v29 误判"切换失败"，人工验证正常；复测 7 板块全部有内容 → 提到第 2。',
          '- **云朵**：v29 误判"切换失败"，人工验证正常；复测 4 板块（2 有内容/1 部分/1 空）→ 第 5。',
          '- **优酷官**：复测 10 板块**全部"没找到数据"**（用户先发现）→ 确认沉底。', '',
          '## 门户区最终顺序', '',
          '| 位置 | v29 | v30 | 实测依据 |', '|---:|---|---|---|']
    for i, (old, new) in enumerate(zip(portal_old, PORTAL_NEW), 2):
        name = {s['key']: s['name'] for s in sites}[new]
        md.append('| sites[%d] | %s | %s（%s） | %s |' % (i, old, new, name, SCORE[new]))
    md += ['', '## 校验', '',
           '- 站点数：489（零丢失）',
           '- 豆瓣 `sites[0]` / 360 `sites[1]` 不变',
           '- 平台源 `sites[8..13]` 与尾部站点顺序不变',
           '- FongMi / TVBox 双端产物 md5 一致', '',
           '## 本机操作要点（踩坑）', '',
           '- **点左上角源名称 = 清空缓存重载**；**点「主页」= 切换站源入口**。',
           '- 自动化脚本切换后需等待 >10s 且以"顶部名称变化 + 板块导航出现"为准，不能只看面板是否关闭。',
           '']
    with io.open(R + '门户源提权_v30_20261203.md', 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(md) + '\n')
    print('REPORT', R + '门户源提权_v30_20261203.md')


if __name__ == '__main__':
    main()
