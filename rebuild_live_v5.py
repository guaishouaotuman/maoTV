# -*- coding: utf-8 -*-
"""maoTV 直播 v5 重组脚本（2026-11-30 云端实测后优化）
基于 v4 静态快照 iptv2_v4.m3u，落实用户 8 条要求：
1. 东森新闻实测为车载DJ舞曲/无信号 → 移除该频道
2. 港澳台组：凤凰系列提前到组首
3. 影视组：削减冷门国外台、去 _ 前缀、清理低质话术频道、增军事/歌舞综艺、组名改「影视综艺」
4. 少儿组：相似命名归并规范
5. 游戏组：增王者荣耀KPL（云端实测可播源）并提前
6. 各组内按频道热度排序；地方组十堰/湖北优先保持
"""
import re, json, collections

SRC='/tmp/mt/iptv2_v4.m3u'
OUT='/tmp/mt/iptv2_v5.m3u'

# ---------- 解析 ----------
chans=[]; cur=None
for ln in open(SRC,encoding='utf-8'):
    ln=ln.rstrip('\n')
    if ln.startswith('#EXTINF'):
        g=re.search(r'group-title="([^"]*)"',ln)
        tid=re.search(r'tvg-id="([^"]*)"',ln)
        cur={'name':ln.rsplit(',',1)[-1].strip(),'group':g.group(1) if g else '',
             'tvgid':tid.group(1) if tid else '','urls':[],'raw':ln}
        chans.append(cur)
    elif ln.startswith('http') and cur is not None:
        cur['urls'].append(ln.strip())

stats=collections.Counter()
orig_n=len(chans); orig_urls=sum(len(c['urls']) for c in chans)

# ---------- 1. 移除东森新闻（实测为假源）----------
before=len(chans)
chans=[c for c in chans if c['name']!='东森新闻']
stats['removed_dongsen']=before-len(chans)

# ---------- 影视组国外台削减 ----------
# 保留：HBO/Cinemax/华语电影台/经典电影频道；删除：印度/孟加拉/Pluto冷门/MBC/Zee/小语种长尾
FOREIGN_DROP=[
 'Anmol','B4U','BET','Cinemaraton','Claro','EBS','ETV','FMH','Grand','Gravitas',
 'Hallmark','HTVC','KIX','Magnificent','Maha','Mango','MH One','Movies Now','MWD',
 'ON ','Public','Rai','Shubh','Soneri','TVCARiB','TVS ','Viafree','Wayanad','Whiplash',
 'ZB ','Zee','Pluto TV','印度','孟加拉','泰米尔','旁遮普','波斯','宝莱坞','博杰普尔',
 '韩国电影','泡菜','日本动画电影','MBC','CC Pluto','Star Maa','Star ','Shemaroo',
 'Star Vijay','NewTV 海外','海外剧场','NewTV 家庭','CND 中学生','CND 电影探索',
]
def is_foreign_drop(name):
    return any(k.lower() in name.lower() for k in FOREIGN_DROP)

# ---------- 影视组低质话术频道清理 ----------
# 线路数=1 且为"讲电影/说电影/侃电影/评电影/看电影/话题式长标题"的搬运号 → 清理
LOWQUAL_KW=['讲电影','说电影','侃电影','评电影','聊电影','看电影','撩电影','看这个电影',
            '这电影','电影解说','电影里','感受极致','绝了','累了','神探大战','坚如磐石',
            '以牙还牙','天雷滚滚','不敢看','爱不够','先别急']
def is_lowqual(c):
    n=c['name']
    if len(c['urls'])>=2: return False  # 多线路说明有一定质量，保留
    return any(k in n for k in LOWQUAL_KW)

# ---------- 影视组 _ 前缀去除 + 名称对齐 ----------
def clean_film_name(n):
    x=n
    if x.startswith('_'): x=x[1:].strip()
    x=re.sub(r'\s+',' ',x)
    return x

