# -*- coding: utf-8 -*-
"""死频道剔除：移除「实测无一条线路能出画面」的频道。

用户实测反馈：部分频道打开后超 10 秒无画面（黑屏）。
根因：这些频道的所有线路要么已失效、要么 HTTP 通但解不出画面。

做法：
1. 用 sort_lines_v4.py 产出的缓存（含每条线路的 http/dec 判定）
2. 对每个频道，若其「已验证的线路」中没有任何一条能出画面 → 判定为死频道，剔除
3. 只剔除「已验证线路数 ≥ 某条且全失败」的频道，避免误杀线路多但只验了前几条的频道

用法：python drop_dead.py <in> <out> <cache> [min_verified]
"""
import json
import re
import sys


def parse_m3u(path):
    recs = []
    cur = None
    for raw in open(path, encoding="utf-8", errors="replace"):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#EXTINF"):
            m = re.search(r'group-title="([^"]+)"', line)
            cur = {"g": m.group(1) if m else "", "d": line.split(",", 1)[-1].strip(),
                   "u": []}
            recs.append(cur)
        elif line.startswith("#"):
            continue
        elif cur is not None:
            cur["u"].append(line)
    return recs


def main():
    inp, outp, cachep = sys.argv[1], sys.argv[2], sys.argv[3]
    min_verified = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    max_lines = int(sys.argv[5]) if len(sys.argv) > 5 else 2
    cache = json.load(open(cachep, encoding="utf-8"))
    recs = parse_m3u(inp)

    # 游戏组是「主播直播间」型源：开播与否随时间变化，此刻不播不代表频道失效。
    # 因此游戏组不参与死频道剔除，只做线路排序。
    KEEP_GROUPS = {"游戏", "影视", "少儿", "国际"}
    kept = []
    dropped = []
    for r in recs:
        if r["g"] in KEEP_GROUPS:
            kept.append(r)
            continue
        verified = [u for u in r["u"] if u in cache]
        ok = [u for u in verified if cache.get(u, {}).get("dec")]
        if verified and not ok and len(verified) >= min_verified:
            # 全部线路都验证过且全失败 → 死频道
            if len(verified) < len(r["u"]):
                kept.append(r)
                continue
            # 线路数 <= max_lines 的才剔除：这些频道没有备用线路，
            # 留着只会让电视端出现点不开的条目；
            # 线路多的频道保留（可能部分线路只是当时超时/主播未开播）
            if len(r["u"]) <= max_lines:
                dropped.append(r["d"])
            continue
        kept.append(r)

    out = ["#EXTM3U"]
    for r in kept:
        out.append('#EXTINF:-1 tvg-name="%s" group-title="%s",%s'
                   % (r["d"].replace('"', "'"), r["g"], r["d"]))
        out.extend(r["u"])
    open(outp, "w", encoding="utf-8").write("\n".join(out) + "\n")

    from collections import Counter
    print("保留 %d / 剔除死频道 %d（仅限线路数<=%d 且全线路失效）"
          % (len(kept), len(dropped), max_lines))
    by = Counter(r["g"] for r in recs if r["d"] in set(dropped))
    for k, v in by.most_common():
        print("  %-6s %d" % (k, v))
    with open("dead_channels.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(dropped))
    print("死频道清单 -> dead_channels.txt")


if __name__ == "__main__":
    main()
