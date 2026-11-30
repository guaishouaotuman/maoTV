# -*- coding: utf-8 -*-
"""maoTV 直播频道规则库（自包含，供 merge_iptv.py 导入）。

三部分：
1. 台名归一化：英文/拼音 → 中文映射、画质后缀剥离、同台归并键、污染清洗
2. 分组归类：影视类归位、地方台/新闻组筛选
3. 规则常量：画质档位、分组顺序、新闻白名单

设计约束（2026-11-30 用户要求，全分组强制遵守）：
- 一个电视台只保留一条 #EXTINF，其下挂多条线路；
- 所有台名必须是汉字；
- 影视类不得混入地方/港澳台组；
- 地方台只留省内 + 热门地区 + 高热度；
- 新闻组只留热门且权威。
"""

import re
import sys

import re

# ═══════════════════════════════════════════════════════════════════
# 一、英文 / 拼音 → 中文 映射表
# ═══════════════════════════════════════════════════════════════════

# CCTV 系列英文名（央视组 35-43 与前面中文台重复，映射后自动归并）
CCTV_EN = {
    "CCTV-Culture of Quality": "CCTV 文化精品",
    "CCTV-Nostalgia Theater": "CCTV 怀旧剧场",
    "CCTV-Storm Football": "CCTV 风云足球",
    "CCTV-Storm Music": "CCTV 风云音乐",
    "CCTV-Storm Theater": "CCTV 风云剧场",
    "CCTV-The First Theater": "CCTV 第一剧场",
    "CCTV-Weapon & Technology": "CCTV 兵器科技",
    "CCTV-Women's Fashion": "CCTV 女性时尚",
    "CCTV-World Geography": "CCTV 世界地理",
    "CCTV 健康": "CCTV 健康",
    "CCTV 高尔夫·网球": "CCTV 高尔夫·网球",
}

# 国际 / 海外中文台
INTL_EN = {
    "ABN China": "亚洲一号卫视中文台",
    "CGTN": "CGTN 中国国际电视台",
    "CGTN Documentary": "CGTN 纪录",
    "CGTN Français": "CGTN 法语",
    "CGTN Global Biz": "CGTN 全球财经",
    "CGTN Global Business": "CGTN 全球财经",
    "Discovering China": "发现中国频道",
    "Love Nature": "自然之爱",
    "meWATCH LIVE 1": "meWATCH 直播一台",
    "VoA TV China": "美国之音中文台",
    "LLBN TV Chinese": "灵粮中文台",
    "NTD TV": "新唐人电视台",
    "NTD TV West": "新唐人美洲台",
    "Peace TV Chinese": "和平中文台",
    "TV BRICS Chinese": "金砖国家电视台中文台",
    "Taiwan Indigenous TV": "台湾原住民频道",
    "Xizang TV Tibetan": "西藏卫视藏语频道",
    "Arirang": "阿里郎电视台",
    "Arirang TV": "阿里郎电视台",
    "Asianet": "亚洲电视网",
    "Asianet Middle East": "亚洲电视网中东",
    "Asianet Movies": "亚洲电影频道",
    "CGNTV Chinese": " CGTN 中文",
    "Taiwan Plus TV": "台湾PLUS卫视",
    "ViuTV": "无线新闻台",
    "TVBS-Asia": "TVBS 亚洲台",
    "MBC 3 USA": " MBC 三台美国版",
    "MBC 4": "MBC 四台",
    "MBC America": "MBC 美国台",
    "MBC Drama (United Arab Emirates)": "MBC 迪拜剧场",
    "MBC Drama USA": "MBC 美国剧场",
    "MBC Masr Drama": "MBC 埃及剧场",
    "MBC Persia": "MBC 波斯湾",
    "MBC+ Drama": "MBC+ 剧场",
    "RTL9": "RTL 九台",
    "RTL Otthon": "RTL 德国台",
    "Tarang TV": "Tarang 印度频道",
    "Zee Action": "Zee Action 动作台",
    "Zee Bangla": "Zee Bangla 孟加拉台",
    "Zee Cinema APAC": "Zee Cinema 电影台",
    "Zee Kannada": "Zee Kannada 卡纳达台",
    "Zee Marathi": "Zee Marathi 马拉地台",
    "Zee Tamil": "Zee Tamil 泰米尔台",
    "Zee Telugu": "Zee Telugu 泰卢固台",
    "B4U Bhojpuri": "B4U 博杰普尔语台",
    "B4U Bhojpuri Plus": "B4U 博杰普尔语Plus",
    "B4U Kadak": "B4U Kadak 电影台",
    "B4U Movies": "B4U 电影台",
    "Colors": "Colors 色彩频道",
    "Colors Cineplex": "Colors 影城频道",
    "Colors Gujarati": "Colors 古吉拉特语台",
    "Colors Kannada": "Colors 卡纳达语台",
    "Colors Marathi": "Colors 马拉地语台",
    "Colors MENA": "Colors 中东北非台",
    "Colors Super": "Colors 超级频道",
    "Colors Tamil": "Colors 泰米尔语台",
    "Fox LiveNow": "福克斯直播频道",
    "NBC News Now": "NBC 新闻直播",
    "Pluto TV Trending Now": "Pluto TV 热门剧场",
    "Anmol Cinema": "Anmol 电影台",
    "Anmol Cinema 2": "Anmol 电影台二",
    "Film Now": "电影预告频道",
    "Movies Now": "Movies Now 电影台",
    "Vacation Channel": "旅行频道",
    "TVB Plus": "无线电视加映台",
    "TVBPearl": "无线电视明珠台",
    "TVE Star": "TVE 明星频道",
    "DAAI TV": "DAAI 电视",
}

# 国内地方台英文/拼音名
LOCAL_EN = {
    "Anhui TV": "安徽卫视",
    "Guangzhou TV": "广州综合频道",
    "Hebei TV": "河北卫视",
    "Hunan TV": "湖南卫视",
    "Nei Monggol TV": "内蒙古卫视",
    "Xinjiang TV 8": "新疆卫视八频道",
    "Dali TV": "大理电视台",
    "Siping TV": "四平电视台",
    "Kangba TV": "康巴卫视",
    "Ando TV": "安多卫视",
    "Taiwan Indigenous TV ": "台湾原住民频道",
    "TV2 (Malaysia)": "马来西亚二台",
    "QTV-2": "青岛二套",
    "QTV-5": "青岛五套",
    "Bread TV": "面包台",
    "Beautiful Life TV": "美丽生活台",
    "CreaTV Channel 15": "CreatTV 十五频道",
    "Lotus TV": "莲花卫视",
    "Pet Club TV": "宠物俱乐部频道",
    "CGNTV Chinese": "CGTN 中文",
}

# 少儿 / 动画英文台
KIDS_EN = {
    "BabyFirst": "宝宝第一台",
    "BabyFirst Spanish": "宝宝第一台西语",
    "Cartoon Cartoons": "卡通卡通",
    "Cartoon Classics": "卡通经典",
    "Cartoon Network": "卡通频道",
    "Cartoon Network (Japan)": "卡通频道日本版",
    "Cartoon Network Arabic": "卡通频道阿拉伯语",
    "Cartoon Network Asia": "卡通频道亚洲版",
    "Cartoon Network CEE Bulgary": "卡通频道保加利亚版",
    "Cartoon Network CEE Czech Republic": "卡通频道捷克版",
    "Cartoon Network CEE Poland": "卡通频道波兰版",
    "Cartoon Network CEE Romania": "卡通频道罗马尼亚版",
    "Cartoon Network CEE Russia": "卡通频道俄罗斯版",
    "Cartoon Network CEE Ukraine": "卡通频道乌克兰版",
    "Disney Channel": "迪士尼频道",
    "Disney Channel Asia": "迪士尼频道亚洲版",
    "Disney XD": "迪士尼 XD",
    "Disney Junior": "迪士尼少儿",
    "Nickelodeon": "尼克频道",
    "Nickelodeon Asia": "尼克频道亚洲版",
    "BabyTV": "宝宝台",
    "Animax Asia": "动漫频道亚洲版",
    "Toonami": "图纳米",
    "Kidoodle TV": "奇趣儿电视",
    "Tiny Pop": "小小波波",
    "POP TV": "POP 电视",
    "POP Kids": "POP 少儿",
    "Pogo": "皮果动画",
    "Qubo": "Qubo 儿童",
    "CBeebies": "BBC 儿童",
    "Disney Junior Latin America": "迪士尼少儿拉美版",
    "BabyFirst Southeast Asia": "宝宝第一台东南亚",
}

# 游戏 / 综艺英文台
GAME_EN = {
    "Estrella Games": "Estrella 游戏台",
    "Game Show Central": "游戏节目中心",
    "Pluto TV Game Shows": "Pluto TV 游戏秀",
    "The Celebrity Name Game Channel": "名人猜谜频道",
    "Xumo Free Game Show TV": "Xumo 免费游戏秀",
    "ESPNEWS": "ESPN 新闻台",
    "eSports Max TV": "电竞MAX频道",
    "Gametoon": "Gametoon 游戏动画台",
    "World of Freesports": "自由运动世界",
    "Esport3 Originals": "电竞3原创台",
    "Game Show Network": "游戏秀频道",
    "Game Show Central ": "游戏节目中心",
    "Alaska y Mario": "阿拉斯加与马里奥",
    "FIFA+": "FIFA+ 足球频道",
    "LOL Network": "英雄联盟频道",
    "Alaska & Mario": "阿拉斯加与马里奥",
    "Retake E-sport Live": "Retake 电竞直播",
    "Game+ ": "Game+ 游戏频道",
    "Games Shows": "游戏秀",
    "Game": "游戏频道",
    "Game Sports": "游戏体育",
}

# 影视 / 轮播英文台（归影视组，命名统一加"电影轮播"前缀便于识别）
MOVIE_EN = {
    "Anmol Cinema": "Anmol 电影轮播",
    "Anmol Cinema 2": "Anmol 电影轮播二",
    "Film Now": "电影预告轮播",
    "Movies Now": "Movies Now 电影轮播",
    "Asianet Movies": "亚洲电影轮播",
    "B4U Movies": "B4U 电影轮播",
    "B4U Kadak": "B4U Kadak 电影轮播",
    "Colors Cineplex": "Colors 影城轮播",
    "MBC Drama (United Arab Emirates)": "MBC 迪拜剧场",
    "MBC Drama USA": "MBC 美国剧场",
    "MBC Masr Drama": "MBC 埃及剧场",
    "MBC+ Drama": "MBC+ 剧场",
    "Zee Cinema APAC": "Zee Cinema 电影轮播",
    "TVBPearl": "无线明珠电影轮播",
    "Vacation Channel": "旅行风光轮播",
    "Fox LiveNow": "福克斯直播剧场",
    "Pluto TV Trending Now": "Pluto TV 热门轮播",
    "Film Now ": "电影预告轮播",
    "Cine 666 by Pluto TV": "Pluto TV 六六电影轮播",
    "24 Hour Free Movies": "24小时免费电影轮播",
    "30A TV Classic Movies": "30A 经典电影轮播",
    "70s Cinema": "70年代电影轮播",
    "All Time Movies": "全时段电影轮播",
    "AXN Movies": "AXN 电影轮播",
    "BET Cinema": "BET 电影轮播",
    "BET Classics Pluto TV": "BET 经典轮播",
    "BET Comedy Movies": "BET 喜剧电影轮播",
    "BET Pluto TV": "BET Pluto 轮播",
    "BET Pluto TV BR": "BET Pluto 巴西轮播",
    "Bhojpuri Cinema": "博杰普尔电影轮播",
    "bTV Cinema": "bTV 电影轮播",
    "CC Pluto TV": "CC Pluto 轮播",
    "Estrella Games": "Estrella 游戏台",
    "Starz TV": "Starz 电影台",
    "HBO": "HBO 电影台",
    "Cinemax": "Cinemax 电影台",
    "Syfy": "科幻电影台",
    "AMC": "AMC 电影台",
    "Sony Max": "Sony Max 电影台",
}

