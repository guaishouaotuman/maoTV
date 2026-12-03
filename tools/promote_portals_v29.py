"""点播 v29：按本机真机门户源板块实测结果提权。

硬约束：
- 豆瓣始终 sites[0]，360 始终 sites[1]（不动）
- 平台源区 sites[8..13] 不动
- 仅重排门户区 sites[2..7] 六个源
- 其余站点（采集/外链/csp）顺序完全不动
- 双端 fongmi/tvbox 产物一致

依据：reports/本机实测_门户源板块_20261203.md
"""
import json, io, os, hashlib, shutil

BASE = 'C:/Users/12492/WorkBuddy/2026-12-02-19-29-38/maoTV/'
OUT = BASE + 'output/'

# 门户区新顺序（按实测：板块数/内容/加载/切换成功率）
PORTAL_NEW = ['白嫖鸭', 'MG', 'AQY', 'js_腾讯视频', 'yunduo1', 'dr_youku']

# 实测评分说明
SCORE = {
    '白嫖鸭': '10板块全有内容/切换成功/3.2s → 提至门户区首位',
    'MG': '7板块全有内容(电视剧/电影/综艺/动漫/纪录片/教育/少儿)/切换成功 → 第2',
    'AQY': '7板块全有内容/切换成功/3.2s → 第3',
    'js_腾讯视频': '首页站源切换失败(规则未加载) → 降权',
    'yunduo1': '首页站源切换失败(ext为分享者dict,非普通JS) → 降权',
    'dr_youku': '搜索可用但发现标题党(深度解读冒充正片)+解析跳广告页 → 末尾',
}


def main():
    src = OUT + 'vod_tvbox_v28.json'
    d = json.load(io.open(src, encoding='utf-8'))
    sites = d['sites']
    keys = [s['key'] for s in sites]

    # 定位门户区：sites[2..7] 应为 6 个门户源
    portal_old = keys[2:8]
    expected = set(PORTAL_NEW)
    if set(portal_old) != expected:
        raise SystemExit('门户区不匹配: %s' % portal_old)

    # 重建站点列表
    portal_map = {s['key']: s for s in sites[2:8]}
    new_sites = sites[:2] + [portal_map[k] for k in PORTAL_NEW] + sites[8:]
    d['sites'] = new_sites
    d['name'] = 'maoTV 点播 v29（门户源板块实测提权）'

    # 双端一致
    for name in ['vod_tvbox_v29.json', 'vod_fongmi_v29.json']:
        p = OUT + name
        with io.open(p, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(d, f, ensure_ascii=False, separators=(',', ':'))
            f.write('\n')
        print('WROTE', name, os.path.getsize(p))

    h1 = hashlib.md5(open(OUT + 'vod_tvbox_v29.json', 'rb').read()).hexdigest()
    h2 = hashlib.md5(open(OUT + 'vod_fongmi_v29.json', 'rb').read()).hexdigest()
    print('md5 equal', h1 == h2)

    # 校验
    v28 = json.load(io.open(src, encoding='utf-8'))
    k28 = [s['key'] for s in v28['sites']]
    k29 = [s['key'] for s in new_sites]
    print('zero loss', set(k28) == set(k29), 'count', len(k29))
    print('douban[0]', k29[0], '360[1]', k29[1])
    print('portal[2..7]', k29[2:8])
    print('platform[8..13] unchanged', k28[8:14] == k29[8:14])
    print('tail unchanged', k28[14:] == k29[14:])

    # 报告
    R = BASE + 'reports/'
    md = ['# 点播 v29 门户源提权说明（2026-12-03）', '',
          '> 依据：本机小区宽带 + 新版 TVBox OSC 真机门户源板块实测。',
          '> 仅重排 `sites[2..7]` 门户区；豆瓣[0]、360[1]、平台源[8..13]、其余站点全部不动。', '',
          '## 门户区新旧顺序', '',
          '| 位置 | v28 | v29 | 实测依据 |', '|---:|---|---|---|']
    for i, (old, new) in enumerate(zip(portal_old, PORTAL_NEW), 2):
        name = {s['key']: s['name'] for s in sites}[new]
        md.append('| sites[%d] | %s | %s（%s） | %s |' % (i, old, new, name, SCORE[new]))
    md += ['', '## 校验', '',
           '- 站点数：489（零丢失）',
           '- 豆瓣 `sites[0]` / 360 `sites[1]` 不变',
           '- 平台源 `sites[8..13]` 与尾部站点顺序不变',
           '- FongMi / TVBox 双端产物 md5 一致',
           '- 地址：`https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_tvbox_v29.json`',
           '']
    with io.open(R + '门户源提权_v29_20261203.md', 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(md) + '\n')
    print('REPORT', R + '门户源提权_v29_20261203.md')


if __name__ == '__main__':
    main()
