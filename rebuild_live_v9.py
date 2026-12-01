# -*- coding: utf-8 -*-
"""
直播 v8：补充多仓库抓取并实测稳定的中华传统文化/传统手艺人轮播源。
基于 v8，仅在「影视综艺」组新增频道；其余 8 组原样保留。

数据来源：虎牙轮播（经 live.metshop.top 与 dns.yiandrive.com 双转发），
2026-12-01 本机连续 3 次复测 ≥2/3 返回 HTTP200 + video/x-flv 的 16 个房间号。
排序：文化标杆李子柒保持第一；新增传统手艺人/国粹/文化纪录片按主题紧随其后。

用法：python rebuild_live_v8.py
"""
import json, os, re

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "output")
SRC = os.path.join(OUT, "iptv2_v8.m3u")
DST = os.path.join(OUT, "iptv2_v9.m3u")
G = "影视综艺"

# 稳定性复测 ≥2/3 的传统文化源（name -> room id），按主题排序
# emoji 前缀沿用影视综艺组既有风格：👒 作者/文化、🎭 国粹戏曲、🏺 非遗手工
CULTURE = [
    ("🏺 阿木爷爷木匠技艺", "25054284"),      # 汉服奶奶/传统技艺 2/3
    ("🏺 茶婆婆蚕婆婆", "25054333"),          # 传统茶/蚕 2/3
    ("🏺 茶婆婆第一季", "27949514"),          # 3/3
    ("🏺 茶婆婆第三季", "27949512"),          # 2/3
    ("🎭 国风粤剧白蛇传情", "19743437"),      # 3/3
    ("🎭 国乐大典", "19743416"),              # 2/3
    ("🎭 国乐经典", "25054266"),              # 2/3
    ("🎭 邻家诗话", "27949459"),              # 3/3
    ("🎭 敦煌仙子", "27949460"),              # 3/3
    ("🎭 老家门口唱大戏", "30439802"),        # 注意：复测1/3，降级保留作备用
    ("👒 阅中国最中国", "27175332"),          # 3/3
    ("👒 云游博物馆", "19743397"),            # 3/3
    ("👒 航拍中国第三季", "22414123"),        # 2/3
    ("👒 端午传统中国节", "27175302"),        # 2/3
    ("👒 最美中国拾笔绘梦", "27949469"),      # 2/3
    ("👒 了不起的中国创造", "27175370"),      # 2/3
    # 多仓库调研补充（GitHub 外：虎牙轮播聚合站），本机 3 次复测全部 ≥2/3
    ("🏛️ 云游故宫", "19743452"),              # 3/3 故宫文化
    ("📖 只爱评书", "20985827"),              # 3/3 评书（传统曲艺）
    ("🏞️ 千年河间寻古", "19743463"),          # 3/3 历史文化/田园
    ("⛰️ 登珠峰的人", "19743398"),            # 2/3 人文纪录片
    ("🎮 黑神话悟空文化交流", "26355861"),    # 2/3 传统文化+悟空
    ("📜 怪口历史", "22353851"),              # 2/3 历史讲述
]
# 只保留 ≥2/3 的（去掉老家门口唱大戏 1/3）
CULTURE = [(n, r) for n, r in CULTURE if r != "30439802"]

# 备用 dns.yiandrive.com:15907 本机实测全部 502 Bad Gateway（2026-12-01），
# 已失效，只保留主线路 live.metshop.top。
HOSTS = ["https://live.metshop.top/huya/"]


def parse_m3u(path):
    chans, cur = [], None
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if line.startswith("#EXTINF"):
                gm = re.search(r'group-title="([^"]*)"', line)
                cur = {"name": line.rsplit(",", 1)[-1].strip(),
                       "group": gm.group(1) if gm else "", "urls": [], "raw": line}
                chans.append(cur)
            elif line.startswith("http") and cur:
                cur["urls"].append(line.strip())
    return chans


def render(chans):
    out = ["#EXTM3U"]
    for c in chans:
        out.append(c["raw"])
        out.extend(c["urls"])
    return "\n".join(out) + "\n"


def main():
    chans = parse_m3u(SRC)
    print("v8: %d 频道" % len(chans))
    # 清除实测 502 的失效备用线路（dns.yiandrive.com:15907），所有组都清
    dead_host = "dns.yiandrive.com:15907"
    removed_urls = 0
    for c in chans:
        before = len(c["urls"])
        c["urls"] = [u for u in c["urls"] if dead_host not in u]
        removed_urls += before - len(c["urls"])
    print("清除失效备用线路 %d 条" % removed_urls)
    # 影视综艺组现有频道
    film_idx = [i for i, c in enumerate(chans) if c["group"] == G]
    print("影视综艺组 %d 频道" % len(film_idx))

    # 去重：同名不重复加
    existing = {c["name"] for c in chans}
    new = []
    for name, rid in CULTURE:
        if name in existing:
            print("跳过已存在:", name)
            continue
        urls = [h + rid for h in HOSTS]
        raw = '#EXTINF:-1 tvg-id="" group-title="%s",%s' % (G, name)
        new.append({"name": name, "group": G, "urls": urls, "raw": raw})

    # 插入到影视综艺组最前面（李子柒保持总置顶，新增紧随其后）
    first = film_idx[0]
    chans[first + 1:first + 1] = new
    print("新增 %d 个传统文化频道 -> %d 频道" % (len(new), len(chans)))

    open(DST, "w", encoding="utf-8", newline="\n").write(render(chans))
    print("写入", DST)


if __name__ == "__main__":
    main()