# 新闻英文台
NEWS_EN = {
    "ABC News Live": "ABC 新闻直播",
    "BBC News": "BBC 新闻",
    "CBC News": "CBC 新闻",
    "CBC News Network": "CBC 新闻网",
    "CBS News": "CBS 新闻",
    "CBS News 24/7": "CBS 新闻全天候",
    "CTi News": "华视新闻",
    "Euronews ES": "欧洲新闻台",
    "Arirang TV": "阿里郎电视台",
    "Taiwan Plus TV": "台湾PLUS卫视",
    "MBC 3 USA": " MBC 三台美国版",
    "meWATCH LIVE 1": "meWATCH 直播一台",
    "NTD TV": "新唐人电视台",
    "VoA TV China": "美国之音中文台",
    "DW English": "德国之声",
    "France 24": "法国24",
    "Al Jazeera English": "半岛电视台英文",
    "CNN International": "CNN 国际",
    "Sky News": "天空新闻",
    "CNA": "新加坡新闻台",
    "NHK World": "NHK 国际",
    "KBS World": "KBS 国际",
    "Arirang": "阿里郎电视台",
    "ABC News": "ABC 新闻",
}

# 少儿各地区版本统一并入的目标台
_KIDS_MERGE_TARGET = {
    "Cartoon Network (Japan)": "卡通频道",
    "Cartoon Network Arabic": "卡通频道",
    "Cartoon Network Asia": "卡通频道",
    "Cartoon Network CEE Bulgary": "卡通频道",
    "Cartoon Network CEE Czech Republic": "卡通频道",
    "Cartoon Network CEE Poland": "卡通频道",
    "Cartoon Network CEE Romania": "卡通频道",
    "Cartoon Network CEE Russia": "卡通频道",
    "Cartoon Network CEE Ukraine": "卡通频道",
    "Cartoon Network Latin America Brazil": "卡通频道",
    "Cartoon Network Latin America North Atlantic": "卡通频道",
    "Cartoon Network Latin America South Atlantic": "卡通频道",
    "Cartoon Network Latin America South Pacific": "卡通频道",
    "Cartoon Network Western Europe Portugal": "卡通频道",
    "Cartoon Cartoons": "卡通卡通",
    "Cartoon Classics": "卡通经典",
    "Disney Channel (Bulgary)": "迪士尼频道",
    "Disney Channel (Germany)": "迪士尼频道",
    "Disney Channel (Poland)": "迪士尼频道",
    "Disney Channel (Romania)": "迪士尼频道",
    "Disney Channel Latin America Center": "迪士尼频道",
    "Disney Channel Latin America Mexico": "迪士尼频道",
    "Disney Channel Latin America North": "迪士尼频道",
    "Disney Channel Latin America Panregional": "迪士尼频道",
    "Disney Jr. Latin America": "迪士尼少儿",
    "Disney Jr. Latin America North": "迪士尼少儿",
    "Disney Jr. Latin America South": "迪士尼少儿",
    "Disney Junior (Romania)": "迪士尼少儿",
    "Disney XD (Poland)": "迪士尼 XD",
    "Disney XD (United States)": "迪士尼 XD",
}

ALL_EN = {}
for _d in (CCTV_EN, INTL_EN, LOCAL_EN, KIDS_EN, GAME_EN, MOVIE_EN, NEWS_EN):
    ALL_EN.update({k.strip(): v.strip() for k, v in _d.items()})

# ═══════════════════════════════════════════════════════════════════
# 二、画质 / 状态后缀
# ═══════════════════════════════════════════════════════════════════

QUALITY_SUFFIX_RE = re.compile(
    r"\s*[\(\[（【]?\s*"
    r"(?:4K|8K|HD|FHD|UHD|SD|HDTV|FTA|FTA-4K|超高清|高清|标清|蓝光|超清|4K超高清"
    r"|\d{3,4}P|\d{3,4}p|\d{3,4}×\d{3,4}"
    r"|50FPS|50fps|60FPS|60fps|25FPS|25fps|HEVC|H\.?265|H\.?264|AV1"
    r"|\d{2,3}帧"
    r")\s*[\)\]）】]?\s*$"
)

# 独立尾标（无括号）
QUALITY_TAIL_RE = re.compile(
    r"\s+(?:4K|8K|HD|FHD|UHD|SD|HDTV|超高清|高清|标清|蓝光|超清"
    r"|\d{3,4}P|\d{3,4}p|50FPS|50fps|60FPS|60fps|25FPS|25fps|HEVC|H\.?265)\s*$"
)

# 频道名中的多余符号
_JUNK_RE = re.compile(r"[\s_\-—–·•|]+")


def strip_quality(name):
    """剥离画质后缀，返回 (清洗后名, 是否剥离成功)。"""
    if not name:
        return name, False
    s = name.strip()
    # 显式剥离 " 50 FPS" / " 60fps" / " 4K" 这类带空格或独立词的画质尾标
    s = re.sub(r"\s+(?:50|60|25|30)\s*[Ff][Pp][Ss]\s*$", "", s).strip()
    s = re.sub(r"\s+(?:HEVC|H\.?26[45]|AV1)\s*$", "", s).strip()
    # 保护 "CCTV-4K"/"CCTV-8K"：这里的 4K/8K 是台号的一部分，不是画质后缀
    m = re.match(r"^(CCTV)[- ]?(4K|8K)\b", s, re.I)
    protected = None
    if m:
        protected = m.group(1).upper() + "-" + m.group(2).upper()
        s = s[m.end():].strip()
    for _ in range(3):
        s2 = QUALITY_SUFFIX_RE.sub("", s).strip()
        s2 = QUALITY_TAIL_RE.sub("", s2).strip()
        if s2 == s or not s2:
            break
        s = s2
    changed = s != name.strip()
    if protected:
        s = protected + (" " + s if s else "")
        changed = True
    return s, changed


def translate_en(name):
    """英文/拼音台名 → 中文。返回 (中文名, 是否发生翻译)。"""
    if not name:
        return name, False
    key = name.strip()
    if key in ALL_EN:
        return ALL_EN[key], True
    # 大小写/多余空格容错
    norm = _JUNK_RE.sub(" ", key).strip().lower()
    for k, v in ALL_EN.items():
        if _JUNK_RE.sub(" ", k).strip().lower() == norm:
            return v, True
    # "CCTV-XXX" 形式
    m = re.match(r"^(CCTV)\s*[-–—]\s*(.+)$", key)
    if m:
        cand = "%s-%s" % (m.group(1), m.group(2))
        if cand in ALL_EN:
            return ALL_EN[cand], True
    # 正则兜底：ALL_EN 中以正则形式登记的规则
    for pat, cn in ALL_EN.items():
        if pat.startswith("^") and cn and has_cjk(cn):
            try:
                if re.match(pat, key, re.I):
                    return cn, True
            except re.error:
                continue
    return name, False


def has_cjk(s):
    return bool(re.search(r"[\u4e00-\u9fff]", s or ""))


def normalize_display(raw_name):
    """把上游台名归一化为最终展示名。

    返回 (显示名, 归并键)。归并键用于把同一个电视台的多条线路并到一起。
    """
    name = (raw_name or "").strip()
    if not name:
        return "", ""
    # 1) 英文 → 中文
    name, _ = translate_en(name)
    # 2) 剥离画质后缀（归并键与显示名都不带画质）
    name, _ = strip_quality(name)
    # 3) 归并键：去掉所有分隔符与空格，便于"CCTV-1"与"CCTV 1"合并
    key = _JUNK_RE.sub("", name).upper()
    # 4) 常见别名统一
    key = ALIAS_KEY_FIX.get(key, key)
    return name, key


# ═══════════════════════════════════════════════════════════════════
# 三、归并键别名修正（同台不同写法 → 同一键）
# ═══════════════════════════════════════════════════════════════════

ALIAS_KEY_FIX = {}

# 央视：同一频道的不同写法
for _a, _b in [
    ("CCTV1", "CCTV1综合"), ("CCTV1综合", "CCTV1综合"),
    ("CCTV2", "CCTV2财经"), ("CCTV3", "CCTV3综艺"),
    ("CCTV4", "CCTV4中文国际"), ("CCTV5", "CCTV5体育"),
    ("CCTV5+", "CCTV5+体育赛事"), ("CCTV6", "CCTV6电影"),
    ("CCTV7", "CCTV7国防军事"), ("CCTV8", "CCTV8电视剧"),
    ("CCTV9", "CCTV9纪录"), ("CCTV10", "CCTV10科教"),
    ("CCTV11", "CCTV11戏曲"), ("CCTV12", "CCTV12社会与法"),
    ("CCTV13", "CCTV13新闻"), ("CCTV13新闻综合", "CCTV13新闻"),
    ("CCTV14", "CCTV14少儿"), ("CCTV15", "CCTV15音乐"),
    ("CCTV16", "CCTV16奥林匹克"), ("CCTV17", "CCTV17农业农村"),
    ("CCTV5+体育赛事", "CCTV5+体育赛事"),
]:
    ALIAS_KEY_FIX[_a] = _b

# 湖北：同一台的不同写法（省级）
for _a, _b in [
    ("湖北卫视高清", "湖北卫视"),
    ("湖北卫视HD", "湖北卫视"),
    ("湖北卫视4K", "湖北卫视"),
    ("湖北经视高清", "湖北经视"),
    ("湖北综合频道", "湖北综合"),
    ("湖北公共新闻频道", "湖北公共新闻"),
    ("湖北公共频道", "湖北公共"),
    ("湖北垄上频道", "湖北垄上"),
    ("湖北教育电视台", "湖北教育"),
    ("湖北影视频道", "湖北影视"),
    ("湖北生活频道", "湖北生活"),
    ("湖北经济频道", "湖北经济"),
    ("武汉新闻综合频道", "武汉新闻综合"),
    ("武汉一台新闻综合", "武汉新闻综合"),
    ("武汉教育电视台", "武汉教育"),
    ("宜昌三峡综合频道", "宜昌三峡综合"),
    ("宜昌三峡旅游生活频道", "宜昌三峡旅游生活"),
    ("荆门新闻综合频道", "荆门新闻综合"),
    ("荆门综合新闻频道", "荆门新闻综合"),
    ("荆门教育旅游频道", "荆门教育旅游"),
    ("荆门公共农谷频道", "荆门公共农谷"),
    ("十堰新闻频道", "十堰新闻"),
    ("十堰经济频道", "十堰经济"),
    ("江夏新闻综合", "江夏新闻综合"),
]:
    ALIAS_KEY_FIX[_a] = _b

# 卫视：去掉重复的"高清/HD"造成的键差异已由画质剥离解决；
# 常见别名
for _a, _b in [
    ("湖南卫视", "湖南卫视"),
    ("浙江卫视", "浙江卫视"),
    ("江苏卫视", "江苏卫视"),
    ("东方卫视", "东方卫视"),
    ("北京卫视", "北京卫视"),
    ("广东卫视", "广东卫视"),
    ("深圳卫视", "深圳卫视"),
    ("山东卫视", "山东卫视"),
    ("安徽卫视", "安徽卫视"),
    ("河南卫视", "河南卫视"),
    ("湖北卫视", "湖北卫视"),
    ("辽宁卫视", "辽宁卫视"),
    ("江西卫视", "江西卫视"),
    ("重庆卫视", "重庆卫视"),
    ("贵州卫视", "贵州卫视"),
    ("四川卫视", "四川卫视"),
    ("黑龙江卫视", "黑龙江卫视"),
    ("天津卫视", "天津卫视"),
    ("宁夏卫视", "宁夏卫视"),
    ("广西卫视", "广西卫视"),
    ("云南卫视", "云南卫视"),
    ("西藏卫视", "西藏卫视"),
    ("青海卫视", "青海卫视"),
    ("内蒙古卫视", "内蒙古卫视"),
    ("山西卫视", "山西卫视"),
    ("吉林卫视", "吉林卫视"),
    ("陕西卫视", "陕西卫视"),
    ("新疆卫视", "新疆卫视"),
    ("甘肃卫视", "甘肃卫视"),
]:
    ALIAS_KEY_FIX[_a] = _b

