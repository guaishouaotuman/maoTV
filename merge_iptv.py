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
CATEGORY_ORDER = ["央视", "卫视", "地方", "港澳台", "新闻", "少儿", "影视", "国际"]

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
    """GET 取回内容（最多 max_bytes 字节），返回 (状态码, bytes)。"""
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
            # 逗号后面部分是显示名（可能含逗号，取最后一个逗号后的内容作为兜底）
            display = info.split(",", 1)[1].strip() if "," in info else ""
            name = attrs.get("tvg-name") or attrs.get("name") or display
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
    """拉取单个源，返回 (src配置, channels, err, epg_urls)。"""
    name = src.get("name", src["url"])
    url = src["url"]
    try:
        status, data = http_get(url, timeout=timeout, max_bytes=8 * 1024 * 1024)
        text = data.decode("utf-8", errors="replace")
        # 兼容 UTF-8 BOM
        text = text.lstrip("\ufeff")
        chans = parse_m3u(text, source_name=name)
        epgs = extract_epg_urls(text)
        return src, chans, None, epgs
    except Exception as e:
        return src, [], "%s: %s" % (type(e).__name__, str(e)[:80]), []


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
                   "恩施", "鄂州", "神农架"]
    if any(k in base for k in HUBEI_LOCAL) and "卫视" not in base:
        return "地方"

    # 新闻（放在地方/影视之前，避免「北京新闻」被当地方台）
    if any(k in base for k in ["新闻", "资讯"]) or "news" in low:
        return "新闻"

    # 少儿（含教育/育儿启蒙：CETV/科教/宝宝/动漫）
    # 经典动画 + 常年动画轮播频道也归入少儿，丰富儿童节目源
    if any(k in base for k in ["少儿", "卡通", "动画", "动漫", "儿童", "青少",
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
        return "国际"

    # 影视大类：体育/纪录片/音乐/剧场/影视剧/专题垂类全部并入
    if (any(k in base for k in ["体育", "足球", "篮球", "赛事", "乒羽", "网球",
                                "斯诺克", "nba", "cba", "围棋", "垂钓", "斗地主",
                                "纪录", "纪实", "发现中国", "Love Nature",
                                "电影", "影视", "剧场", "电视剧", "综艺",
                                "影院", "影剧", "戏剧", "音乐", "KPop"])
            or any(k in low for k in ["sports", "football", "basketball", "music"])
            or any(k in base for k in ["西游记", "无心法师", "活佛济公", "武侠", "亲家",
                                       "天龙八部", "水浒传", "闯关东", "重温经典", "大时代"])
            or any(k in base for k in TOPIC_KW)):
        return "影视"

    # 地方台：省份/城市关键词，或源分组本身标注为"地方"（覆盖县级市频道）
    if (any(p in base for p in PROVINCES) or any(p in base for p in CITY_KW)
            or "地方" in base or "城市" in base or "电视台" in base
            or "地方" in gtext):
        return "地方"

    # 兜底：零散境外/未识别台并入「影视」，不再单设「其他」
    return "影视"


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
        key = normalize_name(ch["name"])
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

def write_m3u(groups, out_path, epg_url="", category_order=None):
    """输出合并 m3u：全部分组一台一频道多线路，线路按画质+时延排序，频道按观看习惯排序。"""
    groups, _n_cctv = merge_cctv_duplicates(groups)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    category_order = list(category_order or CATEGORY_ORDER)
    header = "#EXTM3U"
    if epg_url:
        header += ' x-tvg-url="%s"' % epg_url
    lines = [header, "# 自动生成 by iptv-aggregator，请勿手工编辑",
             "# 分组顺序: %s" % " | ".join(category_order),
             "# 生成时间: %s" % datetime.now(CST).strftime("%Y-%m-%d %H:%M:%S CST")]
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