# ---------- 少儿组相似命名归并 ----------
# 同一台的多种写法统一显示名
KIDS_ALIAS={
 '中国教育台-1':'CETV-1 综合教育','中国教育电视台一频道':'CETV-1 综合教育',
 '中国教育台-2':'CETV-2 空中课堂','中国教育电视台三频道':'CETV-3 教育服务',
 'CETV-4 职业教育':'CETV-4 职业教育',
 '卡通卡通':'卡通频道','卡通小子频道':'卡通频道','卡通经典':'卡通频道',
 '七龙珠改-超级赛亚人孙悟空':'七龙珠改',
 '北京纪实科教':'北京科教','河北少儿科教':'河北少儿',
 '山西经济与科教':'山西科教','广东经济科教':'广东科教',
 '邯郸科技教育':'邯郸科教','运城科技教育':'运城科教',
 '京东商城':None,  # 占位，不当频道
}
def merge_kids(chans):
    """归并同名/别名少儿频道，合并线路，保留一个规范显示名。"""
    out=[]; idx={}
    for c in chans:
        if c['group']!='少儿': out.append(c); continue
        nm=c['name']
        canon=KIDS_ALIAS.get(nm,nm)
        if canon is None: stats['kids_dropped']+=1; continue
        key=re.sub(r'[\s_\-—–·]+','',canon)
        if key in idx:
            b=idx[key]
            for u in c['urls']:
                if u not in b['urls']: b['urls'].append(u)
            stats['kids_merged']+=1
        else:
            c2=dict(c); c2['name']=canon
            c2['raw']=re.sub(r'(?<=,)[^,]*$',canon,c['raw'])  # 更新EXTINF显示名
            idx[key]=c2; out.append(c2)
    return out

chans=merge_kids(chans)

# ---------- 全局"同组近似显示名"再归并一次（影视/少儿/游戏）----------
def merge_same_group(chans):
    out=[]; seen={}
    for c in chans:
        key=(c['group'], re.sub(r'[\s_\-—–·]+','',c['name']))
        if key in seen:
            b=seen[key]
            for u in c['urls']:
                if u not in b['urls']: b['urls'].append(u)
            stats['dup_merged']+=1
        else:
            seen[key]=c; out.append(c)
    return out
chans=merge_same_group(chans)

# ---------- 影视组重构：削减/去前缀/清理低质/改名 ----------
newchans=[]
for c in chans:
    if c['group']=='影视':
        n=c['name']
        if is_foreign_drop(n): stats['film_foreign_drop']+=1; continue
        if is_lowqual(c): stats['film_lowqual_drop']+=1; continue
        c=dict(c)
        c['name']=clean_film_name(n)
        c['raw']=re.sub(r'(?<=,)[^,]*$',c['name'],c['raw'])
        c['group']='影视综艺'  # 根据实际频道调整组名
    newchans.append(c)
chans=newchans

# ---------- 增补军事/歌舞综艺（影视综艺组）----------
def mk(name, urls, group='影视综艺'):
    raw='#EXTINF:-1 tvg-id="" group-title="%s",%s' % (group,name)
    return {'name':name,'group':group,'tvgid':'','urls':urls,'raw':raw}

ADD_FILM=[
 mk('NewTV 军事评论',['http://ottrrs.hl.chinamobile.com/PLTV/88888888/224/3221225668/index.m3u8']),
 mk('NewTV 军旅剧场',['http://ottrrs.hl.chinamobile.com/PLTV/88888888/224/3221225676/index.m3u8']),
 mk('睛彩广场舞',['http://ottrrs.hl.chinamobile.com/PLTV/88888888/224/3221225719/index.m3u8']),
 mk('NewTV 金牌综艺',['http://ottrrs.hl.chinamobile.com/PLTV/88888888/224/3221225666/index.m3u8']),
]
for x in ADD_FILM:
    key=(x['group'],re.sub(r'\s+','',x['name']))
    if not any((c['group'],re.sub(r'\s+','',c['name']))==key for c in chans):
        chans.append(x); stats['film_added']+=1

# ---------- 增补王者荣耀 KPL（游戏组，云端实测可播）----------
KPL=mk('王者荣耀KPL',['https://live.metshop.top/huya/660002',
                      'https://live.metshop.top/douyu/1863767'],group='游戏')
if not any(c['name']=='王者荣耀KPL' for c in chans):
    chans.append(KPL); stats['kpl_added']+=1