# ═══════════════════════════════════════════════════════════════════
# 四、补充映射：地区/语言细分版本 → 主台（合并同台，去冗余）
# ═══════════════════════════════════════════════════════════════════

# 少儿：卡通频道 / 迪士尼 / Cartoonito 的各地区版本统一并入主台
for _r in [
    "Cartoon Network (Japan)", "Cartoon Network Arabic", "Cartoon Network Asia",
    "Cartoon Network CEE Bulgary", "Cartoon Network CEE Czech Republic",
    "Cartoon Network CEE Poland", "Cartoon Network CEE Romania",
    "Cartoon Network CEE Russia", "Cartoon Network CEE Ukraine",
    "Cartoon Network Latin America Brazil", "Cartoon Network Latin America North Atlantic",
    "Cartoon Network Latin America South Atlantic", "Cartoon Network Latin America South Pacific",
    "Cartoon Network Western Europe Portugal",
    "Cartoon Cartoons", "Cartoon Classics",
    "Cartoonito", "Cartoonito Asia", "Cartoonito CEE Bulgary", "Cartoonito CEE Czechia",
    "Cartoonito CEE Poland", "Cartoonito CEE Romania", "Cartoonito Latin America",
    "Disney Channel (Bulgaria)", "Disney Channel (Germany)", "Disney Channel (Poland)",
    "Disney Channel (Romania)", "Disney Channel Latin America Center",
    "Disney Channel Latin America Mexico", "Disney Channel Latin America North",
    "Disney Channel Latin America Panregional",
    "Disney Jr. Latin America", "Disney Jr. Latin America North",
    "Disney Jr. Latin America South", "Disney Junior (Romania)",
    "Disney XD (Poland)", "Disney XD (United States)",
]:
    ALL_EN[_r] = _KIDS_MERGE_TARGET.get(_r, "卡通频道")

# 单独的少儿补充
_KIDS_EXTRA = {
    "Cartoon Network": "卡通频道",
    "Cartoonito": "卡通小子频道",
    "Disney Channel": "迪士尼频道",
    "Disney Junior": "迪士尼少儿",
    "Disney XD": "迪士尼 XD",
    "BabyFirst Spanish": "宝宝第一台西语",
    "CETV-1": "中国教育电视台一频道",
    "CETV-3": "中国教育电视台三频道",
    "Nickelodeon Asia": "尼克频道亚洲版",
    "Nickelodeon": "尼克频道",
    "Popeye and Friends": "大力水手与朋友",
    "Toonami": "图纳米动画",
    "Tiny Pop": "小小波波",
    "POP TV": "POP 电视",
    "POP Kids": "POP 少儿",
    "Kidoodle TV": "奇趣儿电视",
    "Qubo": "Qubo 儿童",
    "CBeebies": "BBC 儿童频道",
    "BabyTV": "宝宝台",
    "Animax Asia": "动漫频道亚洲版",
    "Pogo": "皮果动画",
    "Disney Junior Latin America": "迪士尼少儿拉美版",
    "BabyFirst Southeast Asia": "宝宝第一台东南亚",
    "Nick Jr": "尼克少儿",
    "Disney Channel Middle East": "迪士尼频道中东版",
    "BabyFirst Middle East": "宝宝第一台中东版",
}
ALL_EN.update({k.strip(): v.strip() for k, v in _KIDS_EXTRA.items()})

# 新闻补充
_NEWS_EXTRA = {
    "ABC News Live": "ABC 新闻直播",
    "BBC News": "BBC 新闻",
    "CBC News": "CBC 新闻",
    "CBC News Network": "CBC 新闻网",
    "CBS News": "CBS 新闻",
    "CBS News 24/7": "CBS 新闻全天候",
    "CTi News": "华视新闻",
    "Euronews ES": "欧洲新闻台",
    "Extra ProNews": "新闻频道",
    "Global News": "全球新闻",
    "Newsmax": "Newsmax 新闻",
    "Newsmax2": "Newsmax 新闻二台",
    "Newsmax TV": "Newsmax 新闻台",
    "NewsNation": "国家新闻台",
    "NTD News": "新唐人新闻",
    "Rai News 24": "Rai 新闻24",
    "Sky News": "天空新闻",
    "Spectrum News+": "Spectrum 新闻",
    "TTV News": "TTV 新闻",
    "WionNews": "维ion 新闻",
    "ZillarBarta News": "地方新闻",
    "Drisya News Pala": "地方新闻频道",
    "Media Today News": "今日媒体新闻",
    # 国内地市新闻（英文名 → 中文）
    "Anshun Comprehensive News Channel": "安顺新闻综合",
    "Chifeng Comprehensive News Chanel": "赤峰新闻综合",
    "Chuxiong News Channel": "楚雄新闻频道",
    "Dongguan Comprehensive News Channel": "东莞新闻综合",
    "Harbin Comprehensive News Channel": "哈尔滨新闻综合",
    "Jingmen Comprehensive News Channel": "荆门新闻综合",
    "Lanzhou Comprehensive News Channel": "兰州新闻综合",
}
ALL_EN.update({k.strip(): v.strip() for k, v in _NEWS_EXTRA.items()})

# 港澳台补充
_HK_EXTRA = {
    "Anmol Cinema": "Anmol 电影台",
    "Anmol Cinema 2": "Anmol 电影台",
    "Arirang": "阿里郎电视台",
    "Arirang TV": "阿里郎电视台",
    "Asianet": "亚洲电视网",
    "Asianet Middle East": "亚洲电视网中东",
    "Asianet Movies": "亚洲电影台",
    "B4U Bhojpuri": "B4U 博杰普尔语台",
    "B4U Bhojpuri Plus": "B4U 博杰普尔语台",
    "B4U Kadak": "B4U 电影台",
    "B4U Movies": "B4U 电影台",
    "CGNTV Chinese": "CGTN 中文",
    "Colors": "Colors 色彩频道",
    "Colors Cineplex": "Colors 影城频道",
    "Colors Gujarati": "Colors 色彩频道",
    "Colors Kannada": "Colors 色彩频道",
    "Colors Marathi": "Colors 色彩频道",
    "Colors MENA": "Colors 中东北非台",
    "Colors Super": "Colors 超级频道",
    "Colors Tamil": "Colors 色彩频道",
    "Film Now": "电影预告台",
    "Fox LiveNow": "福克斯直播剧场",
    "MBC 3 USA  [Geo-blocked]": "MBC 三台美国版",
    "MBC 4": "MBC 四台",
    "MBC America": "MBC 美国台",
    "MBC Bollywood  [Geo-blocked]": "MBC 宝莱坞台",
    "MBC Drama (United Arab Emirates)": "MBC 迪拜剧场",
    "MBC Drama USA": "MBC 美国剧场",
    "MBC Masr Drama": "MBC 埃及剧场",
    "MBC Persia": "MBC 波斯湾台",
    "MBC+ Drama": "MBC+ 剧场",
    "Movies Now": "Movies Now 电影台",
    "NBC News Now": "NBC 新闻直播",
    "Pluto TV Trending Now": "Pluto TV 热门剧场",
    "RTL9": "RTL 九台",
    "RTL Otthon": "RTL 德国台",
    "SBS6 Classics  [Geo-blocked]": "SBS 六台经典",
    "Taiwan Plus TV": "台湾PLUS卫视",
    "Tarang TV": "Tarang 印度频道",
    "TVB Plus": "无线电视加映台",
    "TVBPearl": "无线电视明珠台",
    "TVBS-Asia": "TVBS 亚洲台",
    "TVE Star": "TVE 明星频道",
    "Vacation Channel": "旅行风光台",
    "ViuTV": "无线新闻台",
    "Zee Action": "Zee 动作台",
    "Zee Bangla": "Zee 孟加拉台",
    "Zee Cinema APAC": "Zee 电影台",
    "Zee Kannada": "Zee 卡纳达台",
    "Zee Marathi": "Zee 马拉地台",
    "Zee Tamil": "Zee 泰米尔台",
    "Zee Telugu": "Zee 泰卢固台",
}
ALL_EN.update({k.strip(): v.strip() for k, v in _HK_EXTRA.items()})


# ═══════════════════════════════════════════════════════════════════
# 五、影视轮播品牌归并：地区/语言细分版本 → 品牌主台
#    规则：命中品牌关键词即映射到统一中文名；无品牌含义的国外轮播直接剔除
# ═══════════════════════════════════════════════════════════════════

