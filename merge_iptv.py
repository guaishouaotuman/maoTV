#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
IPTV 源聚合器：拉取多个 m3u 源 -> 按频道名去重分组 -> 并发测活 -> 输出合并 m3u + 报告。

用法:
    python merge_iptv.py
    python merge_iptv.py --config sources.json --out output/iptv.m3u --workers 40 --timeout 8

设计要点:
    - 同一频道名在多个源中的 URL 会合并为「多源频道」，HTV/TiviMate 可自动换源。
    - 测活采用 HTTP GET 流式读取前若干字节，兼容 m3u8 / ts / flv 直播流。
    - 测活失败仅剔除该条 URL，不影响同名频道的其他源。
    - 无第三方依赖，仅用标准库，Python 3.8+ 可运行。
"""

import argparse

try:
    # 频道规则库（台名归一化 / 分组归类 / 归并键），缺失时降级不影响主流程
    from repo_channel_rules import (
        normalize_display_v2, has_cjk as _rc_has_cjk,
        translate_movie_en as _rc_translate_movie_en,
        is_film_roundup as _rc_is_film_roundup,
        is_topic_roundup as _rc_is_topic_roundup,
        topic_canonical as _rc_topic_canonical,
        should_keep_local as _rc_should_keep_local,
        is_authoritative_news as _rc_is_authoritative_news,
        HKMO_SHOW_KW as _RC_HKMO_SHOW_KW,
        EXCLUDE_NAMES as _RC_EXCLUDE_NAMES,
        is_show_name as _rc_is_show_name,
        canonical_film_name as _rc_canonical_film,
        ALIAS_KEY_FIX as _RC_ALIAS,
        DISPLAY_CANON as _RC_DISPLAY,
    )
    _HAVE_RULES = True
except Exception:      # pragma: no cover
    _HAVE_RULES = False
import concurrent.futures
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone, timedelta
from urllib.parse import urlparse

CST = timezone(timedelta(hours=8))

# 输出分组顺序：精简为 8 个大众化分组（与电视家/TiviMate/FongMi 常见分类一致）
# 央视→卫视→地方→港澳台→国际→新闻→少儿→影视
# 合并规则：纪录片/音乐/专题/体育/4K 并入「影视」，教育并入「少儿」，
#          未识别的零散台按内容兜底到「国际/地方/影视」，不再单设「其他」。
# 分组顺序：国际组放到最后（用户偏好），其余按观看习惯排列
CATEGORY_ORDER = ["央视", "卫视", "地方", "港澳台", "新闻", "少儿", "游戏", "影视", "国际"]

# 港澳台识别：地区名 + 港台常见台标 + 经典港剧名（这些剧只在港台组出现）
HKMO_KW = ["香港", "澳门", "台湾", "港澳", "凤凰", "TVB", "翡翠", "明珠", "东森",
           "民视", "纬来", "靖天", "龙华", "美亚", "三立", "华视", "八大", "中视",
           "台视", "公视", "ViuTV", "HOY", "RTHK", "港台", "Now", "有線", "有线电视",
           "亚洲电视", "亚视", "TVBS", "中天", "年代", "壹电视", "大爱电视", "慈济",
           "台湾Plus", "Taiwan Plus", "新唐人亚太"]
# 经典港剧/台剧名（归入港澳台影视，避免落在"其他"）
HKMO_DRAMA = ["使徒行者", "金枝欲孽", "陀枪师姐", "鉴证实录", "法政先锋", "洗冤录",
              "刑事侦缉档案", "创世纪", "笑看风云", "谈判专家", "扫黄先锋", "妙手仁心",
              "倚天屠龙记", "射雕英雄传", "神雕侠侣", "笑傲江湖", "鹿鼎记", "封神榜",
              "寻秦记", "大唐双龙传", "大时代", "楚汉骄雄", "铁探", "使徒"]

# 国际/海外台：境外媒体与多语种频道
INTL_KW = ["CGTN", "CGNT", "DW", "美国之音", "VOA", "新唐人", "明慧", "法轮",
           "ASTRO", "新加坡", "马来西亚", "Momo", "KPop", "Love Nature", "National Geographic",
           "Discover", "BBC", "CNN", "NHK", "FOX", "CNBC", "Bloomberg", "France24", "Arirang",
           "中国旅游", "环球电视", "亚洲武侠", "天映", "佳艺", "Sundance", "Setanta",
           "RT ", "RT Arabic", "RT DE", "RT Español", "RT Français", "CNA", "meWATCH",
           "LLBN", "ABN ", "Wild Earth", "金砖国家"]
# 教育/少儿启蒙
EDU_KW = ["CETV", "中国教育", "科教", "教育", "育儿", "宝宝", "婴幼儿", "BabyFirst",
          "Genius", "亲子", "启蒙"]
# 专题垂类：购物/旅游/宗教/戏曲/宠物/汽车等
TOPIC_KW = ["购物", "商城", "ET Mall", "电视购物", "旅游", "文旅", "美丽人生", "宠物", "Pet Club",
            "钓鱼", "四海钓鱼", "车迷", "数码时代", "梨园", "秦腔", "戏曲", "好消息", "信大",
            "天使电视", "无上师", "Supreme Master", "Peace TV", "God Stands", "大爱", "慈济",
            "法政", "使徒行者"]

# 默认排除的低价值/点播类分组关键词（可用 sources.json 或命令行覆盖）
# 新增垂类关键词（用户 2026-11-30 要求：影视/游戏/儿童/动画片独立呈现）
GAME_KW = ["游戏", "电竞", "Game", "game", "Gaming", "竞技", "电竞风云",
           "游戏风云", "哒啵电竞", "爱电竞", "游戏竞技", "电子竞技"]
ANIME_KW = ["动画", "动漫", "卡通", "动画片", "Anime", "anime", "Cartoon",
            "卡酷动画", "动漫秀场", "新动漫", "爱动漫", "龙华卡通", "CN卡通",
            "优漫卡通", "炫动卡通", "金鹰卡通", "IPTV少儿动画", "IPTV少儿"]

# 网上轮播影视白名单（用户 2026-11-30 明确：影视组只收网上轮播的影视/院线频道，
# 不要地方台影视频道）。命中即视为轮播型影视。
ON_DEMAND_MOVIE_KW = [
    "电影", "影视", "剧场", "影院", "院线", "影迷", "影剧", "Movies", "Movie",
    "MOVIE", "Cinema", "CINEMA", "CHC", "轮播", "重温", "热播", "欢喜剧场",
    "淘电影", "每日影院", "光影", "喜剧影院", "家庭影院", "动作影院", "精选",
    "经典电影", "CHC动作电影", "CHC家庭影院", "CHC影迷电影", "CHC高清电影",
    "4K电影", "CAT电影", "CBN幸福剧场", "新TV超级电影", "NEWTV超级电影",
    "NEWTV古装剧场", "NEWTV欢乐剧场", "NEWTV家庭剧场", "NEWTV海外剧场",
    "NEWTV明星大片", "NEWTV惊悚悬疑", "NEWTV精品大剧", "NEWTV军旅剧场",
    "NEWTV动作电影", "黑莓电影", "影迷电影", "影迷纪实", "IPTV经典电影",
    "IPTV热播剧场", "都市剧场", "欢笑剧场", "淘剧场", "淘娱乐", "欢乐剧场",
    "幸福剧场", "古装剧场", "城市剧场", "武侠剧场", "军旅剧场", "动画",
    "戏曲", "梨园", "秦腔", "综艺", "Movies",
]

# 地方台影视频道排除：名称同时含「地名 + 影视/电影/剧场/电视」的一律不进影视组。
LOCAL_PREFIX = [
    "北京", "上海", "天津", "重庆", "河北", "山西", "辽宁", "吉林", "黑龙江",
    "江苏", "浙江", "安徽", "福建", "江西", "山东", "河南", "湖北", "湖南",
    "广东", "广西", "海南", "四川", "贵州", "云南", "陕西", "甘肃", "青海",
    "宁夏", "新疆", "西藏", "内蒙古", "沈阳", "大连", "青岛", "哈尔滨",
    "长春", "石家庄", "太原", "济南", "郑州", "合肥", "福州", "南昌", "杭州",
    "南京", "苏州", "无锡", "宁波", "温州", "广州", "深圳", "东莞", "佛山",
    "珠海", "中山", "惠州", "汕头", "湛江", "南宁", "桂林", "海口", "三亚",
    "成都", "绵阳", "贵阳", "昆明", "西安", "宝鸡", "兰州", "银川", "西宁",
    "乌鲁木齐", "呼和浩特", "十堰", "襄阳", "宜昌", "荆州", "荆门", "孝感",
    "黄冈", "咸宁", "随州", "恩施", "鄂州", "东阳", "金华", "绍兴", "台州",
    "嘉兴", "湖州", "丽水", "衢州", "义乌", "铜陵", "安庆", "遵义", "宜宾",
    "泸州", "南充", "乐山", "德阳", "曲靖", "玉溪", "咸阳", "天水", "酒泉",
    "庆阳", "平凉", "临夏", "固原", "中卫", "石嘴山", "乌海", "呼伦贝尔",
    "巴彦淖尔", "通辽", "赤峰", "兴安", "锡林郭勒", "阿拉善", "江阴",
]
LOCAL_MOVIE_KW = ["影视", "电影", "剧场", "电视"]

# 英文/拼音地名 + 电影/影视的地方台（如 Harbin Movie Channel、Jiangsu Movie
# Channel、东方影视、上虞文化影院），同样不进影视组。
EN_LOCAL_MOVIE_RE = re.compile(
    r"(harbin|jiangsu|jiangxi|shandong|henan|hebei|hubei|hunan|sichuan|guangdong|"
    r"beijing|shanghai|chongqing|shenyang|dalian|xian[a]?|chengdu|wuhan|nanjing|"
    r"hangzhou|guangzhou|shenzhen|taizhou|nantong|changzhou|wuxi|ningbo|dongguan|"
    r"foshan|zhuhai|zhongshan|huizhou|shantou|zhanjiang|nanning|liuzhou|kunming|"
    r"changsha|zhengzhou|jinan|xiamen|ningde|quzhou|dongying|weifang|yantai|"
    r"jilin|heilongjiang|shanxi|anhui|fujian|gansu|yunnan|guizhou|guangxi|"
    r"ningxia|xinjiang|tibet|neimenggu|qinghai|hongkong|macau|taiwan|"
    r"jilin|changchun|shijiazhuang|taiyuan|hefei|fuzhou|nanchang|kunming|"
    r"guiyang|nanning|lhasa|urumqi|yinchuan|xining|harbin2).*?"
    r"(movie|cinema|film|影视|电影|综艺|经济|频道)", re.I)
# 中文地名后缀（如「上虞文化影院」「句容影院」「东方影视」里的地名不易穷举，
# 用「地名 + 影视类后缀且不含轮播关键词」兜底排除。
LOCAL_SUFFIX_ONLY_RE = re.compile(
    r"(影院|影视|电影频道|电影台|剧场)$")

# 强轮播标识：命中即认定为全国性/省级轮播影视频道，不受「地名+后缀」排除影响。
STRONG_ONDEMAND_KW = [
    "Cinemax", "Pluto TV", "Rakuten TV", "MovieSphere", "ARTFLIX", "TVS Classic",
    "TVS Nostalgia", "TVS Western", "MyTime Movie", "Classic Movies Channel",
    "Star Movies", "Paramount Movie", "Hallmark Movies", "Great Movies",
    "OSN Movies", "B4U Movies", "Az Cinema", "Asianet Movies", "My Cinema",
    "Super Movies", "TVS Drive In", "Universal Cinema", "Sky Cinema",
    "CHC", "NewTV", "NEWTV", "newtv", "欢乐剧场", "欢喜剧场", "都市剧场", "淘剧场",
    "淘电影", "淘娱乐", "重温经典", "热播剧场", "影迷", "轮播", "院线", "CCTV-6",
    "CCTV-5+", "经典电影", "每日影院", "光影", "喜剧影院", "家庭影院", "动作影院",
    "超级电影", "超级综艺", "金牌综艺", "古装剧场", "军旅剧场", "家庭剧场",
    "惊悚悬疑", "明星大片", "欢乐剧场", "梨园", "戏曲", "CINEMA", "Cinema",
    "Movies", "iHOT爱院线", "4K电影", "幸福剧场", "动漫秀场",
]

# 国际台本机实测可播白名单（2026-11-30 Windows 本机逐条探测 40 条线路，26 条 OK）。
# 命中名单保留；名单外的国际台（Discovery 东南亚系列 / 新加坡 / 马来西亚 /
# LLBN / 天映电影等，实测超时或失败）剔除。
INTL_LOCAL_OK = [
    "CGTN", "CGTN Global Biz", "CGTN 中国国际电视台", "CGTN 全球财经",
    "CGTN法语", "CGTN纪录", "CGTN西语", "CGTN阿语",
    "ABN China", "ABN 中国频道", "CGNTV Chinese", "CGNTV 中文台",
    "Discovering China", "Love Nature", "VoA TV China", "美国之音中文电视",
    "meWATCH LIVE 1", "meWATCH 直播1台", "中国旅游频道",
    "广西国际", "浙江国际", "浙江国际频道",
    "新唐人电视", "金砖国家电视中文频道",
]

# 地方台热门城市白名单（用户 2026-11-30：只保留热门城市，冷门偏僻区域去掉）。
# 以省级卫视/省会/经济强市为主；湖北本地单独保留（用户是湖北联通宽带）。
HOT_LOCAL_CITIES = [
    "北京", "上海", "天津", "重庆", "深圳", "广州", "杭州", "南京", "苏州",
    "成都", "武汉", "西安", "长沙", "郑州", "青岛", "济南", "大连", "沈阳",
    "长春", "哈尔滨", "石家庄", "太原", "合肥", "福州", "厦门", "南昌",
    "昆明", "贵阳", "南宁", "兰州", "银川", "乌鲁木齐", "呼和浩特", "海口",
    "三亚", "东莞", "佛山", "珠海", "中山", "惠州", "宁波", "温州", "无锡",
    "常州", "徐州", "南通", "扬州", "镇江", "泰州", "盐城", "淮安", "连云港",
    "金华", "绍兴", "台州", "嘉兴", "湖州", "丽水", "衢州", "舟山",
    "泉州", "漳州", "莆田", "龙岩", "三明", "南平", "临沂", "潍坊", "淄博",
    "烟台", "威海", "日照", "济宁", "泰安", "洛阳", "开封", "南阳", "许昌",
    "襄阳", "宜昌", "荆州", "荆门", "孝感", "黄冈", "咸宁", "随州", "恩施",
    "鄂州", "十堰", "黄石", "荆州", "丹江口", "仙桃", "潜江", "天门", "神农架",
    "绵阳", "宜宾", "泸州", "南充", "乐山", "德阳", "遵义", "曲靖", "玉溪",
    "咸阳", "宝鸡", "天水", "桂林", "柳州", "北海", "三亚",
]
# 地方台热门台类型关键词：综合/新闻/影视/财经等主流台一律保留（不限城市），
# 避免把「江苏卫视级」的地市主流台误删。
HOT_LOCAL_TYPE_KW = [
    "综合", "新闻", "影视", "电影", "剧院", "剧场", "财经", "经视", "都市",
    "生活", "公共", "科教", "教育", "民生", "文艺", "文体", "娱乐", "经济",
    "一套", "二套", "三套", "卫视", "台", "TV", "SCTV", "CHC",
]

# 本机实测可播的「地方/境外英文名」频道白名单（2026-11-30 Windows 本机探测
# 94 条候选，29 条 OK）。仅这些保留，其余英文台（TVP 波兰台 / God Stands /
# FTV 台湾 / Bloomberg Asia / QTV / Dunhuang 等）本机打不开，剔除。
LOCAL_FOREIGN_OK = [
    "Ando TV", "Anhui TV", "Beautiful Life TV", "Bread TV", "CreaTV Channel 15",
    "DAAI TV", "Dali TV", "Guangzhou TV", "Hebei TV", "Hunan TV", "Kangba TV",
    "LLBN TV Chinese", "LLBN 中文台", "Lotus TV", "NTD TV", "NTD TV West",
    "Nei Monggol TV", "Peace TV Chinese", "Peace TV 中文台", "Pet Club TV",
    "QTV-2", "QTV-5", "Siping TV", "TV BRICS Chinese", "TV2 (Malaysia)",
    "Taiwan Indigenous TV", "WXTV", "Xinjiang TV 8", "Xizang TV Tibetan",
]

# 境外/港澳轮播频道前缀（BRTV 北京卫视系、NewTV 境外轮播等）。
# 这些台既不是地方台，也不属于国内影视轮播，归入「港澳台」更合适。
HKMO_ROUNDUPIN_KW = [
    "BRTV", "NewTV", "NEWTV", "newtv", "星空卫视", "寰宇", "靖天", "纬来",
    "东森", "龙华", "天映", "Channel V", "TVBS", "ViuTV", "Now TV", "HOY",
    "RTL", "MOMO", "Astro", "Anmol", "Asianet", "B4U", "AZ Cinema", "CTB",
    "Zee", "Colors", "Star TV", "Sun TV", "Tara", "WION", "KBS", "SBS",
    "MBC", "Arirang", "iQIYI", "CGNTV",
]

# 轮播影视频道的强正样本标识：命中即认为是「网上轮播」频道，应进影视组。
# 注意「影迷」这类词在点播话术里也常见（如「电影解说」「XX说电影」），
# 所以正样本必须用更精确的组合，不能单看「影迷」二字。
ROUNDUPIN_STRONG_KW = [
    "CHC", "NewTV", "NEWTV", "newtv", "Cinemax", "Pluto TV", "Rakuten TV",
    "MovieSphere", "MyTime Movie", "TVS Classic", "TVS Nostalgia", "TVS Western",
    "TVS Drive In", "ARTFLIX", "Classic Movies Channel", "Star Movies",
    "Sony Movies", "Star Cinema", "Star Maa", "Star Utsav", "Paramount Movie",
    "HBO", "Cinema City", "Fox Movies", "Hallmark Movies", "Great Movies",
    "Movie Max", "True Movies", "Premier Movies", "OSN Movies", "MBC Movies",
    "Cinemax", "Eros", "Hoichoi", "Shemaroo", "B4U Movies", "Az Cinema",
    "Zee Cinema", "Colors Cineplex", "Star Vijay", "Puthu TV", "Sun TV",
    "iMovies", "Vijay TV", "Asianet Movies", "NXT", "Mango", "iDream",
    "MY Movies", "Cinema 24", "Movie One", "Movies Now", "K Movies",
    "Star Plus", "Moviebox", "My Cinema", "Super Movies", "S Movies",
    "Dust TV", "MovieSphere", "FilmBox", "SABC", "DStv", "M-Net",
    "Universal Cinema", "Sky Cinema", "Sky Movies", "Premier Sports",
]

# 点播解说类负样本：这类是「一条一个视频」的点播话术，不是轮播频道。
# 「电影_XX」「XX说电影」「XX影厅」「XX讲电影」等一律排除。
VOD_NARRATION_RE = re.compile(
    r"(说电影|讲电影|聊电影|侃电影|评电影|影厅|"
    r"电影_[^_\s]{1,10}$|^电影_|^\[[^\]]{0,30}\]|来一起看|一起来看|"
    r"解说|一条|看完|值得看|不亏|YY|虎牙)", re.I)

DEFAULT_EXCLUDE = ["春晚", "历年春晚", "点播电影", "电视剧频道", "虎牙影视",
                   "斗鱼影视", "电影频道", "更新时间", "测试"]

# 地方台识别关键词
PROVINCES = [
    "北京", "天津", "上海", "重庆", "河北", "山西", "辽宁", "吉林", "黑龙江",
    "江苏", "浙江", "安徽", "福建", "江西", "山东", "河南", "湖北", "湖南",
    "广东", "广西", "海南", "四川", "贵州", "云南", "陕西", "甘肃", "青海",
    "宁夏", "新疆", "西藏", "内蒙古", "香港", "澳门", "台湾",
]
# 常见县级市/地区台名（不含省名但确属地方台，用于兜底归类）
CITY_KW = [
    "九台", "双辽", "敦化", "柳河", "桦甸", "汪清", "白山", "磐石", "通化", "靖宇",
    "龙井", "珲春", "安图", "和龙", "图们", "四平", "白城", "大安", "洮南", "扶余",
    "东丰", "昌图", "开原", "铁岭", "朝阳", "凌源", "北票", "兴城", "葫芦岛", "营口",
    "大石桥", "盖州", "瓦房店", "庄河", "海城", "台山", "开平", "鹤山", "恩平",
    "潮州", "青岛", "宜昌", "兰州", "南国都市", "梅河口", "辽源", "松原", "白城",
    "苏州", "无锡", "常州", "南京", "杭州", "宁波", "温州", "合肥", "芜湖", "福州",
    "厦门", "泉州", "南昌", "赣州", "长沙", "株洲", "湘潭", "武汉", "襄阳", "郑州",
    "洛阳", "济南", "烟台", "潍坊", "淄博", "太原", "大同", "西安", "宝鸡", "成都",
    "绵阳", "重庆", "昆明", "曲靖", "贵阳", "遵义", "南宁", "桂林", "海口", "三亚",
    # 湖北地市（十堰优先，其余按热度）
    "十堰", "黄石", "荆州", "荆门", "孝感", "黄冈", "咸宁", "随州", "恩施", "鄂州", "神农架",
]

# ---------------------------------------------------------------------------
# 工具函数
# ---------------------------------------------------------------------------

def log(msg):
    print("[%s] %s" % (datetime.now(CST).strftime("%H:%M:%S"), msg), flush=True)


def http_get(url, timeout=15, max_bytes=2 * 1024 * 1024, headers=None):
    """GET 取回内容（最多 max_bytes 字节），返回 (状态码, bytes)。

    支持本地文件：url 以 file:// 开头或为绝对路径时直接读盘，
    便于本地端用已下载的源文件快速重生成，不必每次走网络。
    """
    if url.startswith("file://"):
        url = url[7:]
    # 绝对路径（POSIX 或 Windows 盘符）且文件存在时直接读盘
    if (url.startswith("/") or re.match(r"^[A-Za-z]:[\\/]", url)) and os.path.exists(url):
        with open(url, "rb") as f:
            return 200, f.read(max_bytes)
    req_headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) IPTV-Aggregator/1.0",
        "Accept": "*/*",
    }
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read(max_bytes)
        return resp.status, data


def probe_stream(url, timeout=12, sample=512, retries=1):
    """
    测活：尝试建立连接并读取少量数据，返回 (alive: bool, note: str, latency: float秒)。
    latency 是从发起请求到读到首包数据的耗时，用于同频道多源排序（低时延优先）。
    兼容 m3u8 文本流和二进制 ts/flv 流；能读到任意数据即视为存活。

    抗误杀改进（境外测活国内源超时偏高）：
      - 失败后重试 retries 次（默认 1 次，共 2 次尝试），捞回瞬时抖动误杀。
      - 带 Range 请求失败后退回普通 GET，兼容不支持 Range 的流。
      - HTTP 429/503 视为限流，短暂重试而非判死。
    """
    last_note = "未知失败"
    attempts = retries + 1
    for attempt in range(attempts):
        for use_range in (True, False):
            t0 = time.time()
            try:
                headers = {"Range": "bytes=0-%d" % (sample - 1)} if use_range else None
                status, data = http_get(url, timeout=timeout, max_bytes=sample,
                                        headers=headers)
                latency = time.time() - t0
                if status >= 400:
                    last_note = "HTTP %d" % status
                    if status in (429, 500, 502, 503, 504):
                        continue
                    break
                if not data:
                    last_note = "空响应"
                    continue
                head = data[:128].decode("utf-8", errors="ignore").lstrip("\ufeff \r\n")
                if head.startswith("#EXTM3U") or "#EXT-X-" in head:
                    return True, "m3u8", latency
                return True, "stream", latency
            except urllib.error.HTTPError as e:
                last_note = "HTTP %d" % e.code
                if e.code in (429, 500, 502, 503, 504):
                    continue
                break
            except urllib.error.URLError as e:
                last_note = str(getattr(e, "reason", e))[:40]
            except Exception as e:
                last_note = type(e).__name__ + ": " + str(e)[:30]
    return False, last_note, 999.0


# 画质评分：从 URL / 备注里识别分辨率与线路特征，分数越高画质越好。
# 用于同频道多源排序，让 4K/超高清线路排在最前。
def quality_score(url, note=""):
    s = ((url or "") + " " + (note or "")).lower()
    score = 0
    # 分辨率关键词（权重由高到低）
    if re.search(r"(4k|8k|uhd|2160p?|超高清)", s):
        score += 100
    elif re.search(r"(1080p?|fullhd|fhd|蓝光|高清|hd)", s):
        score += 60
    elif re.search(r"(720p?|hd)", s):
        score += 40
    elif re.search(r"(480p?|sd|标清)", s):
        score += 10
    # 线路特征加分
    if re.search(r"(4k|8k|uhd|2160)", s):
        score += 30
    if re.search(r"(主线路|主源|primary|main)", s):
        score += 8
    if re.search(r"(备用|backup|bak|备用线)", s):
        score -= 3
    # 大厂/稳定 CDN 域名: 首屏感知最好, 加权前置(芒果/百视通/央视/腾讯/爱奇艺/优酷/华数等)
    BIG = ("kwimgs", "mgtv.com", "mgtv", "bestv", "qpic", "iqiyipic", "ykimg",
           "cctvplus", "cctv.com", "youku", "sohu", "ifeng", "qq.com", "gtimg",
           "byteimg", "ixigua", "hdslb", "sinaimg", "163.com", "douyin",
           "ali-m-l.cztv", "cztvcloud")
    if any(b in s for b in BIG):
        score += 70
    # 慢源/不稳定源降权
    if re.search(r"(slowlive|freetv\.fun|vzan\.com)", s):
        score -= 25
    if "auth=testpub" in s:
        score -= 12
    return score


# 综合源评分：画质为主（权重高），时延为辅（越越快越靠前）。
def source_rank(quality, latency):
    # 综合感知: 画质为主(权重4) + 首包时延(0s->30, 3s->0, 权重5)为辅。
    # 低时延大厂 CDN 源能与高清源同台竞争前置, 提升首屏秒显感知。
    lat_bonus = max(0.0, 30.0 - latency * 10.0)
    return quality * 4 + lat_bonus * 5


# ---------------------------------------------------------------------------
# m3u 解析
# ---------------------------------------------------------------------------

ATTR_RE = re.compile(r'(\w[\w-]*)="([^"]*)"')

# 畸形 EXTINF 清洗：部分上游把 UA/属性残片塞进 tvg-name，形如
# 'like Gecko) Chrome/... group-title=General,Lotus TV (720p)'。这类残串会被
# ATTR_RE 误解析成多个 tvg-name，制造同名假频道，必须先剔除。
_BROKEN_ATTR_RE = re.compile(r'(group-title=|tvg-id=|tvg-name=|like Gecko|Chrome/|Safari/)', re.I)


def sanitize_name(name, display):
    """返回 (name, display)；剔除属性注入残串，取最末段干净台名。"""
    def clean(x):
        x = (x or "").strip()
        if not x:
            return ""
        if _BROKEN_ATTR_RE.search(x):
            parts = [p.strip() for p in re.split(r"[,]", x) if p.strip()]
            for p in reversed(parts):
                p = re.sub(r"\s*\([^)]*\)\s*$", "", p).strip()  # 去尾部 (720p) 之类的画质括号
                if p and not _BROKEN_ATTR_RE.search(p):
                    return p
            return ""
        return re.sub(r"\s*\([^)]*\)\s*$", "", x).strip() or x
    n = clean(name)
    d = clean(display)
    return n or d, d or n



def parse_m3u(text, source_name=""):
    """解析 m3u 文本，返回频道列表 [{'name','id','logo','group','url','source'}]。"""
    channels = []
    pending = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#EXTINF:"):
            info = line[len("#EXTINF:"):]
            attrs = dict(ATTR_RE.findall(info))
            # 逗号后面部分是显示名；畸形源把浏览器 UA 注入属性，需要从残串里取真实台名
            display = info.split(",", 1)[1].strip() if "," in info else ""
            name = attrs.get("tvg-name") or attrs.get("name") or display
            name, display = sanitize_name(name, display)
            # 过滤推广/非频道条目（如"支持作者""扫码关注"），避免混入频道列表
            JUNK = ("支持作者", "扫码", "关注公众", "加群", "广告", "赞助", "投稿", "联系方式")
            if any(k in (name + display) for k in JUNK):
                pending = None
                continue
            pending = {
                "name": name or "未命名",
                "display": display or name or "未命名",
                "id": attrs.get("tvg-id", ""),
                "logo": attrs.get("tvg-logo", ""),
                "group": attrs.get("group-title", ""),
                "source": source_name,
            }
        elif line.startswith("#"):
            continue
        elif pending:
            if line.startswith("http://") or line.startswith("https://"):
                ch = dict(pending)
                ch["url"] = line
                channels.append(ch)
            pending = None
    return channels


def extract_epg_urls(text):
    """从 m3u 头部提取 x-tvg-url，支持多个逗号分隔的地址。"""
    head = text[:2048]
    m = re.search(r'x-tvg-url="([^"]+)"', head, re.I)
    if not m:
        return []
    return [u.strip() for u in m.group(1).split(",") if u.strip()]


def fetch_source(src, timeout=25):
    """拉取单个源，返回 (src配置, channels, err, epg_urls)。

    支持多地址回退：src["url"] 为主地址，src["urls"] 为备用地址列表。
    任一地址拉取成功即返回，避免 CDN/网络抖动导致整源丢失。
    """
    name = src.get("name", src["url"])
    urls = []
    if src.get("url"):
        urls.append(src["url"])
    for extra in src.get("urls") or []:
        if extra not in urls:
            urls.append(extra)
    last_err = None
    for url in urls:
        try:
            status, data = http_get(url, timeout=timeout, max_bytes=8 * 1024 * 1024)
            text = data.decode("utf-8", errors="replace")
            # 兼容 UTF-8 BOM
            text = text.lstrip("\ufeff")
            chans = parse_m3u(text, source_name=name)
            epgs = extract_epg_urls(text)
            if not chans and urls.index(url) < len(urls) - 1:
                last_err = "空内容"
                continue
            return src, chans, None, epgs
        except Exception as e:
            last_err = "%s: %s" % (type(e).__name__, str(e)[:80])
            continue
    return src, [], last_err or "未知错误", []


# ---------------------------------------------------------------------------
# 去重与测活
# ---------------------------------------------------------------------------

def _strip_quality(s):
    """去掉画质/状态后缀，让同名频道的不同清晰度线路合并到同一频道。
    注意保留 CCTV-8K / xxx卫视4K 这类作为频道名一部分的画质标识（紧跟连字符/中文后无空格）。"""
    # 1) 去掉整个括号内容（含画质词或 Not 24/7）
    s = re.sub(r"[\[【(（][^\])）]*?(4K|8K|UHD|2160P|1080P|720P|576I|480P|HD|SD|FHD|高清|标清|NOT\s*24/7)[^\])）]*?[\]】)）]",
               "", s, flags=re.I)
    # 2) 去掉被空格包围的独立画质词（如 "CCTV1 HD" -> "CCTV1"，"CCTV-1 HD" 的 HD）
    s = re.sub(r"\s+(4K|8K|UHD|2160P|1080P|720P|576I|480P|HD|SD|FHD|高清|标清)\b", "", s, flags=re.I)
    # 3) 去掉结尾的 HD/SD（无空格，如 CCTV1HD），但不动 4K/8K（可能是频道名一部分）
    s = re.sub(r"(HD|SD|FHD|高清|标清)$", "", s, flags=re.I)
    s = re.sub(r"\[Not\s*24/7\]", "", s, flags=re.I)
    return s.strip()


def normalize_name(s):
    """频道名归一化：去空白、去画质后缀、统一写法，用于去重键。
    这样 CCTV-1 / CCTV-1 (720p) / CCTV1 HD 会合并为同一频道的多个源。"""
    s = re.sub(r"\s+", "", s or "")
    s = _strip_quality(s)
    s = re.sub(r"\s+", "", s)
    # 统一 CCTV1 / CCTV-1、CCTV5+ / CCTV-5+ 这类写法
    s = re.sub(r"[-—_·]", "", s)
    return s.upper()


def clean_display(name, display):
    """源里有的 display 是更新时间戳/画质后缀，修正为干净频道名。"""
    d = (display or "").strip()
    if (not d or "更新时间" in d or re.search(r"\d{4}-\d{1,2}-\d{1,2}", d)
            or re.fullmatch(r"[\d\s:/.\-]+", d)):
        d = name or d
    # 去掉画质后缀，保留干净频道名（如 "CCTV-1 (720p)" -> "CCTV-1"）
    cleaned = _strip_quality(d).strip()
    return cleaned or d


def is_on_demand_movie(base):
    """判断是否为「网上轮播型影视」频道。

    规则（用户 2026-11-30）：
    1. 命中轮播型关键词（电影/影视/剧场/影院/院线/CHC/轮播/重温/热播 等）；
    2. 排除地方台影视频道（名称含地名 + 影视/电影/剧场/电视），例如
       「东阳影视生活」「南宁影视娱乐」「湖北影视」这类地市台不进影视组。
    """
    b = base or ""
    # 点播解说类（电影_XX / XX说电影 / 合集 / 解说 等）一律不进影视组
    if VOD_NARRATION_RE.search(b):
        return False
    # 强正样本（品牌化轮播台）直接判定为轮播影视，不受后缀规则影响
    if any(k in b for k in ROUNDUPIN_STRONG_KW):
        return True
    if not any(k in b for k in ON_DEMAND_MOVIE_KW):
        return False
    # 英文地名 + Movie/Cinema 的地方台
    if EN_LOCAL_MOVIE_RE.search(b):
        return False
    for pref in LOCAL_PREFIX:
        if pref in b and any(k in b for k in LOCAL_MOVIE_KW):
            return False
    # 只以「影院/电影频道/剧场」结尾、且不含强轮播标识的，多为地市自办台
    # （如「上虞文化影院」「句容影院」），同样排除；CHC/NewTV/欢乐/都市等
    # 全国性轮播频道带强标识，不受影响。
    if LOCAL_SUFFIX_ONLY_RE.search(b) and not any(k in b for k in STRONG_ONDEMAND_KW):
        return False
    return True


def is_intl_locally_ok(base):
    """国际台是否在本机实测可播（2026-11-30 逐条探测结果）。"""
    b = (base or "").strip()
    return any(k == b or k in b for k in INTL_LOCAL_OK)


def is_foreign_style(name):
    """判断是否为境外/英文风格台名（含拉丁字母且不含中文），用于本机实测白名单筛选。"""
    n = (name or "").strip()
    if not n:
        return False
    has_cn = any("\u4e00" <= c <= "\u9fff" for c in n)
    has_latin = re.search(r"[A-Za-z]", n) is not None
    return has_latin and not has_cn


def is_hot_local_channel(name):
    """地方台是否属于热门城市或主流类型台（用户 2026-11-30：去掉冷门偏僻区域）。"""
    n = (name or "").strip()
    if not n:
        return False
    if any(c in n for c in HOT_LOCAL_CITIES):
        return True
    if any(k in n for k in HOT_LOCAL_TYPE_KW):
        return True
    return False


def classify_channel(name, display, groups):
    """
    精简为 8 个大众化分组：央视→卫视→地方→港澳台→国际→新闻→少儿→影视。
    合并规则：纪录片/音乐/专题/体育/4K 并入「影视」，教育并入「少儿」，
    零散台按内容兜底（国际/地方/影视），不再单设「其他」。
    """
    # 用频道名+显示名判定（源分组 group-title 常是 emoji 乱标签，仅作弱参考）
    base = (name or "") + " " + (display or "")
    low = base.lower()
    gtext = " ".join(list(groups) if groups else [])

    # 港澳台优先：地区名/台标/经典港台剧（凤凰卫视等不该进卫视组）
    if (any(k in base for k in HKMO_KW) or any(k in base for k in HKMO_DRAMA)
            or "卫视" in gtext and any(k in base for k in ["凤凰", "香港", "台湾"])):
        return "港澳台"

    # 境外轮播台（BRTV/星空卫视/靖天/东森等）归港澳台，不落地方/影视
    if any(k in base for k in HKMO_ROUNDUPIN_KW):
        return "港澳台"

    # 央视只看频道名/显示名，避免源分组「央视频道」把卫视误判进来
    if "卫视" not in (name or "") and re.search(
            r"(cctv|央视|中央电视台|中央)", base, re.I):
        return "央视"

    if "卫视" in base or "卫星" in base:
        return "卫视"

    # 湖北地市台优先归地方（即使带"新闻"字样，如"十堰新闻""武汉一台新闻综合"）
    # 这样十堰/湖北本地台归地方组并排在前面，而不是被"新闻"关键词抢走
    HUBEI_LOCAL = ["十堰", "茅箭", "张湾", "郧阳", "郧县", "丹江口", "武汉", "襄阳",
                   "宜昌", "荆州", "黄冈", "孝感", "荆门", "黄石", "咸宁", "随州",
                   "恩施", "鄂州", "神农架", "江夏", "江岸", "汉口", "武昌", "汉阳",
                   "仙桃", "潜江", "天门", "应城", "孝昌", "大悟", "云梦", "沙洋",
                   "钟祥", "京山", "监利", "洪湖", "石首", "公安", "江陵", "松滋",
                   "枝江", "宜都", "当阳", "夷陵", "长阳", "五峰", "兴山", "秭归",
                   "建始", "恩施土家族", "利川", "郧西", "竹山", "竹溪", "房县",
                   "丹江口", "老河口", "宜城", "南漳", "谷城", "保康", "枣阳",
                   "广水", "曾都", "团风", "红安", "麻城", "罗田", "英山", "浠水",
                   "蕲春", "武穴", "黄梅", "通城", "崇阳", "通山", "赤壁", "嘉鱼",
                   "大悟", "云梦", "应城", "汉川"]
    if any(k in base for k in HUBEI_LOCAL) and "卫视" not in base:
        return "地方"

    # 新闻（放在地方/影视之前，避免「北京新闻」被当地方台）
    if any(k in base for k in ["新闻", "资讯"]) or "news" in low:
        return "新闻"

    # 游戏独立分组：游戏/电竞频道不再混入影视兜底
    if any(k in base for k in GAME_KW):
        return "游戏"

    # 少儿（含动画/动漫/卡通，用户 2026-11-30 要求少儿与动画合并为一组）
    if any(k in base for k in ANIME_KW) or any(k in base for k in ["少儿", "儿童", "青少",
                               "七龙珠", "柯南", "哆啦A梦", "喜羊羊", "猫和老鼠",
                               "宝可梦", "灌篮高手", "中华小当家", "小当家",
                               "海绵宝宝", "派大星", "小猪佩奇", "佩奇", "汪汪队",
                               "熊出没", "光头强", "大头儿子", "葫芦娃", "黑猫警长",
                               "天线宝宝", "花园宝宝", "巧虎", "宝宝巴士", "贝贝",
                               "蜡笔小新", "樱桃小丸子", "名侦探", "龙猫", "宫崎骏",
                               "迪士尼", "Disney", "Nick", "Cartoon", "BabyFirst",
                               "Genius", "儿童剧场", "动画剧场", "动漫剧场", "童画",
                               "儿歌", "宝宝", "亲子", "育儿", "启蒙"]) or any(
            k in base for k in EDU_KW):
        return "少儿"

    # 国际/海外频道（境外媒体、多语种）
    if (any(k in base for k in INTL_KW)
            or any(k in base for k in ["国际", "海外", "国家地理"])
            or any(k in low for k in ["bbc", "cnn", "nhk", "fox", "discovery", "voa"])):
        # 本机实测不可播的国际台直接剔除（Discovery 东南亚/新加坡/马来西亚/
        # LLBN/天映电影等），只保留实测可打开的热门国际台。
        if is_intl_locally_ok(base):
            return "国际"
        return "地方"

    # 影视组：只收网上轮播型影视频道（院线/剧场/电影轮播/综艺轮播等）。
    # 地方台影视频道（地名 + 影视/电影/剧场）一律不进影视组，避免上百个
    # 地市台把真正的轮播影视频道淹没。
    if is_on_demand_movie(base):
        return "影视"

    # 体育/纪录片/音乐等专题垂类：归入地方（保持可播，不丢频道）
    if (any(k in base for k in ["体育", "足球", "篮球", "赛事", "乒羽", "网球",
                                "斯诺克", "nba", "cba", "围棋", "垂钓", "斗地主",
                                "纪录", "纪实", "发现中国", "Love Nature",
                                "音乐", "KPop"])
            or any(k in low for k in ["sports", "football", "basketball", "music"])
            or any(k in base for k in TOPIC_KW)):
        return "地方"

    # 地方台：省份/城市关键词，或源分组本身标注为"地方"（覆盖县级市频道）
    if (any(p in base for p in PROVINCES) or any(p in base for p in CITY_KW)
            or "地方" in base or "城市" in base or "电视台" in base
            or "地方" in gtext):
        return "地方"

    # 兜底：未识别台归「地方」，保证不丢频道且不污染影视组
    return "地方"


def natural_key(s):
    """CCTV-2 排在 CCTV-10 前面，而不是按字典序。"""
    return tuple(int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s or ""))


# 央视频道：CCTV-1 综合必须排第一，其余按频道数字升序；数字频道之后是无数字的专业频道。
CCTV_NUM_RE = re.compile(r"CCTV\s*[-—]?\s*(\d+)", re.I)
CCTV_PROI = re.compile(r"中央一台|中央1台|CCTV-1|CCTV1\b", re.I)
# 无数字的央视频道里，按大众观看热度排序（综合/新闻/体育/电影等热门在前）
CCTV_NONUM_KW = ["综合", "新闻", "体育", "电影", "电视剧", "综艺", "财经", "纪录",
                  "科教", "少儿", "军事", "戏曲", "社会与法", "音乐", "国际", "健康",
                  "世界地理", "兵器科技", "怀旧剧场", "第一剧场", "风云"]

# 卫视人气热度顺序（按国内收视/口碑的大众认知排序），越靠前越热门
WEISHI_HOT = [
    "湖南卫视", "浙江卫视", "江苏卫视", "山东卫视", "广东卫视", "东方卫视",
    "北京卫视", "安徽卫视", "湖北卫视", "河南卫视", "四川卫视", "辽宁卫视",
    "天津卫视", "重庆卫视", "江西卫视", "河北卫视", "陕西卫视", "云南卫视",
    "贵州卫视", "广西卫视", "福建卫视", "东南卫视", "黑龙江卫视", "吉林卫视",
    "深圳卫视", "山西卫视", "内蒙古卫视", "新疆卫视", "西藏卫视", "海南卫视",
    "宁夏卫视", "青海卫视", "甘肃卫视", "厦门卫视", "海峡卫视", "农林卫视",
]

# 湖北地市排序（十堰已在地方分支最优先处理，这里列其余地市）
HUBEI_CITIES = ["武汉", "襄阳", "宜昌", "荆州", "黄冈", "孝感", "荆门", "黄石",
                "咸宁", "随州", "恩施", "鄂州", "神农架"]
# 地方台热门城市（湖北之外按人气/影响力排序）
LOCAL_HOT = ["北京", "上海", "广州", "深圳", "杭州", "南京", "成都", "重庆", "苏州",
             "天津", "武汉", "西安", "长沙", "郑州", "青岛", "宁波", "厦门", "济南",
             "大连", "沈阳", "哈尔滨", "福州", "合肥", "昆明", "无锡", "温州"]

# 其他分组里的热门频道关键词（用于组内热度优先）
HOT_KW = ["新闻", "综合", "体育", "电影", "电视剧", "综艺", "财经"]


def channel_sort_key(display, name, category):
    """按观看习惯返回组内排序键：央视按频道号(CCTV-1第一)、卫视按人气、其余按热度+数字。"""
    d = display or name or ""
    n = name or ""

    if category == "央视":
        m = CCTV_NUM_RE.search(d) or CCTV_NUM_RE.search(n)
        num = int(m.group(1)) if m else None
        # 显式"中央一台/中央1台"或数字频道里的 1，强制第一
        if (num == 1) or re.search(r"中央一台|中央1台", d):
            return (0, 0, natural_key(d))
        if m:
            # 数字频道：按频道号升序（2..N）；后缀(如 4 亚洲/欧洲)用自然序
            return (1, num, natural_key(d))
        # 无数字的专业频道：先按热门关键词热度，再自然序
        hot = next((i for i, k in enumerate(CCTV_NONUM_KW) if k in d), 99)
        return (2, hot, natural_key(d))

    if category == "卫视":
        # 精确/包含匹配人气榜
        for i, w in enumerate(WEISHI_HOT):
            if w in d or w in n:
                return (0, i, natural_key(d))
        return (1, 999, natural_key(d))

    if category == "地方":
        # 十堰地区最优先，其次湖北其他地市，再按热门城市，最后自然序
        base = d + " " + n
        if "十堰" in base or "茅箭" in base or "张湾" in base or "郧" in base or "丹江口" in base:
            return (0, 0, natural_key(d))
        for i, k in enumerate(HUBEI_CITIES):
            if k in base:
                return (1, i, natural_key(d))
        for i, k in enumerate(LOCAL_HOT):
            if k in base:
                return (2, i, natural_key(d))
        return (3, 999, natural_key(d))

    # 其余分组：热门关键词优先，其次自然序（数字频道自动按数字）
    hot = next((i for i, k in enumerate(HOT_KW) if k in d), 99)
    return (hot, natural_key(d))


# ---------------------------------------------------------------------------
# 源健康自愈
# ---------------------------------------------------------------------------

def cooldown_over(src, now):
    """冷却期已过则可以重新启用。"""
    until = src.get("disabled_until")
    if not until:
        return True
    try:
        return datetime.strptime(until, "%Y-%m-%d").date() <= now.date()
    except Exception:
        return True


def update_source_health(src, err, channel_count, now):
    """成功清零失败次数；连续失败 3 次自动停用 3 天后重试。"""
    if not err and channel_count >= 3:
        src["fail_count"] = 0
        src["last_ok"] = now.strftime("%Y-%m-%d")
        src["last_check"] = src["last_ok"]
        src["enabled"] = True
        src.pop("disabled_until", None)
        return True
    src["fail_count"] = int(src.get("fail_count", 0)) + 1
    src["last_check"] = now.strftime("%Y-%m-%d")
    if src["fail_count"] >= 3:
        src["enabled"] = False
        src["disabled_until"] = (now + timedelta(days=3)).strftime("%Y-%m-%d")
        src["fail_count"] = 0
        return False
    return True


def save_config(path, cfg):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
        f.write("\n")


def group_channels(all_channels, max_urls_per_channel, exclude_groups=None):
    """按归一化频道名分组，同频道保留多个源的 URL（去重 URL）。"""
    exclude_groups = exclude_groups or []
    groups = {}
    for ch in all_channels:
        # 过滤点播类分组（如春晚、电影），避免把点播内容当直播塞进低配电视
        if exclude_groups and any(kw in (ch.get("group") or "") for kw in exclude_groups):
            continue
        # 归并键优先用规范化显示名，保证同名频道只出现一个条目；
        # 无有效显示名时退回 name 归一化，杜绝同名台被拆成多条。
        disp_key = normalize_name(ch.get("display") or ch["name"])
        key = disp_key or normalize_name(ch["name"])
        if not key:
            continue
        g = groups.setdefault(key, {
            "name": ch["name"],
            "display": clean_display(ch["name"], ch.get("display")),
            "id": ch["id"],
            "logo": ch["logo"],
            "groups": [],
            "urls": [],
            "url_hints": {},   # url -> 原始画质线索(含4K/HD标记的频道名/组名)
        })
        # 补充元数据（用信息更全的那条）
        if ch.get("logo") and not g["logo"]:
            g["logo"] = ch["logo"]
        if ch.get("id") and not g["id"]:
            g["id"] = ch["id"]
        if ch.get("group") and ch["group"] not in g["groups"]:
            g["groups"].append(ch["group"])
        # 画质线索：原始 name + group 里若含 4K/HD/分辨率，作为该 URL 的质量提示
        hint = "%s %s %s" % (ch.get("name", ""), ch.get("display", ""), ch.get("group", ""))
        if ch["url"] not in g["urls"]:
            g["urls"].append(ch["url"])
            g["url_hints"][ch["url"]] = hint
        elif ch["url"] in g["url_hints"] and "4k" in hint.lower():
            g["url_hints"][ch["url"]] += " 4K"
    # 限制单频道 URL 数量，避免 m3u 过大拖慢低配电视
    for g in groups.values():
        g["urls"] = g["urls"][:max_urls_per_channel]
        g["category"] = classify_channel(g["name"], g["display"], g["groups"])
    # 地方台精简：剔除冷门偏僻地市台，只留热门城市 + 主流类型台（用户 2026-11-30）
    dropped_local = []
    for key in list(groups.keys()):
        g = groups[key]
        if g.get("category") != "地方":
            continue
        disp = g.get("display") or g.get("name", "")
        # 英文台名（含空格且非中文）只保留本机实测可播的白名单条目
        if is_foreign_style(disp) and disp not in LOCAL_FOREIGN_OK:
            dropped_local.append(disp)
            del groups[key]
            continue
        if not is_hot_local_channel(disp):
            dropped_local.append(disp)
            del groups[key]
    if dropped_local:
        log("地方台精简：剔除 %d 个冷门地市台" % len(dropped_local))
    return groups


def probe_all(groups, workers, timeout, enabled=True):
    """并发测活所有频道的所有 URL，就地标记 g['alive_urls']。"""
    tasks = []
    for key, g in groups.items():
        for url in g["urls"]:
            tasks.append((key, url))

    if not tasks:
        return

    if not enabled:
        for g in groups.values():
            g["alive_urls"] = list(g["urls"])
        return

    log("开始测活: %d 个 URL, 并发 %d, 超时 %ds" % (len(tasks), workers, timeout))
    results = {key: [] for key in groups}
    done = [0]

    def worker(item):
        key, url = item
        alive, note, latency = probe_stream(url, timeout=timeout)
        return key, url, alive, note, latency

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futures = [ex.submit(worker, t) for t in tasks]
        for fut in concurrent.futures.as_completed(futures):
            key, url, alive, note, latency = fut.result()
            done[0] += 1
            if done[0] % 200 == 0:
                log("测活进度 %d/%d" % (done[0], len(tasks)))
            if alive:
                results[key].append((url, note, latency))

    for key, g in groups.items():
        # 同频道多源按「画质 + 时延」综合评分排序：优质/低时延线路排最前
        # 画质同时看 URL 和该 URL 的原始频道名线索（含 4K/HD 标记）
        def rank(item):
            url, note, lat = item
            hint = g.get("url_hints", {}).get(url, "")
            q = max(quality_score(url, note), quality_score(url, hint))
            # 新增垂类（影视/游戏/动画片）要求高清起步：标清线路降权后置，
            # 基础频道（央视/卫视/地方/港澳台/新闻/少儿）完全不参与此降权。
            if g.get("category") in ("影视", "游戏"):
                if re.search(r"(480p?|sd|标清|576i)", (url + " " + note + " " + hint).lower()):
                    q -= 200
            return -source_rank(q, lat)
        ranked = sorted(results.get(key, []), key=rank)
        g["alive_urls"] = [u for u, _, _ in ranked]
        g["notes"] = {u: n for u, n, _ in ranked}
        g["latency"] = {u: round(lat, 3) for u, _, lat in ranked}


# ---------------------------------------------------------------------------
# 输出
# ---------------------------------------------------------------------------


# ==== 央视重名合并: 每个台一个频道, 多条线路挂在同一 EXTINF 下 ====
_CCTV_DISPLAY = {
    'CCTV-1':'CCTV-1 综合','CCTV-2':'CCTV-2 财经','CCTV-3':'CCTV-3 综艺',
    'CCTV-4':'CCTV-4 中文国际','CCTV-4-Asia':'CCTV-4 亚洲','CCTV-4-Europe':'CCTV-4 欧洲',
    'CCTV-4-America':'CCTV-4 美洲','CCTV-4K':'CCTV-4K 超高清',
    'CCTV-5':'CCTV-5 体育','CCTV-5+':'CCTV-5+ 体育赛事','CCTV-6':'CCTV-6 电影',
    'CCTV-7':'CCTV-7 国防军事','CCTV-8':'CCTV-8 电视剧','CCTV-8K':'CCTV-8K 超高清',
    'CCTV-9':'CCTV-9 纪录','CCTV-10':'CCTV-10 科教','CCTV-11':'CCTV-11 戏曲',
    'CCTV-12':'CCTV-12 社会与法','CCTV-13':'CCTV-13 新闻','CCTV-14':'CCTV-14 少儿',
    'CCTV-15':'CCTV-15 音乐','CCTV-16':'CCTV-16 奥林匹克','CCTV-17':'CCTV-17 农业农村'
}
_CCTV_TVG = {
    'CCTV-4-Asia':('CCTV-4 Asia','CCTV4Asia.cn@SD'),
    'CCTV-4-Europe':('CCTV-4 Europe','CCTV4Europe.cn@SD'),
    'CCTV-4-America':('CCTV-4 America','CCTV4America.cn@SD'),
    'CCTV-4K':('CCTV-4K','CCTV4K.cn@HD'),
    'CCTV-5+':('CCTV-5+','CCTV5Plus.cn@SD'),
    'CCTV-8K':('CCTV-8K','CCTV8K.cn@HD')
}

def _cctv_key(name, display, tid):
    s = re.sub(r'\s+', '', (str(display) + str(name)).upper())
    tid = (tid or '').upper().strip()
    if tid == '央视台球':
        tid = 'CCTVBILLIARDS.CN@HD'
    if 'CCTV-5+' in s or 'CCTV5+' in s or 'CCTV5PLUS' in tid:
        return 'CCTV-5+'
    if 'CCTV4K' in s or 'CCTV4K' in tid:
        return 'CCTV-4K'
    if 'CCTV8K' in s or 'CCTV8K' in tid:
        return 'CCTV-8K'
    if 'AMERICA' in s or 'CCTV4AMERICA' in tid:
        return 'CCTV-4-America'
    if 'ASIA' in s or '亚洲' in s or 'CCTV4ASIA' in tid:
        return 'CCTV-4-Asia'
    if 'EUROPE' in s or '欧洲' in s or 'CCTV4EUROPE' in tid:
        return 'CCTV-4-Europe'
    m = re.search(r'CCTV-?(\d+)', s)
    if m:
        return 'CCTV-' + m.group(1)
    if tid:
        return 'ID:' + tid
    return 'NAME:' + str(display)

def merge_cctv_duplicates(groups):
    """把央视组里同台的多个频道(数字台+中文别名)合并为一台, 线路去重保序。"""
    cctv = [g for g in groups.values() if g.get('category') == '央视']
    if not cctv:
        return groups, 0
    merged, order = {}, []
    for g in cctv:
        k = _cctv_key(g.get('name', ''), g.get('display', ''), g.get('id', ''))
        if k not in merged:
            tn, ti = _CCTV_TVG.get(k, (k, k))
            merged[k] = {'name': tn, 'display': None, 'id': ti, 'logo': g.get('logo', ''),
                         'groups': list(g.get('groups') or []), 'urls': [],
                         'alive_urls': [], 'category': '央视', 'names': []}
            order.append(k)
        mg = merged[k]
        for u in (g.get('alive_urls') or []):
            if u not in mg['alive_urls']:
                mg['alive_urls'].append(u)
        for u in (g.get('urls') or []):
            if u not in mg['urls']:
                mg['urls'].append(u)
        if g.get('logo') and not mg['logo']:
            mg['logo'] = g['logo']
        mg['names'].append((g.get('display', ''), g.get('name', ''), g.get('id', '')))
    for k in order:
        mg = merged[k]
        mg['display'] = _CCTV_DISPLAY.get(k) or next(
            (d for d, n, ti in mg['names'] if re.search(r'[\u4e00-\u9fff]', d)),
            mg['names'][0][0] if mg['names'] else k)
    out = {k: v for k, v in groups.items() if v.get('category') != '央视'}
    for k in order:
        out['CCTV_MERGE_' + k] = merged[k]
    return out, len(order)

def dedupe_same_display(groups):
    """保险丝：输出前再按规范化显示名合并一次，确保一个频道只有一条 EXTINF。"""
    merged, order = {}, []
    for g in groups.values():
        disp = g.get("display") or g.get("name") or ""
        key = normalize_name(disp) or normalize_name(g.get("name", ""))
        if not key:
            key = "IDX_" + str(len(order))
        if key not in merged:
            merged[key] = {
                "name": g.get("name", ""), "display": disp,
                "id": g.get("id", ""), "logo": g.get("logo", ""),
                "groups": list(g.get("groups") or []),
                "urls": list(g.get("urls") or []),
                "alive_urls": list(g.get("alive_urls") or []),
                "url_hints": dict(g.get("url_hints") or {}),
                "category": g.get("category", "影视"),
            }
            order.append(key)
        else:
            m = merged[key]
            for u in g.get("urls", []):
                if u not in m["urls"]:
                    m["urls"].append(u)
                    m["url_hints"][u] = g.get("url_hints", {}).get(u, "")
            for u in g.get("alive_urls", []):
                if u not in m["alive_urls"]:
                    m["alive_urls"].append(u)
            if not m.get("logo") and g.get("logo"):
                m["logo"] = g["logo"]
    return merged


def write_m3u(groups, out_path, epg_url="", category_order=None):
    """输出合并 m3u：全部分组一台一频道多线路，线路按画质+时延排序，频道按观看习惯排序。"""
    groups, _n_cctv = merge_cctv_duplicates(groups)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    category_order = list(category_order or CATEGORY_ORDER)
    header = "#EXTM3U"
    if epg_url:
        header += ' x-tvg-url="%s"' % epg_url
    groups = dedupe_same_display(groups)
    # 频道重构：台名归一化 + 同台归并 + 分组优化 + 精简
    groups, category_order, _rstats = refine_channels_output(groups, category_order)
    lines = [header, "# 自动生成 by iptv-aggregator，请勿手工编辑",
             "# 分组顺序: %s" % " | ".join(category_order),
             "# 生成时间: %s" % datetime.now(CST).strftime("%Y-%m-%d %H:%M:%S CST"),
             "# 频道重构: 同台合并 %d | 影视归位 %d | 地方台精简 %d | 新闻精简 %d | 英文台剔除 %d"
             % (_rstats.get("merged", 0), _rstats.get("moved", 0),
                _rstats.get("local_dropped", 0), _rstats.get("news_dropped", 0),
                _rstats.get("no_cjk", 0))]
    kept = 0
    # 未在配置中列出的分组补在最后，避免频道丢失
    known = set(category_order)
    for g in groups.values():
        if g.get("category") not in known:
            category_order.append(g["category"])
    for category in category_order:
        items = sorted((g for g in groups.values()
                        if g.get("category") == category and g.get("alive_urls")),
                       key=lambda g: channel_sort_key(g["display"], g["name"], category))
        if not items:
            continue
        lines.append("# ---------- %s ----------" % category)
        for g in items:
            attrs = ['tvg-name="%s"' % g["name"].replace('"', '')]
            if g["id"]:
                attrs.append('tvg-id="%s"' % g["id"].replace('"', ''))
            # 不输出 tvg-logo：台标 URL 来源杂且大量失效，导致频道列表长短不一。
            # 统一取消台标，列表绝对整齐，不依赖第三方图床。
            attrs.append('group-title="%s"' % category.replace('"', ''))
            extinf = "#EXTINF:-1 %s,%s" % (" ".join(attrs), g["display"])
            # 全部分组: 一个频道(EXTINF)挂多条线路, App 端显示为一台多源。
            # 线路顺序由 probe_all 按「画质 + 首包时延」综合评分排好, 优质低时延在前。
            lines.append(extinf)
            for url in g["alive_urls"]:
                lines.append(url)
                kept += 1
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return kept


_GAME_HINT_KW = ["王者", "英雄联盟", "穿越火线", "绝地求生", "和平精英", "金铲铲",
                 "DOTA", "原神", "第五人格", "云顶之弈", "FIFA", "斗地主", "飞车",
                 "跑跑卡丁车", "使命召唤", "无畏契约", "永劫无间", "火影忍者",
                 "CSGO", "CS ", "电竞", "竞赛", "游戏", "DOTA2", "FIFA",
                 "虎牙", "斗鱼", "B站", "赛事"]


def _looks_like_game(name):
    """判断台名是否为游戏类（用于把源分组为「游戏」的频道正确归组）。"""
    low = (name or "").lower()
    for k in _GAME_HINT_KW:
        if k.lower() in low:
            return True
    return False


def _display_rank(name):
    """显示名规范度排序：越短、无空格修饰、含"台/频道"等后缀的越规范。

    用于同一电视台存在多种写法时挑一个统一展示。
    """
    s = name or ""
    score = len(s) * 2
    score += s.count(" ") * 3          # 空格是常见的不规范来源
    score += s.count("（备用）") * 8
    score += s.count("(备用)") * 8
    score += 0 if re.search(r"(台|频道|卫视|综合|新闻)$", s) else 6
    return score


def refine_channels_output(groups, category_order):
    """对合并结果做频道重构（2026-11-30 用户要求）。

    1. 台名归一化：英文/拼音 → 汉字；剥离画质后缀；清洗上游污染
    2. 同台归并：按归并键全局聚合，一个电视台只保留一条 #EXTINF
    3. 分组优化：影视类归影视组；剔除无关台；地方台/新闻组按规则精简
    4. 线路排序：可播线路前置，同台内按画质档位 + 速度 + 稳定性排序

    返回 (重构后的 groups, category_order, 统计字典)。
    """
    stats = {"no_cjk": 0, "excluded": 0, "topic_norm": 0,
             "merged": 0, "local_dropped": 0, "news_dropped": 0, "moved": 0}
    if not _HAVE_RULES:
        return groups, category_order, stats

    buckets = {}
    for g in groups.values():
        disp = g.get("display") or g.get("name") or ""
        orig_cat = g.get("category") or ""
        d, key = normalize_display_v2(disp)
        if not _rc_has_cjk(d):
            mv = _rc_translate_movie_en(disp)
            if mv:
                d = mv
                key = re.sub(r"[\s_\-—–·•|]+", "", mv).upper()
            else:
                stats["no_cjk"] += 1
                continue
        if d.strip() in _RC_EXCLUDE_NAMES:
            stats["excluded"] += 1
            continue
        # 话术式节目名（单集/轮播节目被当频道名）→ 剔除
        if _rc_is_show_name(d):
            stats["show_name"] = stats.get("show_name", 0) + 1
            continue
        # 影视题材名归一（'电影刘德华' → '刘德华电影'）
        if orig_cat == "影视" or "电影" in d:
            nd = _rc_canonical_film(d)
            if nd != d:
                d = nd
                key = re.sub(r"[\s_\-—–·•|]+", "", nd).upper()
        # 通用「频道」后缀归并：'上海都市频道' 与 '上海都市' 是同一个台。
        # 归并键统一剥掉尾部「频道/电视台」，显示名保留较短的那个。
        _base = re.sub(r"[\s_\-—–·•|]+", "", d).upper()
        # 语序归一：'XX综合新闻频道' / 'XX综合新闻' → 'XX新闻综合'
        _base = re.sub(r"综合新闻频道$", "新闻综合", _base)
        _base = re.sub(r"综合新闻$", "新闻综合", _base)
        _base2 = re.sub(r"(电视台|频道)$", "", _base)
        if _base2 and _base2 != _base:
            _canon = _RC_ALIAS.get(_base2)
            key = (_canon or _base2).upper()
            d = _RC_DISPLAY.get(key, d)
        # 影视/港澳剧集 归组
        cat = orig_cat
        # 港澳台/地方台的「XX新闻台」「XX娱乐新闻」是电视台自己的频道，
        # 不是新闻台，应归港澳台/地方组（否则会全部涌进新闻组）
        if any(k in d for k in ("无线新闻台", "娱乐新闻", "寰宇新闻", "年代新闻",
                                "TVBS新闻", "东森新闻", "中天新闻", "三立新闻",
                                "中视新闻", "台视新闻", "民视新闻", "HOY",
                                "MOMO", "ViuTV", "寰宇")):
            cat = "港澳台"
        if any(k in d for k in _RC_HKMO_SHOW_KW):
            cat = "影视"
        elif (orig_cat == "游戏" or any(k in d for k in
                                        ["竞赛", "电竞", "游戏风云", "爱电竞",
                                         "哒啵", "睛彩竞技", "轮播"]) and
              (orig_cat == "游戏" or _looks_like_game(d))):
            cat = "游戏"
        elif _rc_is_film_roundup(d, orig_cat):
            cat = "影视"
        # 话术式节目名归并
        if cat == "影视" and _rc_is_topic_roundup(d):
            nd = _rc_topic_canonical(d)
            if nd != d:
                stats["topic_norm"] += 1
                d = nd
                key = re.sub(r"[\s_\-—–·•|]+", "", nd).upper()
        if cat != orig_cat:
            stats["moved"] += 1

        b = buckets.get(key)
        if b is None:
            b = {"display": d, "name": d, "id": g.get("id") or "",
                 "category": cat, "cats": {cat}, "urls": list(g.get("urls") or []),
                 "alive_urls": list(g.get("alive_urls") or [])}
            buckets[key] = b
        else:
            b["cats"].add(cat)
            b["urls"].extend(g.get("urls") or [])
            b["alive_urls"].extend(g.get("alive_urls") or [])
            # 同台多写法：统一取「更规范」的显示名（较短、无多余修饰）
            if _display_rank(d) < _display_rank(b["display"]):
                b["display"] = d
                b["name"] = d

    stats["merged"] = len(groups) - stats["no_cjk"] - stats["excluded"] - len(buckets)

    # 跨组同台：按分组优先级取唯一归属
    PRIO = ["央视", "卫视", "新闻", "地方", "少儿", "游戏", "港澳台", "国际", "影视"]
    out_groups = {}
    for key, b in buckets.items():
        cat = sorted(b["cats"], key=lambda x: PRIO.index(x) if x in PRIO else 99)[0]
        b["category"] = cat
        # 去重线路，保持原顺序（probe_all 已按画质+时延排好）
        seen = set()
        alive = []
        for u in b["alive_urls"]:
            if u not in seen:
                seen.add(u)
                alive.append(u)
        b["alive_urls"] = alive
        b["urls"] = list(seen) or b["urls"]
        if cat == "地方" and not _rc_should_keep_local(b["display"]):
            stats["local_dropped"] += 1
            continue
        if cat == "新闻" and not _rc_is_authoritative_news(b["display"]):
            stats["news_dropped"] += 1
            continue
        out_groups[key] = b

    order = [c for c in category_order if any(v["category"] == c for v in out_groups.values())]
    for c in ("央视", "卫视", "地方", "港澳台", "新闻", "少儿", "游戏", "影视", "国际"):
        if c not in order and any(v["category"] == c for v in out_groups.values()):
            order.append(c)
    return out_groups, order, stats


def write_report(groups, sources, src_stats, out_path):
    now = datetime.now(CST).strftime("%Y-%m-%d %H:%M:%S CST")
    total_urls = sum(len(g["urls"]) for g in groups.values())
    total_alive = sum(len(g.get("alive_urls", [])) for g in groups.values())
    alive_channels = sum(1 for g in groups.values() if g.get("alive_urls"))
    lines = [
        "# IPTV 聚合报告",
        "",
        "- 生成时间: %s" % now,
        "- 源配置数: %d" % len(sources),
        "- 去重后频道数: %d" % len(groups),
        "- 有效频道数: %d" % alive_channels,
        "- URL 总数: %d，存活 %d，存活率 %.1f%%" % (
            total_urls, total_alive, (100.0 * total_alive / total_urls) if total_urls else 0),
        "",
        "## 各源拉取情况",
        "",
        "| 源 | 解析频道数 | 状态 |",
        "|---|---:|---|",
    ]
    for name, cnt, err in src_stats:
        lines.append("| %s | %d | %s |" % (name, cnt, "OK" if not err else err))
    lines += [
        "",
        "## 频道分组分布",
        "",
        "| 分组 | 有效频道数 |",
        "|---|---:|",
    ]
    group_count = {}
    for g in groups.values():
        if g.get("alive_urls"):
            gt = g.get("category", "其他")
            group_count[gt] = group_count.get(gt, 0) + 1
    for gt in CATEGORY_ORDER:
        if gt in group_count:
            lines.append("| %s | %d |" % (gt, group_count[gt]))
    for gt, cnt in sorted(group_count.items(), key=lambda x: -x[1]):
        if gt not in CATEGORY_ORDER:
            lines.append("| %s | %d |" % (gt, cnt))
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="sources.json")
    ap.add_argument("--out", default="output/iptv.m3u")
    ap.add_argument("--report", default="output/report.md")
    ap.add_argument("--workers", type=int, default=25)
    ap.add_argument("--timeout", type=int, default=12)
    ap.add_argument("--source-timeout", type=int, default=25)
    ap.add_argument("--max-urls", type=int, default=8,
                    help="每个频道最多保留几个源 URL（多源融合，优质源排前）")
    ap.add_argument("--no-probe", action="store_true", help="跳过测活，仅合并")
    ap.add_argument("--write-health", action="store_true",
                    help="把源健康度写回 sources.json（自动停用失效源/到期重试）")
    ap.add_argument("--exclude-groups", default=None,
                    help="要排除的分组关键词，逗号分隔；留空则用 sources.json 配置；"
                         "传空字符串表示不排除")
    args = ap.parse_args()

    with open(args.config, encoding="utf-8") as f:
        cfg = json.load(f)

    def parse_list(value, default):
        if value is None:
            return list(default)
        if isinstance(value, list):
            return [str(x).strip() for x in value if str(x).strip()]
        return [k.strip() for k in str(value).split(",") if k.strip()]

    now = datetime.now(CST)
    # 冷却期结束的源自动恢复，无需人工干预
    for s in cfg.get("sources", []):
        # 只恢复「自动停用且冷却到期」的源；手动 enabled=false 保持停用
        if (not s.get("enabled", True) and s.get("disabled_until")
                and cooldown_over(s, now)):
            s["enabled"] = True
            s.pop("disabled_until", None)
            s["fail_count"] = 0
            log("冷却结束，重新启用源: %s" % s.get("name", s.get("url", "?")))

    sources = [s for s in cfg.get("sources", []) if s.get("enabled", True)]
    disabled = [s.get("name", s.get("url", "?")) for s in cfg.get("sources", [])
                if not s.get("enabled", True)]
    epg_url = cfg.get("epg_url", "")
    exclude_groups = parse_list(args.exclude_groups,
                                cfg.get("exclude_groups", DEFAULT_EXCLUDE))
    category_order = parse_list(cfg.get("category_order"), CATEGORY_ORDER)
    if disabled:
        log("已停用源: %s" % ", ".join(disabled))
    if not sources:
        log("错误: sources.json 中没有启用的源")
        return 1

    log("源配置 %d 个，开始拉取..." % len(sources))
    all_channels = []
    src_stats = []
    epg_votes = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, len(sources))) as ex:
        futures = [ex.submit(fetch_source, s, args.source_timeout) for s in sources]
        for fut in concurrent.futures.as_completed(futures):
            src, chans, err, epgs = fut.result()
            name = src.get("name", src["url"])
            src_stats.append((name, len(chans), err))
            log("  %s -> %d 频道 %s" % (name, len(chans), ("失败:" + err) if err else ""))
            alive = update_source_health(src, err, len(chans), now)
            if not alive:
                log("  已自动停用该源（连续失败 3 次，3 天后重试）")
            all_channels.extend(chans)
            # 收集源自带的 EPG，按出现次数投票
            for u in epgs:
                # 优先 https，规避 http 被电视端拦截
                if u.startswith("http://"):
                    https_variant = "https://" + u[len("http://"):]
                    u = https_variant
                epg_votes[u] = epg_votes.get(u, 0) + 1

    # EPG：配置优先；为空则自动采用源头部投票最高的地址（https 优先）
    if not epg_url and epg_votes:
        epg_url = sorted(epg_votes.items(), key=lambda x: (-x[1], x[0]))[0][0]
        log("自动采用源提供的 EPG: %s（%d 个源提供）" % (
            epg_url, epg_votes[epg_url]))

    if not all_channels:
        log("错误: 未解析到任何频道")
        write_report({}, sources, src_stats, args.report)
        return 1

    channels_before = len(all_channels)
    groups = group_channels(all_channels, args.max_urls, exclude_groups)
    log("去重后 %d 个频道，%d 个 URL（原始 %d 条，排除点播分组: %s）" % (
        len(groups), sum(len(g["urls"]) for g in groups.values()),
        channels_before, ",".join(exclude_groups) or "无"))

    probe_all(groups, args.workers, args.timeout, enabled=not args.no_probe)

    # 保底频道：境内源在境外测活常连不上，电视端(国内网络)却可正常播放。
    # 指定频道即使测活判死也强制保留原始 URL（最多 3 条），让电视端自行尝试，
    # 避免湖北/十堰等本地台与少儿台被误杀。关键词从 sources.json 配置。
    keep_kw = cfg.get("keep_alive_keywords", [
        "十堰", "湖北", "武汉", "襄阳", "宜昌", "荆州", "黄冈", "少儿", "卡通", "动画", "儿童", "宝宝"])
    rescued = 0
    for g in groups.values():
        if g.get("alive_urls"):
            continue
        base = g.get("display", "") + " " + g.get("name", "")
        if any(k in base for k in keep_kw):
            g["alive_urls"] = list(g.get("urls", []))[:3]
            rescued += 1
    if rescued:
        log("保底保留 %d 个频道（测活判死但强制保留，供电视端尝试）" % rescued)

    kept = write_m3u(groups, args.out, epg_url, category_order)
    write_report(groups, sources, src_stats, args.report)

    alive_urls = sum(len(g.get("alive_urls", [])) for g in groups.values())
    alive_ch = sum(1 for g in groups.values() if g.get("alive_urls"))
    log("完成: 有效频道 %d / %d，输出 %s (%d 条 URL)" % (
        alive_ch, len(groups), args.out, kept))
    if args.write_health:
        save_config(args.config, cfg)
        log("已写回源健康状态到 %s" % args.config)
    return 0


if __name__ == "__main__":
    sys.exit(main())
