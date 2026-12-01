# -*- coding: utf-8 -*-
"""
直播 v10：
1) 游戏/少儿/国际三组：清除两轮实测均无可用线路的频道（轮播源二次复测后仍死的）
2) 影视综艺组：按用户点名清理 粤剧白蛇传情 / 茶婆婆蚕婆婆系列 / 汉服奶奶
3) 影视综艺组：加入多仓库抓取、3 次真实流复测 ≥2/3 的高质量文化/美食/山水节目
基于 v9，其余组不动。

用法：python rebuild_live_v10.py
"""
import json, os, re

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "output")
SRC = os.path.join(OUT, "iptv2_v9.m3u")
DST = os.path.join(OUT, "iptv2_v10.m3u")
TMP = os.path.join(BASE, "..", "maotv_tmp")

# 用户点名清理（影视综艺组）
REMOVE_NAMES = ["白蛇", "茶婆婆", "汉服奶奶"]
# 房间号级清理：25054284 台名误标「阿木爷爷木匠技艺」，实测播放的是
# 《这十年》第11集《汉服奶奶的潮流岁月》——用户点名要清理的正是这个内容。
REMOVE_ROOMS = ["25054284"]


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
        out.append(c["raw"]); out.extend(c["urls"])
    return "\n".join(out) + "\n"


def main():
    chans = parse_m3u(SRC)
    print("v9: %d 频道" % len(chans))

    # 1) 三组二次复测确认死的频道
    recheck = json.load(open(os.path.join(TMP, "groups_recheck.json"), encoding="utf-8"))
    dead_names = {c["name"] for c in recheck["dead"]}
    before = len(chans)
    chans = [c for c in chans if c["name"] not in dead_names]
    print("清除三组两轮实测死频道 %d 个" % (before - len(chans)))

    # 2) 用户点名清理的影视综艺频道（按台名 + 按房间号）
    before = len(chans)
    chans = [c for c in chans if not any(k in c["name"] for k in REMOVE_NAMES)]
    chans = [c for c in chans
             if not any(any(room in u for room in REMOVE_ROOMS) for u in c["urls"])]
    print("清除点名频道(粤剧/茶婆婆/汉服奶奶含误标台名) %d 个" % (before - len(chans)))

    # 3) 加入调研推荐的高质量源
    add_file = os.path.join(TMP, "highquality_add.json")
    if os.path.exists(add_file):
        adds = json.load(open(add_file, encoding="utf-8"))
        existing = {c["name"] for c in chans}
        idx = next((i for i, c in enumerate(chans) if c["name"] == "👒 李子柒"), 0)
        new = []
        for a in adds:
            if a["name"] in existing:
                print("跳过已存在:", a["name"]); continue
            raw = '#EXTINF:-1 tvg-id="" group-title="影视综艺",%s' % a["name"]
            new.append({"name": a["name"], "group": "影视综艺",
                        "urls": a["urls"], "raw": raw})
        chans[idx + 1:idx + 1] = new
        print("新增高质量文化频道 %d 个" % len(new))
    else:
        print("警告: 高质量源调研结果未见，未新增")

    open(DST, "w", encoding="utf-8", newline="\n").write(render(chans))
    print("写入 %s: %d 频道" % (DST, len(chans)))


if __name__ == "__main__":
    main()