MOVIE_BRAND = [
    # (正则, 中文名)
    (r"^Cine\s+Action\s+by\s+Pluto\s*TV$", "Pluto TV 动作电影"),
    (r"^Cine\s+Catastrophe\s+by\s+Pluto\s*TV$", "Pluto TV 灾难电影"),
    (r"^Cine\s+d['']Asie\s+by\s+Pluto\s*TV$", "Pluto TV 亚洲电影"),
    (r"^Cine\s+Horreur\s+by\s+Pluto\s*TV$", "Pluto TV 恐怖电影"),
    (r"^Cine\s+Retro\s+by\s+Pluto\s*TV$", "Pluto TV 怀旧电影"),
    (r"^Cine\s+Romance\s+by\s+Pluto\s*TV$", "Pluto TV 爱情电影"),
    (r"^Cine\s+Sci-?Fi\s+by\s+Pluto\s*TV$", "Pluto TV 科幻电影"),
    (r"^Cine\s+Thrillers\s+by\s+Pluto\s*TV$", "Pluto TV 惊悚电影"),
    (r"^Cine\s+Western\s+by\s+Pluto\s*TV$", "Pluto TV 西部电影"),
    (r"^Cine\s+666\s+by\s+Pluto\s*TV$", "Pluto TV 六六电影"),
    (r"^Cine\s+by\s+Pluto\s*TV$", "Pluto TV 电影频道"),
    (r"^Comedia\s+a\s+lo\s+bestia\s+de\s+Pluto\s*TV$", "Pluto TV 喜剧电影"),
    (r"^Comedy\s+Central\s+Pluto\s*TV(\s+BR)?$", "Pluto TV 喜剧中心"),
    (r"^BET\s+Classics\s+Pluto\s*TV$", "Pluto TV BET 经典"),
    (r"^BET\s+Pluto\s*TV(\s+BR)?$", "Pluto TV BET"),
    (r"^BET\s+Comedy\s+Movies$", "Pluto TV BET 喜剧电影"),
    (r"^BET\s+Cinema$", "Pluto TV BET 电影"),
    (r"^CC\s+Pluto\s*TV$", "Pluto TV CC"),
    (r"^MTV\s+Pluto\s*TV.*$", "Pluto TV MTV 音乐台"),
    (r"^Pluto\s*TV\s+Trending\s*Now$", "Pluto TV 热门剧场"),
    (r"^HBO\s*2(\s+.*)?$", "HBO 2 影视频道"),
    (r"^HBO\s*3(\s+.*)?$", "HBO 3 影视频道"),
    (r"^HBO\s+Xtreme.*$", "HBO 极限频道"),
    (r"^HBO(\s+.*)?$", "HBO 影视频道"),
    (r"^Cinemax\s+Classics$", "Cinemax 经典"),
    (r"^Cinemax\s+Hits$", "Cinemax 精选"),
    (r"^Cinemax(\s+.*)?$", "Cinemax 影视频道"),
    (r"^MovieSphere.*$", "电影环球"),
    (r"^MyTime\s+Movie\s+Network.*$", "MyTime 电影网"),
    (r"^TVS.*$", "TVS 电影台"),
    (r"^Viafree\s+Movies.*$", "Viafree 电影台"),
    (r"^Shemaroo.*$", "Shemaroo 宝莱坞台"),
    (r"^Rakuten\s+TV.*$", "乐天电影台"),
    (r"^Star\s+Trek\s+Movies.*$", "星际迷航电影"),
    (r"^Star\s+Maa\s+Movies$", "Star Maa 泰米尔电影"),
    (r"^Star\s+Maa$", "Star Maa 泰米尔台"),
    (r"^Star\s+Vijay\s+UK$", "Star Vijay 英国台"),
    (r"^Star\s+Cinema$", "Star 电影台"),
    (r"^Rotana\s+Cinema.*$", "罗塔纳电影台"),
    (r"^Claro\s+Cinema$", "Claro 电影台"),
    (r"^EBS\s+Cinema$", "EBS 电影台"),
    (r"^ETV\s+Cinema$", "ETV 电影台"),
    (r"^FMH\s+Movies$", "FMH 电影台"),
    (r"^FX\s+Movie\s+Channel$", "FX 电影频道"),
    (r"^Grand\s+Cinema$", "Grand 电影台"),
    (r"^Gravitas\s+Movies$", "Gravitas 电影台"),
    (r"^Hallmark\s+Movies.*$", "Hallmark 电影台"),
    (r"^HTVC\s+Movies$", "HTVC 电影台"),
    (r"^Kids\s+Movie\s+Club$", "少儿电影俱乐部"),
    (r"^Magnificent\s+Movies\s+Network$", "Magnificent 电影网"),
    (r"^Maha\s+Movie$", "Maha 电影台"),
    (r"^Mango\s*\(India\)$", "Mango 印度电影台"),
    (r"^MH\s+One\s+Movies$", "MH One 电影台"),
    (r"^Movie\s+Bangla$", "孟加拉电影台"),
    (r"^Movie\s+Punjab$", "旁遮普电影台"),
    (r"^MovieBox$", "电影盒"),
    (r"^Moviedome$", "电影天地"),
    (r"^Movies\s+Action$", "动作电影轮播"),
    (r"^Movies\s+Thriller$", "惊悚电影轮播"),
    (r"^MWD\s+Movies$", "MWD 电影台"),
    (r"^My\s+Cinema\s+Europe$", "欧洲电影台"),
    (r"^NEW\s+K\.?MOVIES$", "新 K 电影台"),
    (r"^ON\s+Movies$", "ON 电影台"),
    (r"^Oscar\s+Movies.*$", "奥斯卡电影台"),
    (r"^Paramount\s+Movie\s+Channel$", "派拉蒙电影频道"),
    (r"^Persiana\s+Cinema$", "波斯电影台"),
    (r"^Pro\s+Cinema$", "Pro 电影台"),
    (r"^Public\s+Movies$", "Public 电影台"),
    (r"^Rai\s+Movie$", "Rai 电影台"),
    (r"^Shubh\s+Cinema\s+TV$", "Shubh 电影台"),
    (r"^Silk\s+Way\s+Cinema.*$", "丝路电影台"),
    (r"^Soneri\s+Cinema$", "Soneri 电影台"),
    (r"^The\s+Movie\s+Club(\s*\+\d)?$", "电影俱乐部"),
    (r"^TVCARiB\s+Cinema$", "TVCARiB 电影台"),
    (r"^Universal\s+Cinema$", "环球电影台"),
    (r"^Wayanad\s+Vision\s+Movies$", "Wayanad 电影台"),
    (r"^Whiplash\s+Cinema$", "Whiplash 电影台"),
    (r"^ZB\s+Cinema$", "ZB 电影台"),
    (r"^24\s+Hour\s+Free\s+Movies$", "24小时免费电影"),
    (r"^30A\s+TV\s+Classic\s+Movies$", "30A 经典电影"),
    (r"^70s\s+Cinema$", "70年代电影"),
    (r"^All\s+Time\s+Movies$", "全时段电影"),
    (r"^AXN\s+Movies$", "AXN 电影台"),
    (r"^Bhojpuri\s+Cinema$", "博杰普尔电影台"),
    (r"^bTV\s+Cinema$", "bTV 电影台"),
    (r"^Cinema\s*\(.*\)$", "电影轮播"),
    (r"^Cinemaraton\s+Plus$", "Cinemaraton 电影台"),
    (r"^Classic\s+Cinema.*$", "经典电影轮播"),
    (r"^Classic\s+Movie\s+Westerns$", "西部经典电影"),
    (r"^Classic\s+Movies\s+Channel$", "经典电影频道"),
]

import re as _re

def translate_movie_en(name):
    """影视轮播英文名 → 中文；无匹配返回 None（表示应剔除）。"""
    if not name:
        return None
    k = name.strip()
    for pat, cn in MOVIE_BRAND:
        if _re.match(pat, k, _re.I):
            return cn
    return None


# 尼克频道各地区版本 → 主台
_NICK_ALL = [
    "Nick Jr.", "Nick Jr. (Italy)", "Nick Jr. (Poland)", "Nick Jr. (Romania)",
    "Nick Jr. Club (Germany)", "Nick Jr. Club (United States) BR",
    "Nick Jr. Club (United States) LatAm", "Nick Jr. Latin America",
    "Nick Jr. Pluto TV", "Nick Jr. Pluto TV CA", "Nick/Comedy Central +1",
    "Nickelodeon (Brazil)", "Nickelodeon (France)", "Nickelodeon (Poland)",
    "Nickelodeon (Portugal)", "Nickelodeon (Romania)", "Nickelodeon (Russia)",
    "Nickelodeon Arabia", "Nickelodeon Asia Indonesia", "Nickelodeon CIS",
    "Nickelodeon Clasico", "Nickelodeon Classico", "Nickelodeon Classics",
    "Nickelodeon en espanol", "Nickelodeon Flanders",
]
for _n in _NICK_ALL:
    ALL_EN[_n] = "尼克少儿频道"
for _n in ["Nickelodeon", "Nickelodeon Asia", "Nickelodeon Nick", "Nick Jr."]:
    ALL_EN[_n] = "尼克少儿频道"

# Genius Go Go Go 等
ALL_EN["Genius Go Go Go"] = " Genius 儿童频道"

# 少儿剩余杂项
_KIDS_MISC = {
    "Disney Junior Latin America": "迪士尼少儿",
    "Popeye and Friends": "大力水手与朋友",
    "Popeye the Sailor Man": "大力水手",
    "Toonami": "图纳米动画",
    "Tiny Pop": "小小波波",
    "POP TV": "POP 电视",
    "POP Kids": "POP 少儿",
    "Kidoodle TV": "奇趣儿电视",
    "Qubo": "Qubo 儿童频道",
    "CBeebies": "BBC 儿童频道",
    "BabyTV": "宝宝台",
    "Animax Asia": "动漫频道亚洲版",
    "Pogo": "皮果动画",
    "BabyFirst": "宝宝第一台",
    "BabyFirst Spanish": "宝宝第一台西语",
    "BabyFirst Southeast Asia": "宝宝第一台东南亚",
    "BabyFirst Middle East": "宝宝第一台中东版",
    "Disney Channel Middle East": "迪士尼频道中东版",
    "Nick Jr.": "尼克少儿频道",
}
ALL_EN.update({k.strip(): v.strip() for k, v in _KIDS_MISC.items()})


# 尼克/卡通细分版本补充
_NICK2 = [
    "Nickelodeon Junior", "Nickelodeon Latin America", "Nickelodeon Pluto TV",
    "Nickelodeon Teen", "Nickelodeon Teen LatAm", "Nickelodeon Toons",
    "Nickelodeon Toons LatAm", "NickOnline", "NickOnline Bob Esponja",
    "Nicktoons", "Nicktoons (France)", "Nicktoons (Poland)", "Nicktoons (Romania)",
    "Nicktoons (United States)", "Nicktoons (United States) CA", "Nicktoons CIS",
    "TeenNick (Poland)",
]
for _n in _NICK2:
    ALL_EN[_n] = "尼克少儿频道"
ALL_EN["Retro Cartoon"] = "经典动画片"
ALL_EN["Xtrema Cartoons"] = "极限动画"

# Pluto TV 节目型轮播：按题材归入中文轮播名（无题材语义的直接剔除）
_PLUTO_GENRE = [
    (r"^Pluto\s*TV\s+Action(\s+Movies)?$", "Pluto TV 动作电影"),
    (r"^Pluto\s*TV\s+Adult\s+Animation$", "Pluto TV 成人动画"),
    (r"^Pluto\s*TV\s+Adventure.*$", "Pluto TV 冒险电影"),
    (r"^Pluto\s*TV\s+Aliens$", "Pluto TV 科幻电影"),
    (r"^Pluto\s*TV\s+American\s+True\s+Crime$", "Pluto TV 真实罪案"),
    (r"^Pluto\s*TV\s+Animation$", "Pluto TV 动画"),
    (r"^Pluto\s*TV\s+ANIME.*$", "Pluto TV 动漫"),
    (r"^Pluto\s*TV\s+Aventura$", "Pluto TV 冒险电影"),
    (r"^Pluto\s*TV\s+Comedy.*$", "Pluto TV 喜剧电影"),
    (r"^Pluto\s*TV\s+Classic\s+Movie\s+Westerns$", "Pluto TV 西部电影"),
    (r"^Pluto\s*TV\s+90['']s\s+Classics$", "Pluto TV 怀旧电影"),
    (r"^Pluto\s*TV\s+Drama.*$", "Pluto TV 剧情剧"),
    (r"^Pluto\s*TV\s+True\s+Crime.*$", "Pluto TV 真实罪案"),
    (r"^Pluto\s*TV\s+Crime.*$", "Pluto TV 罪案剧"),
    (r"^Pluto\s*TV\s+Documentary.*$", "Pluto TV 纪录片"),
    (r"^Pluto\s*TV\s+Western.*$", "Pluto TV 西部电影"),
    (r"^Pluto\s*TV\s+Horror.*$", "Pluto TV 恐怖电影"),
    (r"^Pluto\s*TV\s+Romance.*$", "Pluto TV 爱情电影"),
    (r"^Pluto\s*TV\s+Thriller.*$", "Pluto TV 惊悚电影"),
    (r"^Pluto\s*TV\s+Sci-?Fi.*$", "Pluto TV 科幻电影"),
    (r"^Pluto\s*TV\s+Family.*$", "Pluto TV 家庭电影"),
    (r"^Pluto\s*TV\s+Kids.*$", "Pluto TV 少儿动画"),
    (r"^Pluto\s*TV\s+Anime\s+Movies$", "Pluto TV 动漫电影"),
    (r"^Pluto\s*TV\s+Classic\s+Movies.*$", "Pluto TV 经典电影"),
    (r"^Pluto\s*TV\s+Love.*$", "Pluto TV 爱情电影"),
    (r"^Pluto\s*TV\s+News.*$", "Pluto TV 新闻"),
    (r"^Pluto\s*TV\s+Sports.*$", "Pluto TV 体育"),
    (r"^Pluto\s*TV\s+Music.*$", "Pluto TV 音乐"),
    (r"^Pluto\s*TV\s+Reality.*$", "Pluto TV 真人秀"),
    (r"^Pluto\s*TV\s+.*Crime.*$", "Pluto TV 罪案剧"),
    (r"^Pluto\s*TV\s+.*Movies?$", "Pluto TV 电影频道"),
    (r"^Pluto\s*TV\s+.*Series$", "Pluto TV 剧集频道"),
    (r"^Pluto\s*TV\s+.*Drama$", "Pluto TV 剧情剧"),
    (r"^Pluto\s*TV\s+.*Comedy$", "Pluto TV 喜剧电影"),
    (r"^Pluto\s*TV\s+.*Action$", "Pluto TV 动作电影"),
    (r"^Pluto\s*TV\s+.*Animation$", "Pluto TV 动画"),
    (r"^Pluto\s*TV\s+.*Anime$", "Pluto TV 动漫"),
    (r"^Pluto\s*TV\s+.*Kids$", "Pluto TV 少儿动画"),
    (r"^Pluto\s*TV\s+.*$", "Pluto TV 轮播"),
    (r"^More\s+Pluto\s*TV\s+Comedy$", "Pluto TV 喜剧电影"),
    (r"^Comedy\s+Central\s+Pluto\s*TV\s+LatAm$", "Pluto TV 喜剧中心"),
    (r"^Investigation\s+by\s+Pluto\s*TV$", "Pluto TV 调查纪实"),
    (r"^HBO\s*\(Romania\)$", "HBO"),
]
for _pat, _cn in _PLUTO_GENRE:
    ALL_EN[_pat] = _cn   # 键是正则，translate_en 走正则兜底