# ---------- 组内排序 ----------
# 热度关键词优先级（各组通用）
HOT=['新闻','综合','体育','电影','电视剧','综艺','财经','KPL','王者荣耀']

def nat(s):
    return tuple(int(t) if t.isdigit() else t.lower() for t in re.split(r'(\d+)',s or ''))

WEISHI=['湖南卫视','浙江卫视','江苏卫视','山东卫视','广东卫视','东方卫视','北京卫视',
        '安徽卫视','湖北卫视','河南卫视','四川卫视','辽宁卫视','天津卫视','重庆卫视',
        '江西卫视','河北卫视','陕西卫视','云南卫视','贵州卫视','广西卫视','福建卫视',
        '东南卫视','深圳卫视','黑龙江卫视','吉林卫视','内蒙古卫视','新疆卫视']
HUBEI=['武汉','襄阳','宜昌','荆州','黄冈','孝感','荆门','黄石','咸宁','随州','恩施','鄂州']
LOCAL_HOT=['北京','上海','广州','深圳','杭州','南京','成都','重庆','苏州','天津','西安','长沙','郑州']

def sortkey(c):
    g=c['group']; n=c['name']
    if g=='央视':
        m=re.search(r'CCTV\s*[-—]?\s*(\d+)',n,re.I)
        if m: return (0,int(m.group(1)),nat(n))
        return (1,0,nat(n))
    if g=='卫视':
        for i,w in enumerate(WEISHI):
            if w in n: return (0,i,nat(n))
        return (1,999,nat(n))
    if g=='地方':
        base=n
        if any(k in base for k in ['十堰','茅箭','张湾','郧','丹江口']): return (0,0,nat(base))
        for i,k in enumerate(HUBEI):
            if k in base: return (1,i,nat(base))
        for i,k in enumerate(LOCAL_HOT):
            if k in base: return (2,i,nat(base))
        return (3,999,nat(base))
    if g=='港澳台':
        # 凤凰系列提前
        if '凤凰' in n: return (0,0,nat(n))
        if any(k in n for k in ['TVB','翡翠','明珠','华视','台视','中视','民视','公视']): return (1,0,nat(n))
        # 国外台沉底
        if re.search(r'[A-Za-z]',n) and not re.search(r'[\u4e00-\u9fff]',n): return (3,0,nat(n))
        if any(k in n for k in ['Colors','MBC','Zee','阿里郎','印度','孟加拉']): return (3,0,nat(n))
        return (2,0,nat(n))
    if g=='游戏':
        if 'KPL' in n or '王者荣耀' in n: return (0,0,nat(n))
        return (1,0,nat(n))
    if g=='影视综艺':
        # 军事/歌舞综艺提前，再热门，再电影
        if any(k in n for k in ['军事','军旅','战争','广场舞','综艺']): return (0,0,nat(n))
        return (1,0,nat(n))
    # 少儿/新闻/国际
    for i,k in enumerate(HOT):
        if k in n: return (0,i,nat(n))
    return (1,999,nat(n))

# 按组分排序
ORDER=['央视','卫视','地方','港澳台','新闻','少儿','游戏','影视综艺','国际']
groups=collections.defaultdict(list)
for c in chans: groups[c['group']].append(c)
chans=[]
for g in ORDER:
    if g not in groups: continue
    groups[g].sort(key=sortkey)
    chans.extend(groups[g])
# 兜底未知分组
for g in groups:
    if g not in ORDER: chans.extend(groups[g])

# ---------- 写 m3u ----------
with open(OUT,'w',encoding='utf-8') as f:
    f.write('#EXTM3U\n')
    for c in chans:
        raw=c['raw']
        g=c['group']
        raw=re.sub(r'group-title="[^"]*"','group-title="%s"'%g,raw)
        f.write(raw+'\n')
        for u in c['urls']: f.write(u+'\n')

print('=== 重组统计 ===')
print('原始频道:',orig_n,'原始线路:',orig_urls)
for k,v in stats.items(): print('  %-20s %d' % (k,v))
print('新频道数:',len(chans),'新线路数:',sum(len(c['urls']) for c in chans))
print('分组分布:',dict(collections.Counter(c['group'] for c in chans)))
print('输出:',OUT)
