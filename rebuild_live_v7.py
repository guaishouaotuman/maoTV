# -*- coding: utf-8 -*-
"""
直播 v7 重构：影视综艺组彻底重建为精品轮播组
1. 影视综艺组全部推倒：清掉打不开的综艺新增/NewTV/军旅剧场/地方台综艺/旅游类/低质长尾
2. 用云端已验证 HTTP 200 的高质量轮播源重建（李子柒/郭德纲相声/音乐/电影解说/电影轮播）
3. 保留 v6 中 >=5 线路的真高清品牌大台作为电影板块骨架
4. 品类排序：作者生活→音乐→综艺相声小品→电影解说→电影轮播→高清大台
其他 8 组完全不动。
"""
import re, json, collections

SRC='/tmp/mt/iptv2_v6.m3u'
OUT='/tmp/mt/iptv2_v7.m3u'
G='影视综艺'

lines=open(SRC,encoding='utf-8').read().splitlines()
chans=[];cur=None
for ln in lines:
    if ln.startswith('#EXTINF'):
        m=re.search(r'group-title="([^"]*)"',ln); tid=re.search(r'tvg-id="([^"]*)"',ln)
        cur={'name':ln.rsplit(',',1)[-1].strip(),'group':m.group(1) if m else '',
             'tvgid':tid.group(1) if tid else '','urls':[],'raw':ln}
        chans.append(cur)
    elif ln.startswith('http') and cur:
        cur['urls'].append(ln.strip())

stats=collections.Counter()
before=len(chans)

# ---------- 1. 影视综艺组：全部移除 ----------
chans=[c for c in chans if c['group']!=G]
stats['film_all_removed']=148

# ---------- 2. 保留 v6 中 >=5 线路的高清品牌大台 ----------
film_old=json.load(open('/tmp/v6_film.json'))
KEEP_BRAND=['HBO','CHC','Cinemax','乐天电影台','经典电影频道','MyTime','东方影视',
            '美亚电影','靖天电影台','龙华电影','电影轮播','纬来电影台','1905电影网']
def mk(name,urls,group=G):
    raw='#EXTINF:-1 tvg-id="" group-title="%s",%s'%(group,name)
    return {'name':name,'group':group,'tvgid':'','urls':urls,'raw':raw}
brand_added=0
for c in film_old:
    if len(c['urls'])>=5 and any(k in c['name'] for k in KEEP_BRAND):
        chans.append(mk(c['name'],c['urls']))
        brand_added+=1
stats['brand_kept']=brand_added

# ---------- 3. 加入云端验证可达的高质量轮播源 ----------
ok=json.load(open('/tmp/mt/verified_cands.json'))
# 品类归类和显示名优化
CATS=[
 ('👒', '高质量作者·生活', ['李子柒','风味人间','荒野','德爷','原始美食','小吃货','荒岛']),
 ('🎵', '音乐', ['音乐','DJ','下饭']),
 ('😂', '综艺·相声小品', ['相声','郭德纲','老郭','赵本山','贾玲','宋小宝','小品','大碗','紫宸']),
 ('🎬', '电影解说', ['说电影','讲电影','电影最top','电影最TOP','电影迷','发条','止戈','亮哥','宇哥']),
 ('🎞️', '电影轮播', ['电影_','狄仁杰','星球大战','喜剧电影','粤语电影','香港喜剧','爆笑喜剧','搞笑一家人','国产大片','奇幻电影','玄幻电影','电影']),
]
# 用户点名的标杆频道置顶
PIN_TOP=['👒 李子柒']
def cat_of(name):
    for emoji,label,kws in CATS:
        if any(k in name for k in kws): return emoji,label
    return '🎞️','电影轮播'
added=set();new_added=0
EXCLUDE=['一诺台球解说']  # 非目标品类（体育解说）
for c in ok:
    if c['name'] in added or c['name'] in EXCLUDE: continue
    added.add(c['name'])
    emoji,label=cat_of(c['name'])
    disp='%s %s'%(emoji,c['name'])
    # 双线路：metshop 主 + yiandrive 备（同上游不同域名，互为备份）
    urls=[c['url']]
    if c.get('orig') and c['orig']!=c['url']: urls.append(c['orig'])
    chans.append(mk(disp,urls))
    new_added+=1
stats['new_added']=new_added

# ---------- 4. 影视综艺组内排序：按品类优先级 ----------
CAT_ORDER={'👒':0,'🎵':1,'😂':2,'🎬':3,'🎞️':4,'★':5}
def film_sortkey(c):
    n=c['name']
    if n in PIN_TOP: return (-1,0,n)  # 标杆频道置顶
    for i,(emoji,label,kws) in enumerate(CATS):
        if n.startswith(emoji): return (i,0,n)
    # 品牌大台（无emoji）沉底
    return (5, -len(c['urls']), n)

# ---------- 5. 全局组内排序（其他组保持 v6 逻辑）----------
def nat(s):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r'(\d+)',s)]
def sortkey(c):
    g=c['group'];n=c['name']
    if g==G: return film_sortkey(c)
    # 其他组沿用 v6：这里只做稳定保持，原顺序已在 chans 中
    return (99,nat(n))

ORDER=['央视','卫视','地方','港澳台','新闻','少儿','游戏',G,'国际']
groups=collections.defaultdict(list)
for c in chans: groups[c['group']].append(c)
out=[]
for g in ORDER:
    if g not in groups: continue
    if g==G: groups[g].sort(key=film_sortkey)
    # 其他组保持原顺序（不排序，避免改变已冻结的分组）
    out.extend(groups[g])
for g in groups:
    if g not in ORDER: out.extend(groups[g])

# ---------- 6. 写 m3u ----------
with open(OUT,'w',encoding='utf-8') as f:
    f.write('#EXTM3U\n')
    for c in out:
        raw=re.sub(r'group-title="[^"]*"','group-title="%s"'%c['group'],c['raw'])
        f.write(raw+'\n')
        for u in c['urls']: f.write(u+'\n')

print('处理前频道:',before,'→ 处理后:',len(out))
print('统计:',dict(stats))
print('分组分布:',dict(collections.Counter(c['group'] for c in out)))
print('影视综艺组内前20:')
for c in [x for x in out if x['group']==G][:20]:
    print('  %-2d线 %s'%(len(c['urls']),c['name']))