# 最后一批
ALL_EN["ZB Cartoon"] = " ZB 动画频道"
ALL_EN["HBO (Romania)"] = "HBO"
ALL_EN["Pluto Classic Movie Westerns"] = "Pluto TV 西部电影"
ALL_EN["Series by Pluto TV"] = "Pluto TV 剧集频道"
ALL_EN["Logo Pluto TV"] = "Pluto TV 频道"

# ═══════════════════════════════════════════════════════════════════
# 六、补充归并键：央视 vs 央视中文写法、Pluto 主题键
# ═══════════════════════════════════════════════════════════════════

# "央视文化精品" 与 "CCTV 文化精品" 是同一个台 → 统一键
for _a in ["央视文化精品", "央视文化精品频道", "CCTV文化精品", "CCTV-文化精品"]:
    ALIAS_KEY_FIX[_a.upper()] = "CCTV文化精品"
for _a in ["央视怀旧剧场", "CCTV怀旧剧场"]:
    ALIAS_KEY_FIX[_a.upper()] = "CCTV怀旧剧场"
for _a in ["央视第一剧场", "CCTV第一剧场"]:
    ALIAS_KEY_FIX[_a.upper()] = "CCTV第一剧场"
for _a in ["央视风云音乐", "CCTV风云音乐"]:
    ALIAS_KEY_FIX[_a.upper()] = "CCTV风云音乐"
for _a in ["央视风云剧场", "CCTV风云剧场"]:
    ALIAS_KEY_FIX[_a.upper()] = "CCTV风云剧场"
for _a in ["央视风云足球", "CCTV风云足球"]:
    ALIAS_KEY_FIX[_a.upper()] = "CCTV风云足球"
for _a in ["央视台球", "CCTV央视台球", "CCTV台球"]:
    ALIAS_KEY_FIX[_a.upper()] = "CCTV央视台球"
for _a in ["央视世界地理", "CCTV世界地理"]:
    ALIAS_KEY_FIX[_a.upper()] = "CCTV世界地理"
for _a in ["央视兵器科技", "CCTV兵器科技"]:
    ALIAS_KEY_FIX[_a.upper()] = "CCTV兵器科技"
for _a in ["央视女性时尚", "CCTV女性时尚"]:
    ALIAS_KEY_FIX[_a.upper()] = "CCTV女性时尚"
for _a in ["央视健康", "CCTV健康"]:
    ALIAS_KEY_FIX[_a.upper()] = "CCTV健康"

# 国际品牌电影台：保留品牌识别度并加中文说明
ALL_EN["HBO"] = "HBO 影视频道"
ALL_EN["HBO 2"] = "HBO 2 影视频道"
ALL_EN["HBO 3"] = "HBO 3 影视频道"
ALL_EN["Cinemax"] = "Cinemax 影视频道"
ALL_EN["Pluto TV MTV"] = "Pluto TV MTV 音乐台"

# ═══════════════════════════════════════════════════════════════════
# 八、命名规范化 + 归并键补充
# ═══════════════════════════════════════════════════════════════════

# "XX电视台-2" → "XX电视台二套"；统一分册命名
import re as _re2

def normalize_display_v2(raw_name):
    """在 normalize_display 基础上再做命名规范化 + 污染清洗。"""
    raw_name = clean_polluted(raw_name)
    name, key = normalize_display(raw_name)
    if not name:
        return name, key
    # "青岛电视台-2" → "青岛电视台二套"
    m = _re2.match(r"^(.*电视台)-(\d+)$", name)
    if m:
        cn = {"1": "一套", "2": "二套", "3": "三套", "4": "四套", "5": "五套",
              "6": "六套", "7": "七套", "8": "八套"}.get(m.group(2), m.group(2) + "套")
        name = m.group(1) + cn
        key = _re2.sub(r"[\s_\-—–·•|]+", "", name).upper()
    return name, key

# 同台多写法归并（第二批）
for _a, _b in [
    ("绍兴电视台公共", "绍兴公共"),
    ("绍兴公共", "绍兴公共"),
    ("TVBS亚洲", "TVBS亚洲台"),
    ("TVBS亚洲台", "TVBS亚洲台"),
    ("CGNTV中文", "CGTN中文台"),
    ("CGTN中文", "CGTN中文台"),
    ("亚洲电视网中东", "亚洲电视网"),
    ("东森财经新闻", "东森财经新闻台"),
    ("三立新闻", "三立新闻台"),
    ("广州综合频道", "广州综合"),
    ("浙江民生休闲", "浙江民生"),
    ("浙江经济生活", "浙江经济生活"),
    ("安徽合肥公共", "合肥公共"),
    ("南通崇川综合", "南通崇川综合"),
    ("江西公共农业", "江西公共农业"),
    ("南通都市生活", "南通都市生活"),
]:
    ALIAS_KEY_FIX[_a.upper()] = _b.upper()


# ═══════════════════════════════════════════════════════════════════
# 九、清洗被上游 group-title 污染的台名 + 话术节目名归并
# ═══════════════════════════════════════════════════════════════════

def clean_polluted(name):
    """台名里混入 "group-title=..." / 引号残串时，截取干净部分。"""
    if not name:
        return name
    s = name
    # 形如  xxx' group-title='影视',xxx" group-title="影视",xxx
    m = _re.search(r"^(.*?)['\"]\s*group-title=", s)
    if m:
        s = m.group(1)
    s = s.strip(" \"'\u201c\u201d\u2018\u2019")
    # 去掉结尾多余的分号/逗号
    s = _re.sub(r"[;；,，\s]+$", "", s)
    return s or name


# CGTN 系列统一命名与归并
CGTN_FIX = {
    "CGNTV中文台": "CGTN 中文台", "CGTN中文": "CGTN 中文台",
    "CGTN中文台": "CGTN 中文台",
    "CGTN记录": "CGTN纪录", "CGTN纪录": "CGTN纪录",
    "CGTN英语": "CGTN英语纪录", "CGTN英语纪录": "CGTN英语纪录",
    "CGTN西语": "CGTN西班牙语", "CGTN西班牙语": "CGTN西班牙语",
    "CGTN阿语": "CGTN阿拉伯语", "CGTN阿拉伯语": "CGTN阿拉伯语",
    "CGTN俄语": "CGTN俄语",
    "CGTN法语": "CGTN法语",
    "CGTN全球财经": "CGTN全球财经", "CGTN Global Biz": "CGTN全球财经",
    "CGTN中国国际电视台": "CGTN",
    "CGTN": "CGTN",
    "CGTN Documentary": "CGTN纪录",
}
for _a, _b in CGTN_FIX.items():
    ALL_EN[_a] = _b

# CGTN 系列归并键（去空格后统一）
for _a in ["CGTN中文台", "CGTN", "CGTN纪录", "CGTN英语纪录", "CGTN西班牙语",
           "CGTN阿拉伯语", "CGTN俄语", "CGTN法语", "CGTN全球财经"]:
    ALIAS_KEY_FIX[_a.upper()] = _a.upper()


# ═══════════════════════════════════════════════════════════════════
# 十、地市新闻台同台多写法归并（"XX新闻综合" 与 "XX综合新闻频道" 是同一台）
# ═══════════════════════════════════════════════════════════════════

_NEWS_CITY_ALIAS = {
    "东莞": ["东莞新闻综合", "东莞综合新闻频道", "东莞新闻频道"],
    "南昌": ["南昌新闻综合", "南昌新闻综合频道", "南昌新闻频道"],
    "长沙": ["长沙新闻综合", "长沙新闻频道", "长沙新闻综合频道"],
    "兰州": ["兰州新闻综合", "兰州综合新闻频道", "兰州新闻频道"],
    "哈尔滨": ["哈尔滨新闻综合", "哈尔滨综合新闻频道", "哈尔滨新闻频道"],
    "赤峰": ["赤峰新闻综合", "赤峰综合新闻频道", "赤峰新闻频道"],
    "福州": ["福州新闻综合", "福州广播电视台新闻综合频道", "福州新闻频道"],
    "西安": ["西安新闻", "西安新闻综合", "西安新闻频道"],
    "南京": ["南京新闻综合", "南京新闻频道", "南京综合新闻频道"],
    "上海": ["上海新闻", "上海新闻综合", "上海新闻频道"],
    "天津": ["天津新闻", "天津新闻综合"],
    "重庆": ["重庆新闻", "重庆新闻综合"],
    "北京": ["北京新闻", "北京新闻综合"],
    "广州": ["广州新闻", "广州新闻综合"],
    "济南": ["济南新闻综合", "济南新闻频道"],
    "苏州": ["苏州新闻综合", "苏州新闻频道"],
    "无锡": ["无锡新闻综合", "无锡新闻频道"],
    "南通": ["南通新闻综合", "南通新闻频道"],
    "徐州": ["徐州新闻综合", "徐州新闻频道"],
    "绍兴": ["绍兴新闻综合", "绍兴新闻频道"],
    "温州": ["温州新闻综合", "温州新闻频道"],
    "杭州": ["杭州新闻综合", "杭州新闻频道"],
    "石家庄": ["石家庄新闻综合", "石家庄新闻频道"],
    "青岛": ["青岛新闻综合", "青岛新闻频道"],
    "济南综合": ["济南综合"],
    "太原": ["太原新闻综合", "太原新闻频道"],
    "沈阳": ["沈阳新闻综合", "沈阳新闻频道"],
    "长春": ["长春新闻综合", "长春新闻频道"],
    "合肥": ["合肥新闻综合", "合肥新闻频道"],
    "昆明": ["昆明新闻综合", "昆明新闻频道"],
    "贵阳": ["贵阳新闻综合", "贵阳新闻频道"],
    "南宁新闻综合": ["南宁新闻综合", "南宁新闻频道"],
    "海口": ["海口新闻综合", "海口新闻频道"],
    "乌鲁木齐": ["乌鲁木齐新闻综合", "乌鲁木齐新闻频道"],
    "呼和浩特": ["呼和浩特新闻综合", "呼和浩特新闻频道"],
    "烟台": ["烟台新闻综合", "烟台新闻频道"],
    "潍坊": ["潍坊新闻综合", "潍坊新闻频道"],
    "嘉兴": ["嘉兴新闻综合", "嘉兴新闻频道"],
    "金华": ["金华新闻综合", "金华新闻频道"],
    "西宁": ["西宁新闻综合", "西宁新闻频道"],
    "包头": ["包头新闻综合", "包头新闻频道"],
    "黄山": ["黄山新闻综合", "黄山新闻频道"],
    "齐齐哈尔": ["齐齐哈尔新闻综合", "齐齐哈尔新闻频道"],
    "扬州": ["扬州新闻频道", "扬州新闻综合"],
    "芜湖": ["芜湖新闻综合", "芜湖新闻频道"],
    "宜昌": ["宜昌新闻综合", "宜昌新闻频道"],
}
for _city, _names in _NEWS_CITY_ALIAS.items():
    _canon = _names[0]
    for _n in _names:
        ALIAS_KEY_FIX[_n.upper()] = _canon.upper()


# 游戏台归并键：同一游戏的不同平台/写法合并为一个台
for _a, _b in [
    ("广州竞赛频道", "广州竞赛"),
    ("赛事睛彩竞技", "睛彩竞技"),
    ("NewTV哒啵赛事", "NewTV哒啵电竞"),
    ("NewTV哒啵电竞", "NewTV哒啵电竞"),
    ("游戏秀频道", "游戏节目中心"),
    ("CS2轮播", "CS2 轮播"),
    ("CS 2轮播", "CS2 轮播"),
    ("DOTA2轮播", "DOTA2 轮播"),
    ("FIFA轮播", "FIFA 轮播"),
    ("JJ斗地主轮播", "JJ斗地主 轮播"),
    ("QQ飞车·手游轮播", "QQ飞车手游 轮播"),
    ("云顶之弈轮播", "云顶之弈 轮播"),
    ("使命召唤·手游轮播", "使命召唤手游 轮播"),
    ("和平精英轮播", "和平精英 轮播"),
    ("无畏契约轮播", "无畏契约 轮播"),
    ("永劫无间轮播", "永劫无间 轮播"),
    ("火影忍者轮播", "火影忍者 轮播"),
    ("穿越火线·手游轮播", "穿越火线手游 轮播"),
    ("穿越火线轮播", "穿越火线 轮播"),
    ("第五人格轮播", "第五人格 轮播"),
    ("绝地求生轮播", "绝地求生 轮播"),
    ("英雄联盟·手游轮播", "英雄联盟手游 轮播"),
    ("英雄联盟轮播", "英雄联盟 轮播"),
    ("跑跑卡丁车·手游轮播", "跑跑卡丁车手游 轮播"),
    ("跑跑卡丁车轮播", "跑跑卡丁车 轮播"),
    ("金铲铲之战轮播", "金铲铲之战 轮播"),
    ("王者荣耀轮播", "王者荣耀 轮播"),
]:
    ALIAS_KEY_FIX[_a.upper()] = _b.upper()


# 港澳台同台多写法归并（第二批）
for _a, _b in [
    ("三立新闻", "三立新闻台"),
    ("台视新闻", "台视新闻台"),
    ("民视新闻", "民视新闻台"),
    ("纬来体育", "纬来体育台"),
    ("明珠台", "无线电视明珠台"),
    ("凤凰中文", "凤凰中文台"),
    ("凤凰资讯", "凤凰资讯台"),
    ("凤凰香港", "凤凰香港台"),
    ("亚洲电视网", "亚洲电视网"),
    ("TVBS亚洲", "TVBS亚洲台"),
    ("CGNTV中文台", "CGTN中文台"),
    ("CGTN中文", "CGTN中文台"),
    ("东森财经新闻", "东森财经新闻台"),
    ("八大精彩台", "八大综合台"),
    ("中视", "中视"),
    ("公视", "公视"),
    ("华视", "华视"),
    ("台视", "台视"),
    ("民视", "民视"),
    ("翡翠台", "翡翠台"),
]:
    ALIAS_KEY_FIX[_a.upper()] = _b.upper()


# 港澳台新闻/综合频道同台多写法归并（第三批）
for _a, _b in [
    ("TVBS新闻", "TVBS新闻台"),
    ("TVBS 新闻", "TVBS新闻台"),
    ("TVB娱乐新闻", "TVB娱乐新闻台"),
    ("TVB无线新闻", "TVB无线新闻台"),
    ("TVB无线新闻（备用）", "TVB无线新闻台"),
    ("三立新闻", "三立新闻台"),
    ("东森新闻", "东森新闻台"),
    ("东森财经新闻", "东森财经新闻台"),
    ("中天新闻", "中天新闻台"),
    ("中视新闻", "中视新闻台"),
    ("台视新闻", "台视新闻台"),
    ("民视新闻", "民视新闻台"),
    ("寰宇新闻", "寰宇新闻台"),
    ("年代新闻", "年代新闻台"),
    ("无线新闻台", "TVB无线新闻台"),
    ("BRTV新闻", "BRTV新闻台"),
    ("HOY综合台", "HOY 综合台"),
    ("MOMO综合台", "MOMO 综合台"),
    ("NewTV精品综合", "NewTV 精品综合"),
    ("ViuTV综合台", "ViuTV 综合台"),
    ("三立综合", "三立综合台"),
    ("东森综合", "东森综合台"),
    ("纬来综合台", "纬来综合台"),
]:
    ALIAS_KEY_FIX[_a.upper()] = _b.upper()


# ═══════════════════════════════════════════════════════════════════
# 十一、少儿/影视组「同台多写法」与「话术式节目名」处理
# ═══════════════════════════════════════════════════════════════════

# ① 同台多写法 → 归并到规范名（键）
_KIDS_MERGE = {
    "北京卡酷少儿": "北京卡酷少儿",
    "北京卡酷少儿频道": "北京卡酷少儿",
    "北京卡酷": "北京卡酷少儿",
    "卡酷少儿": "北京卡酷少儿",
    "卡酷动画": "北京卡酷少儿",
    "卡酷动画频道": "北京卡酷少儿",
    "卡酷少儿频道": "北京卡酷少儿",
    "卡酷": "北京卡酷少儿",
    "内蒙古少儿": "内蒙古少儿",
    "内蒙古少儿频道": "内蒙古少儿",
    "内蒙少儿": "内蒙古少儿",
    "内蒙少儿频道": "内蒙古少儿",
    "四川妇女儿童": "四川妇女儿童",
    "四川妇女儿童频道": "四川妇女儿童",
    "四川妇儿": "四川妇女儿童",
    "山东少儿": "山东少儿",
    "山东少儿频道": "山东少儿",
    "山东少儿台": "山东少儿",
    "河北少儿": "河北少儿",
    "河北少儿频道": "河北少儿",
    "河北少儿科教": "河北少儿科教",
    "浙江少儿": "浙江少儿",
    "浙江少儿频道": "浙江少儿",
    "江苏少儿": "江苏少儿",
    "江苏少儿频道": "江苏少儿",
    "南京少儿": "南京少儿",
    "南京少儿频道": "南京少儿",
    "宁夏少儿": "宁夏少儿",
    "宁夏少儿频道": "宁夏少儿",
    "广东少儿": "广东少儿",
    "广东少儿频道": "广东少儿",
    "江西少儿": "江西少儿",
    "江西少儿频道": "江西少儿",
    "江西少儿家庭": "江西少儿",
    "海南少儿": "海南少儿",
    "海南少儿频道": "海南少儿",
    "深圳少儿": "深圳少儿",
    "深圳少儿频道": "深圳少儿",
    "黑龙江少儿": "黑龙江少儿",
    "黑龙江少儿频道": "黑龙江少儿",
    "福建少儿": "福建少儿",
    "福建少儿频道": "福建少儿",
    "甘肃少儿": "甘肃少儿",
    "甘肃少儿频道": "甘肃少儿",
    "福州少儿": "福州少儿",
    "福州少儿频道": "福州少儿",
    "动漫秀场": "动漫秀场",
    "动漫秀场频道": "动漫秀场",
    "爱动漫": "爱动漫",
    "iHOT爱动漫": "爱动漫",
    "优漫卡通": "优漫卡通",
    "优漫卡通频道": "优漫卡通",
    "炫动卡通": "炫动卡通",
    "炫动卡通频道": "炫动卡通",
    "金鹰卡通": "金鹰卡通",
    "嘉佳卡通": "嘉佳卡通",
    "卡通小子频道": "卡通小子频道",
    "卡通经典": "卡通经典",
    "卡通卡通": "卡通卡通",
    "经典动画片": "经典动画片",
    "新动漫": "新动漫",
    "极限动画": "极限动画",
    "ZB动画频道": "ZB 动画频道",
    "CN卡通": "CN 卡通",
    "黑莓动画": "黑莓动画",
    "黑莓动画频道": "黑莓动画",
    "NewTV黑莓动画": "黑莓动画",
    # 少儿台名里的「频道」后缀统一去掉（同一台）
    "中国教育电视台一频道": "中国教育电视台一频道",
    "中国教育电视台三频道": "中国教育电视台三频道",
}
for _a, _b in _KIDS_MERGE.items():
    ALIAS_KEY_FIX[_a.upper()] = _b.upper()

# ② 话术式节目名（少儿组里的「XX动漫」「XX吧」等单集节目名）→ 剔除或归并
#    这些不是电视台频道，是某个动画的单集/轮播条目
_SHOW_NAME_RE = re.compile(
    r"(「[^」]*」|\[动漫动画]|\|傍晚猴|^新?七龙珠[,，]|"
    r"^厨神小当家|^国语版柯南|^城市猎人动漫版|^小排球|^希望能用动画|"
    r"^真真假假|^瑞克与莫蒂|^经典动漫假面骑士|^豆瓣|^高达动画元祖|"
    r"^鲁迅|ardo)")


# ③ 第二批：省级教育/少儿台的「频道」后缀与简称统一
for _a, _b in [
    ("北京卡酷少儿频道", "北京卡酷少儿"),
    ("卡酷少儿", "北京卡酷少儿"),
    ("北京卡酷", "北京卡酷少儿"),
    ("卡酷动画", "北京卡酷少儿"),
    ("山东少儿频道", "山东少儿"),
    ("山东少儿", "山东少儿"),
    ("山东少儿", "山东教育"),
    ("山东少儿频道", "山东教育"),
    ("山东教育", "山东教育"),
    ("山东教育频道", "山东教育"),
    ("江苏教育频道", "江苏教育"),
    ("江苏教育", "江苏教育"),
    ("滁州科教频道", "滁州科教"),
    ("滁州科教", "滁州科教"),
    ("辽宁青少", "辽宁教育青少"),
    ("辽宁教育青少", "辽宁教育青少"),
    ("黑龙江少儿", "黑龙江少儿"),
    ("河北少儿科教", "河北少儿科教"),
    ("中国教育台-1", "中国教育电视台一频道"),
    ("中国教育台-2", "中国教育电视台二频道"),
    ("CETV-1", "中国教育电视台一频道"),
    ("CETV-2", "中国教育电视台二频道"),
    ("CETV-3", "中国教育电视台三频道"),
    ("CETV-4", "中国教育电视台四频道"),
    ("CETV-1综合教育", "中国教育电视台一频道"),
    ("CETV-2空中课堂", "中国教育电视台二频道"),
    ("CETV-3教育服务", "中国教育电视台三频道"),
    ("CETV-4职业教育", "中国教育电视台四频道"),
    ("尼克少儿频道", "尼克少儿频道"),
    ("尼克少儿", "尼克少儿频道"),
    ("爱动漫", "爱动漫"),
    ("iHOT爱动漫", "爱动漫"),
]:
    ALIAS_KEY_FIX[_a.upper()] = _b.upper()

# ④ 显示名规范表：归并后统一展示为这个（没有则用最简形式）
DISPLAY_CANON = {
    "北京卡酷少儿": "北京卡酷少儿",
    "内蒙古少儿": "内蒙古少儿",
    "山东少儿": "山东少儿",
    "四川妇女儿童": "四川妇女儿童",
    "中国教育电视台一频道": "中国教育电视台一频道",
    "中国教育电视台二频道": "中国教育电视台二频道",
    "中国教育电视台三频道": "中国教育电视台三频道",
    "中国教育电视台四频道": "中国教育电视台四频道",
    "辽宁教育青少": "辽宁教育青少",
    "滁州科教": "滁州科教",
    "江苏教育": "江苏教育",
}


# ⑤ 「XX新闻综合」与「XX综合新闻频道」语序不同的同台归并（通用规则）
#    键：把「综合新闻频道」与「新闻综合」统一成「新闻综合」
_NEWS_ORDER_FIX = [
    ("综合新闻频道", "新闻综合"),
    ("综合新闻", "新闻综合"),
    ("新闻综合频道", "新闻综合"),
]
for _a, _b in _NEWS_ORDER_FIX:
    ALIAS_KEY_FIX[_a] = _b


# ⑥ 「XX新闻」与「XX新闻综合」同台归并（城市只有一套新闻台的情况）
for _a, _b in [
    ("长沙新闻", "长沙新闻综合"),
    ("西安新闻", "西安新闻综合"),
    ("北京新闻", "北京新闻综合"),
    ("天津新闻", "天津新闻综合"),
    ("重庆新闻", "重庆新闻综合"),
    ("广州新闻", "广州新闻综合"),
    ("上海新闻", "上海新闻综合"),
    ("内蒙新闻", "内蒙新闻综合"),
    ("中国蓝新闻", "中国蓝新闻"),
    ("上海新闻", "上海新闻综合"),
    ("上海新闻综合", "上海新闻综合"),
]:
    ALIAS_KEY_FIX[_a.upper()] = _b.upper()


# ⑦ 「CCTV怀旧剧场」与「怀旧剧场」等：去掉 CCTV 前缀后同名即同一台
_CCTV_PROFESSIONAL = [
    "怀旧剧场", "第一剧场", "风云剧场", "风云足球", "风云音乐",
    "兵器科技", "女性时尚", "世界地理", "文化精品", "健康",
    "高尔夫·网球", "卫生健康", "央视台球", "台球",
]
for _n in _CCTV_PROFESSIONAL:
    ALIAS_KEY_FIX[("CCTV" + _n).upper()] = _n.upper()
    ALIAS_KEY_FIX[_n.upper()] = _n.upper()

# ⑧ 「CCTV+1频道」「CCTV+ 1 频道」统一
for _a, _b in [
    ("CCTV+1频道", "CCTV+1频道"),
    ("CCTV+2频道", "CCTV+2频道"),
    ("CCTV+1", "CCTV+1频道"),
    ("CCTV+2", "CCTV+2频道"),
]:
    ALIAS_KEY_FIX[_a.upper()] = _b.upper()


# ⑨ 央视 vs 央视中文前缀的统一（"央视文化精品" = "CCTV文化精品"）
for _n in ["文化精品", "怀旧剧场", "第一剧场", "风云剧场", "风云足球", "风云音乐",
           "兵器科技", "女性时尚", "世界地理", "健康", "卫生健康", "高尔夫·网球",
           "台球", "中学生", "发现之旅", "老故事", "电视指南", "央视高网"]:
    ALIAS_KEY_FIX[("央视" + _n).upper()] = _n.upper()
    ALIAS_KEY_FIX[("CCTV" + _n).upper()] = _n.upper()
    ALIAS_KEY_FIX[_n.upper()] = _n.upper()

# ⑩ 省级卫视别称（"海峡卫视" = "福建海峡卫视"）
for _a, _b in [
    ("福建海峡卫视", "海峡卫视"),
    ("澳视卫星", "澳视卫星"),
    ("澳门卫视", "澳视卫星"),
    ("陕西农林卫视", "农林卫视"),
    ("农林卫视", "农林卫视"),
    ("广东大湾区", "大湾区卫视"),
    ("蒙语卫视", "内蒙古蒙语卫视"),
]:
    ALIAS_KEY_FIX[_a.upper()] = _b.upper()


# ═══════════════════════════════════════════════════════════════════
# 一、需要剔除的频道（与央视无关 / 不属于电视盒子实用频道）
# ═══════════════════════════════════════════════════════════════════

# 朝鲜中央台等与央视无关的境外台
EXCLUDE_NAMES = {
    "朝鲜中央台", "朝鲜央视", "KBS WORLD",
}

# 影视轮播中大量重复的"话术式"节目名（如"电影_发哥"），这类不是独立电视台，
# 归入影视组但按题材归并，避免同一题材几十个条目。
MOVIE_TOPIC_KEYS = [
    ("武侠", "经典武侠电影轮播"), ("动作", "动作电影轮播"), ("喜剧", "喜剧电影轮播"),
    ("恐怖", "恐怖电影轮播"), ("科幻", "科幻电影轮播"), ("悬疑", "悬疑电影轮播"),
    ("犯罪", "犯罪电影轮播"), ("爱情", "爱情电影轮播"), ("动漫", "动画电影轮播"),
    ("综艺", "综艺轮播"), ("体育", "体育电影轮播"), ("战争", "战争电影轮播"),
    ("灾难", "灾难电影轮播"), ("西部", "西部电影轮播"), ("奇幻", "奇幻电影轮播"),
    ("传记", "传记电影轮播"), ("纪录片", "纪录轮播"), ("剧场", "剧场轮播"),
    ("影院", "影院轮播"), ("电影", "电影轮播"), ("电视剧", "电视剧轮播"),
]

# ═══════════════════════════════════════════════════════════════════
# 二、影视类识别（判断一个频道是否属于"网上轮播影视"而非电视台）
# ═══════════════════════════════════════════════════════════════════

FILM_KW = ["电影", "影视", "影院", "剧场", "剧集", "轮播", "院线", "大片",
           "动漫电影", "动画电影", "电影网", "Movies", "Cinema", "Cine",
           "Film", "Theater", "Theatre"]

# 明确是电视台的地方台影视频道（这些必须留在地方/卫视组，不能进影视组）
TELEVISION_CHANNEL_KW = ["电视", "卫视", "台", "频道", "综合", "新闻", "卫视",
                         "经济", "都市", "文体", "生活", "教育", "少儿", "科教"]

# 港澳台影视频道（这些是香港/台湾的电视电影频道，属于电视台体系，留在港澳台）
HK_TV_KW = ["TVB", "无线", "凤凰", "翡翠", "明珠", "亚视", "星空", "东森",
            "TVBS", "ViuTV", "香港", "台湾", "澳门", "TVE", "RTHK"]

# ═══════════════════════════════════════════════════════════════════
# 三、新闻组权威白名单（只保留热门且权威）
# ═══════════════════════════════════════════════════════════════════

# 新闻组筛选：只保留热门且权威
# 判定维度：①国家级台 ②省会/一线城市新闻台 ③港澳台权威新闻台 ④国际主流媒体
NEWS_NATIONAL = [
    "央视", "CCTV", "CETV", "中国教育电视台", "新华", " CGTN",
]
NEWS_HKMO = [
    "凤凰卫视", "凤凰中文台", "凤凰资讯台", "凤凰香港台", "TVBS", "无线新闻台",
    "ViuTV", "香港无线", "香港开电视", "翡翠台", "明珠台", "寰宇新闻",
    "有线新闻", "now 新闻", "澳门澳视", "台湾视屏",
]
NEWS_INTL = [
    "BBC", "CNN", "国际新闻", "环球新闻", "半岛新闻", "东方卫视新闻",
    "中国蓝新闻", "内蒙新闻", "北京新闻", "香港新闻",
]
# 省会与一线城市（新闻台权威且有观看价值）
NEWS_CITIES = [
    "北京", "上海", "广州", "深圳", "天津", "重庆", "杭州", "南京", "成都",
    "武汉", "西安", "长沙", "郑州", "济南", "青岛", "大连", "沈阳", "哈尔滨",
    "长春", "石家庄", "太原", "合肥", "福州", "厦门", "南昌", "昆明", "贵阳",
    "南宁", "兰州", "西宁", "银川", "乌鲁木齐", "呼和浩特", "拉萨", "海口",
    "苏州", "无锡", "宁波", "温州", "东莞", "佛山", "徐州", "常州", "南通",
    "洛阳", "襄阳", "宜昌", "十堰", "荆门", "汕头", "珠海", "中山", "嘉兴",
    "绍兴", "金华", "台州", "扬州", "保定", "唐山", "潍坊", "烟台", "淄博",
    "临沂", "南阳", "桂林", "柳州", "遵义", "绵阳", "大同", "包头", "赤峰",
    "鞍山", "延边", "齐齐哈尔", "北海", "张家界", "黄山",
]
# 明显冷门/县级新闻台关键词（额外兜底剔除）
NEWS_COLD = [
    "兵团", "农垦", "县", "区", "旗", "乡", "镇", "村", "农场", "林场",
    "兵团七师", "兵团八师", "兵团一师", "兵团二师", "兵团三师", "兵团四师",
    "兵团五师", "兵团六师", "兵团九师", "兵团十师",
]

# 省级卫视的卫视频道通常也叫"新闻"，需从新闻组排除
NEWS_EXCLUDE_SUB = ["朝鲜", "纪实", "cctv-13", "cctv13"]

# ═══════════════════════════════════════════════════════════════════
# 四、地方台保留范围（省内 + 热门地区 + 高热度）
# ═══════════════════════════════════════════════════════════════════

# 湖北省内（全部保留）
HUBEI_PROV = ["武汉", "襄阳", "襄樊", "宜昌", "荆州", "黄冈", "孝感", "荆门",
              "黄石", "咸宁", "随州", "恩施", "鄂州", "神农架", "十堰", "茅箭",
              "张湾", "郧阳", "郧县", "丹江口", "江夏", "仙桃", "潜江", "天门",
              "应城", "孝昌", "大悟", "云梦", "沙洋", "钟祥", "京山", "监利",
              "洪湖", "石首", "公安", "江陵", "松滋", "枝江", "宜都", "当阳",
              "夷陵", "长阳", "五峰", "兴山", "秭归", "建始", "利川", "郧西",
              "竹山", "竹溪", "房县", "老河口", "宜城", "南漳", "谷城", "保康",
              "枣阳", "广水", "曾都", "团风", "红安", "麻城", "罗田", "英山",
              "浠水", "蕲春", "武穴", "黄梅", "通城", "崇阳", "通山", "赤壁",
              "嘉鱼", "汉川", "汉口", "武昌", "汉阳", "青山", "硚口", "江汉",
              "江岸", "东西湖", "蔡甸", "汉南"]

# 热门地区（全国）
HOT_REGIONS = [
    "北京", "上海", "广州", "深圳", "杭州", "南京", "成都", "重庆", "苏州",
    "天津", "青岛", "大连", "宁波", "厦门", "福州", "长沙", "郑州", "济南",
    "合肥", "西安", "沈阳", "大连", "哈尔滨", "长春", "石家庄", "太原",
    "昆明", "贵阳", "南宁", "兰州", "西宁", "银川", "乌鲁木齐", "呼和浩特",
    "拉萨", "海口", "三亚", "东莞", "佛山", "珠海", "无锡", "常州", "徐州",
    "温州", "泉州", "惠州", "中山", "汕头", "嘉兴", "绍兴", "金华", "台州",
    "扬州", "镇江", "泰州", "盐城", "南通", "保定", "廊坊", "唐山", "秦皇岛",
    "潍坊", "烟台", "淄博", "临沂", "洛阳", "开封", "南阳", "襄阳", "桂林",
    "柳州", "遵义", "绵阳", "宜宾", "德阳", "大同", "临汾", "运城", "包头",
    "赤峰", "鞍山", "抚顺", "吉林市", "延边", "齐齐哈尔", "大庆", "洛阳",
    "三亚", "北海", "张家界", "黄山", "洛阳", "开封",
]

# 热门地方台类型（省级/市级台的主要频道类型）
LOCAL_HOT_TYPES = ["综合", "新闻", "都市", "经济", "生活", "文艺", "科教",
                    "教育", "少儿", "影视", "综艺", "文体", "公共", "都市",
                    "民生", "法治", "影视", "旅游", "海洋", "高新", "信息",
                    "图文", "应急", "乡村振兴", "农业", "军事", "人文", "纪录"]

# 明显低价值的冷门/县级台关键词
LOCAL_JUNK_KW = ["字幕", "測試", "测试", "占位", "备用线路", "回看", "点播",
                 "少儿园", "幼儿园", "中学", "小学", "医院", "银行", "工厂",
                 "农场", "校园", "教学", "监拍", "监控", "慢直播", "风景",
                 "地方新闻台"]

# ═══════════════════════════════════════════════════════════════════
# 五、分组顺序
# ═══════════════════════════════════════════════════════════════════

GROUP_ORDER = ["央视", "卫视", "地方", "港澳台", "新闻", "少儿", "游戏", "影视", "国际"]


def is_film_roundup(name, group):
    """判断是否属于影视频道（应进影视组）。

    地方台/港澳台里的电影频道、电视剧频道、剧场等统一归影视组；
    但「XX电视/XX卫视/XX综合/XX新闻」这类是电视台主体频道，留在原组。
    """
    if group == "影视":
        return True
    # 少儿组里的话术式动画电影节目名 → 影视组
    if group == "少儿" and re.match(
            r"^(总动员|经典|童心|日本|重温|回味|再看|高清|超清).{0,14}(动画电影|动漫电影)", name):
        return True
    if group in ("央视", "卫视", "少儿"):
        return False
    if any(k in name for k in HK_TV_KW):
        return False
    # 明确的影视类词
    if any(k in name for k in ["电影", "影视", "影院", "剧场", "剧集", "大片"]):
        return True
    # 电视剧频道（电视台的剧场频道）→ 影视组
    if "电视剧" in name and "频道" in name:
        return True
    # 话术式动画电影节目名 → 影视组（少儿组里的话术节目）
    if re.match(r"^(总动员|经典|童心|日本|重温|回味|再看).{0,12}(动画电影|动漫电影)", name):
        return True
    return False


def is_topic_roundup(name):
    """判断是否属于节目型轮播（话术式节目名）。"""
    if re.match(r"^\d+[\.\s]", name):
        return True
    if any(name.startswith(k + "_") for k, _ in MOVIE_TOPIC_KEYS):
        return True
    # 含话术特征词或标点
    if re.search(r"[！!？?《》\[\]「」~～…]|精选|合集|连播|名场面|必看|好看|爽|炸|测测|直击|串烧|快上车|千万别|一次性|重温|回看", name):
        return True
    if len(name) > 22:
        return True
    return False


def topic_canonical(name):
    """把话术式节目名归并到题材轮播名。

    话术式特征：含标点、问号感叹号、书名号方括号、"精选/合集/连播/名场面"等。
    归并目标按题材判定，保证同一题材只有一个轮播条目。
    """
    # 已是规范轮播名则原样返回
    for k, v in MOVIE_TOPIC_KEYS:
        if name == v:
            return name
    # 明显不是话术式（纯台名，如 CHC动作电影、1905电影网）
    if not re.search(r"[！!？?《》\[\]「」~～…、，,。]|精选|合集|连播|名场面|必看|好看|爽|炸|测测|直击|一集|串烧|快上车|千万别", name):
        return name
    # 按题材归并
    order = [
        ("武侠", "经典武侠电影轮播"), ("武打", "经典武侠电影轮播"),
        ("DJ", "DJ 舞曲轮播"), ("舞曲", "DJ 舞曲轮播"),
        ("动画", "动画电影轮播"), ("动漫", "动画电影轮播"), ("哆啦A梦", "动画电影轮播"),
        ("喜剧", "喜剧电影轮播"), ("综艺", "综艺轮播"),
        ("恐怖", "恐怖电影轮播"), ("惊悚", "恐怖电影轮播"), ("笔仙", "恐怖电影轮播"),
        ("悬疑", "悬疑电影轮播"), ("探案", "悬疑电影轮播"), ("推理", "悬疑电影轮播"),
        ("烧脑", "悬疑电影轮播"),
        ("科幻", "科幻电影轮播"), ("诺兰", "科幻电影轮播"), ("超级英雄", "科幻电影轮播"),
        ("怪兽", "科幻电影轮播"), ("哥斯拉", "科幻电影轮播"),
        ("犯罪", "犯罪电影轮播"), ("扫毒", "犯罪电影轮播"), ("复仇", "犯罪电影轮播"),
        ("动作", "动作电影轮播"), ("拳", "动作电影轮播"),
        ("爱情", "爱情电影轮播"), ("爱情", "爱情电影轮播"),
        ("体育", "体育电影轮播"), ("足球", "体育电影轮播"),
        ("战争", "战争电影轮播"), ("军", "战争电影轮播"),
        ("贺岁", "贺岁电影轮播"), ("春节", "贺岁电影轮播"),
        ("喜剧", "喜剧电影轮播"),
        ("纪录片", "纪录轮播"), ("奇幻", "奇幻电影轮播"), ("神魔", "奇幻电影轮播"),
        ("古装", "古装电影轮播"), ("西游", "古装电影轮播"), ("封神", "古装电影轮播"),
        ("武侠", "经典武侠电影轮播"),
        ("喜剧", "喜剧电影轮播"), ("合家欢", "喜剧电影轮播"),
        ("电影", "电影轮播"), ("影视", "影视轮播"), ("片", "电影轮播"),
    ]
    for k, v in order:
        if k in name:
            return v
    return "电影轮播"


def should_keep_local(name):
    """地方台是否保留：省内 + 热门地区 + 高热度类型。"""
    if any(k in name for k in LOCAL_JUNK_KW):
        return False
    # 湖北省内一律保留
    if any(p in name for p in HUBEI_PROV):
        return True
    # 热门地区
    if any(p in name for p in HOT_REGIONS):
        # 热门地区保留主要类型台
        if any(t in name for t in LOCAL_HOT_TYPES):
            return True
        # 地区名 + 频道/台 也保留
        if any(k in name for k in ["频道", "电视台", "台"]):
            return True
        return False
    # 省级台（XX卫视 已在卫视组，这里只兜底地方属性）
    if any(p in name for p in PROVINCES_LOCAL):
        return any(t in name for t in LOCAL_HOT_TYPES) or any(
            k in name for k in ["频道", "电视台"])
    return False


PROVINCES_LOCAL = ["北京", "上海", "天津", "重庆", "河北", "山西", "辽宁", "吉林",
                   "黑龙江", "江苏", "浙江", "安徽", "福建", "江西", "山东", "河南",
                   "湖北", "湖南", "广东", "广西", "海南", "四川", "贵州", "云南",
                   "西藏", "陕西", "甘肃", "青海", "宁夏", "新疆", "内蒙古"]


def is_authoritative_news(name):
    """新闻组是否保留：热门且权威。"""
    if not name:
        return False
    n = name.strip()
    low = n.lower()
    # ① 国家级
    for w in NEWS_NATIONAL:
        if w.lower() in low:
            return True
    # ② 港澳台权威
    for w in NEWS_HKMO:
        if w in n:
            return True
    # ③ 国际主流
    for w in NEWS_INTL:
        if w.lower() in low:
            return True
    # ④ 省会 / 一线城市新闻台
    for c in NEWS_CITIES:
        if c in n:
            return True
    # ⑤ 兜底剔除明显冷门（县级、兵团等）
    for w in NEWS_COLD:
        if w in n:
            return False
    return False


# ═══════════════════════════════════════════════════════════════════
# 七、港澳台：剧集/电影类归影视；同台多写法归并
# ═══════════════════════════════════════════════════════════════════

# 港澳台常见的电视剧/电影名（上游把剧名当频道名），应归影视组
HKMO_SHOW_KW = [
    "使徒行者", "倚天屠龙记", "封神榜", "寻秦记", "鹿鼎记", "西游记", "天龙八部",
    "射雕英雄传", "神雕侠侣", "笑傲江湖", "碧血剑", "雪山飞狐", "书剑恩仇录",
    "大时代", "创世纪", "妙手仁心", "洗冤录", "陀枪师姐", "刑事侦缉档案",
    "法政先锋", "金枝欲孽", "扫黄先锋", "冲上云霄", "溏心风暴", "义不容情",
    "香港经典", "香港喜剧", "香港动作", "香港电影", "港台剧",
    # 港澳台剧名（上游把剧名当频道名），归影视组
    "楚汉骄雄", "大唐双龙传", "笑看风云", "谈判专家", "鉴证实录",
    "特种兵之火凤凰", "大爱电视", "楚汉", "欧阳出品",
]

# 港澳台归并键修正（同一台多写法）
HKMO_KEY_FIX = {
    "TVBS亚洲": "TVBS亚洲台", "TVBS亚洲台": "TVBS亚洲台", "TVBS-Asia": "TVBS亚洲台",
    "CGNTV中文": "CGTN中文台", "CGTN中文": "CGTN中文台",
    "亚洲电视网中东": "亚洲电视网", "亚洲电视网": "亚洲电视网",
    "Zee动作台": "Zee动作台", "Zee卡纳达台": "Zee卡纳达台",
    "中视": "中视", "中视新闻": "中视新闻",
    "三立新闻": "三立新闻台", "三立新闻台": "三立新闻台",
    "东森财经新闻": "东森财经新闻台", "东森财经新闻台": "东森财经新闻台",
    "东方卫视": "东方卫视",
}


# ═══════════════════════════════════════════════════════════════════
# 八、话术式节目名识别（上游把单集/轮播节目名当频道名）
#    这些条目不是电视台频道，应剔除或归并到同IP的主台
# ═══════════════════════════════════════════════════════════════════

# 少儿/动画组的单集节目名（含「」括注、竖线后缀、明显的话术句）
SHOW_NAME_PATTERNS = [
    r"「[^」]*」",          # 七龙珠「动漫」、航海王「动漫」
    r"\|[^-]{1,8}$",        # 名侦探柯南|傍晚猴
    r"^新?七龙珠[,，]",     # 新七龙珠，武林大会
    r"^厨神小当家", r"^国语版柯南", r"^城市猎人动漫版", r"^小排球",
    r"^希望能用动画", r"^真真假假", r"^瑞克与莫蒂", r"^经典动漫假面骑士",
    r"^豆瓣", r"^高达动画元祖", r"^地表最强", r"^灌篮高手",
    r"\d+集", r"^第\d+集",
]
SHOW_NAME_RE = re.compile("|".join(SHOW_NAME_PATTERNS))

# 影视组的题材倒装名（"电影刘德华" vs "刘德华电影"）
FILM_INVERT_RE = re.compile(r"^电影(.+)$")


def is_show_name(name):
    """是否为话术式节目名（而非电视台频道）。"""
    if not name:
        return False
    return bool(SHOW_NAME_RE.search(name))


def canonical_film_name(name):
    """影视题材名归一：'电影刘德华' → '刘德华电影'，'电影动作电影' → '动作电影'。"""
    if not name:
        return name
    m = FILM_INVERT_RE.match(name)
    if m:
        rest = m.group(1)
        if rest.endswith("电影"):
            return rest
        if rest in ("轮播", "频道"):
            return "电影轮播"
        return rest + "电影"
    return name
