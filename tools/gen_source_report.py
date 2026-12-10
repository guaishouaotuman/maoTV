#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成「新版源报告」—— 按 docs/迭代升级要求.md §2 规范，全部数字由实物 JSON 推导。

用法：python tools/gen_source_report.py
输出：reports/maoTV_v40源清单_20261211.md
"""
import csv
import io
import json
import os
import re
import time
from collections import Counter, OrderedDict
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

VOD = "output/vod_fongmi_v40.json"
VOD_TVBOX = "output/vod_tvbox_v40.json"
LIVE_TXT = "live/iptv_merged_v27.txt"
LIVE_M3U = "live/iptv_merged_v27.m3u"
CONFIG = "config/current.json"
LAT = "reports/latency_probe_20261210.md"
T3 = "reports/type3_probe_20261210.csv"
DEAD = "reports/dead_recheck_20261210.md"
PREV = "output/vod_fongmi_v39.json"
OUT = "reports/maoTV_v40源清单_20261211.md"


def rd(p):
    with io.open(os.path.join(HERE, p), encoding="utf-8") as f:
        return f.read()


def host(u):
    try:
        h = urlparse(u).netloc
        return h or "-"
    except Exception:
        return "-"


def parse_latency():
    """解析实测耗时表 -> {name: (ms, hits_str)}"""
    txt = rd(LAT)
    out = {}
    for line in txt.splitlines():
        if not line.startswith("| ⚡"):
            continue
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) < 4:
            continue
        name, ms, hits = c[0], c[1], c[2]
        m = re.match(r"(\d+)", ms)
        out[name] = (int(m.group(1)) if m else -1, hits)
    return out


def parse_extra():
    """补测结果 reports/latency_extra_20261211.json -> {name: (ms, hits)}"""
    p = os.path.join(HERE, "reports/latency_extra_20261211.json")
    if not os.path.exists(p):
        return {}
    d = json.load(open(p, encoding="utf-8"))
    return {k: (v["ms"], v["hits"]) for k, v in d.get("result", {}).items()}


def parse_t3():
    """解析 JS 源探测 CSV -> {key: (判定, 目标站, 可达数)}"""
    p = os.path.join(HERE, T3)
    out = {}
    with io.open(p, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            out[r["key"]] = (r["判定"], r.get("目标站", ""), r.get("可达数", ""))
    return out


def parse_dead():
    """解析死源复核表 -> {name: (结论, 证据)}"""
    out = {}
    for line in rd(DEAD).splitlines():
        if not line.startswith("|"):
            continue
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) < 3 or c[0] in ("源", "---") or set(c[0]) <= {"-"}:
            continue
        out[c[0]] = (c[1], c[2])
    return out


def live_stats():
    lines = [l for l in rd(LIVE_TXT).splitlines() if l.strip()]
    genre = [l for l in lines if ",#genre#" in l]
    ch = [l for l in lines if ",#genre#" not in l]
    bad = [l for l in ch if l.split(",")[-1].lower().endswith((".mp4", ".flv", ".m4v"))]
    cur, groups = "", OrderedDict()
    for l in lines:
        if ",#genre#" in l:
            cur = l.split(",")[0]
            groups.setdefault(cur, 0)
        else:
            groups[cur] = groups.get(cur, 0) + 1
    return len(ch), len(genre), bad, groups


def main():
    d = json.load(open(os.path.join(HERE, VOD), encoding="utf-8"))
    sites = d["sites"]
    cfg = json.load(open(os.path.join(HERE, CONFIG), encoding="utf-8"))
    lat = parse_latency()
    lat.update(parse_extra())
    t3 = parse_t3()
    dead = parse_dead()

    t1 = [(i, s) for i, s in enumerate(sites) if s.get("type") == 1]
    t3s = [(i, s) for i, s in enumerate(sites) if s.get("type") == 3]
    t4 = [(i, s) for i, s in enumerate(sites) if s.get("type") == 4]

    def status_of(i, s):
        """返回 (状态, 判据)"""
        nm, k = s["name"], s["key"]
        if s.get("type") == 4:
            return "未实测", "type=4 推送/蜘蛛源，无 CMS 搜索接口"
        if s.get("type") == 1 and nm in lat:
            ms, hits = lat[nm]
            good = int(hits.split("/")[0])
            if good >= 2 and ms < 4000:
                return "实测可用", f"{ms}ms · {hits}"
            if good >= 1:
                return "保留观察", f"{ms}ms · {hits}"
            return "待剔除", f"{ms}ms · {hits}"
        tk = t3.get(k)
        if tk and tk[0] == "目标站可达":
            return "已验可达", f"规则可下 · {tk[1]} · {tk[2]} 域可达"
        if tk and tk[0] == "规则内无外站域名·不可判":
            return "本地不可判", "规则可下 · 无外站域名可探"
        if nm in dead:
            c, ev = dead[nm]
            if "1/1" in c or "可达" in c and not c.startswith("0/"):
                return "已验可达", ev
            return "本地不可判", f"复核 {c} · {ev}"
        if tk:
            return "本地不可判", f"{tk[0]} · {tk[1]}"
        return "未实测", "-"

    # ---- 差集 ----
    prev = json.load(open(os.path.join(HERE, PREV), encoding="utf-8"))
    A = {s["key"]: s for s in prev["sites"]}
    B = {s["key"]: s for s in sites}
    dropped = [A[k]["name"] for k in A if k not in B]
    added = [B[k]["name"] for k in B if k not in A]

    n, ng, bad, groups = live_stats()
    m3u_extinf = len([l for l in rd(LIVE_M3U).splitlines() if l.startswith("#EXTINF")])

    L = []
    L.append("# maoTV v40 新版源清单报告")
    L.append("")
    L.append(f"- 生成时间：{time.strftime('%Y-%m-%d %H:%M:%S')}（脚本 `tools/gen_source_report.py`）")
    L.append(f"- 版本：点播 **v40** / 直播 **v32**（合并层 **v27**）")
    L.append(f"- 数据来源：`{VOD}`、`{LIVE_TXT}`、`{CONFIG}`")
    L.append("- 实测来源：`reports/latency_probe_20261210.md`、`reports/latency_extra_20261211.json`、"
             "`reports/type3_probe_20261210.csv`、`reports/dead_recheck_20261210.md`")
    L.append("- 规范依据：`docs/迭代升级要求.md` §1 产出物 6 / §2 报告内容规范")
    L.append(f"- 点播站点：**{len(sites)}** 个；`parses`：**{len(d['parses'])}** 个")
    L.append(f"- 直播：**{ng}** 分组 / **{n}** 线路；m3u `#EXTINF` **{m3u_extinf}** 条"
             f"（{'一致' if m3u_extinf == n else '⚠ 不一致'}）")
    L.append(f"- 配置名：`{d.get('name','')}`")
    L.append("")
    L.append("> 状态口径：`实测可用`＝本地实测命中且快；`保留观察`＝命中但慢或有异常；"
             "`已验可达`＝规则可下且目标站连通；`本地不可判`＝需实机试；`待剔除`＝实测 0 命中。")
    L.append("")

    # ---- 概览 ----
    L.append("## 1. 结构概览")
    L.append("")
    L.append("| 类型 | 含义 | 数量 |")
    L.append("|---|---|---|")
    L.append(f"| type=1 | CMS 采集接口 | {len(t1)} |")
    L.append(f"| type=3 | JS 规则源 | {len(t3s)} |")
    L.append(f"| type=4 | 特殊源 | {len(t4)} |")
    L.append(f"| **合计** | | **{len(sites)}** |")
    L.append("")
    sc = Counter(status_of(i, s)[0] for i, s in enumerate(sites))
    L.append("| 状态 | 数量 |")
    L.append("|---|---|")
    for k, v in sc.most_common():
        L.append(f"| {k} | {v} |")
    L.append("")
    pre = Counter(s["name"][:2] for s in sites if s["name"][:2] in ("🔍 ", "🏆 ", "🌀 "))
    L.append(f"门户/锚点前缀分布：🔍 {pre.get('🔍 ',0)} · 🏆 {pre.get('🏆 ',0)} · 🌀 {pre.get('🌀 ',0)}")
    L.append("")

    # ---- 首屏 ----
    L.append("## 2. 首屏 0–23 位（锚点区）")
    L.append("")
    L.append("| # | 源名 | key | type | api 域名 | 状态 | 判据 |")
    L.append("|---|---|---|---|---|---|---|")
    for i, s in enumerate(sites[:24]):
        st, ev = status_of(i, s)
        L.append(f"| {i} | {s['name']} | `{s['key']}` | {s.get('type')} | {host(str(s.get('api','')))} | {st} | {ev} |")
    L.append("")

    # ---- CMS ----
    L.append("## 3. type=1 CMS 源（全部，本地实测）")
    L.append("")
    L.append("| # | 源名 | key | api 域名 | 中位耗时 | 命中 | 状态 |")
    L.append("|---|---|---|---|---|---|---|")
    for i, s in t1:
        ms, hits = lat.get(s["name"], (-1, "未实测"))
        mss = f"{ms}ms" if ms > 0 else "未实测"
        st, _ = status_of(i, s)
        L.append(f"| {i} | {s['name']} | `{s['key']}` | {host(s['api'])} | {mss} | {hits} | {st} |")
    L.append("")
    L.append("> 关键词：哪吒 / 斗罗大陆 / 花儿与少年（`latency_probe`，2026-12-10）；"
             "巨量与爱奇艺为 2026-12-11 补测（哪吒 / 庆余年 / 花儿与少年），"
             "数据见 `reports/latency_extra_20261211.json`。")
    L.append("")

    # ---- JS ----
    L.append("## 4. type=3 JS 规则源（全部）")
    L.append("")
    L.append("| # | 源名 | key | 规则地址域名 | 状态 | 判据 |")
    L.append("|---|---|---|---|---|---|")
    for i, s in t3s:
        st, ev = status_of(i, s)
        ext = str(s.get("ext") or "")
        rh = host(ext) if ext.startswith("http") else ("内联js" if ext.startswith("js:") else "-")
        L.append(f"| {i} | {s['name']} | `{s['key']}` | {rh} | {st} | {ev} |")
    L.append("")
    nojudge = [i for i, s in t3s if status_of(i, s)[0] == "本地不可判"]
    L.append(f"> 本地不可判 **{len(nojudge)}** 个：无 drpy `assets://` 运行时，无法真跑 `search()`，"
             f"只能验「规则可下 + 站点可连」，实际可用性须实机确认。")
    L.append("")

    # ---- type4 ----
    if t4:
        L.append("## 5. type=4 特殊源")
        L.append("")
        L.append("| # | 源名 | key | api | 状态 |")
        L.append("|---|---|---|---|---|")
        for i, s in t4:
            st, _ = status_of(i, s)
            L.append(f"| {i} | {s['name']} | `{s['key']}` | `{str(s.get('api'))[:40]}` | {st} |")
        L.append("")

    # ---- 直播 ----
    L.append("## 6. 直播层 v27 摘要")
    L.append("")
    L.append(f"- 分组：**{ng}**　线路：**{n}**　m3u `#EXTINF`：**{m3u_extinf}**")
    L.append(f"- mp4/flv/m4v 直链残留：**{len(bad)}** 条")
    for b in bad:
        L.append(f"  - `{b.split(',')[0]}` → `{b.split(',')[-1][:70]}`")
    L.append("")
    L.append("| 分组 | 线路数 |")
    L.append("|---|---|")
    for g, c in groups.items():
        L.append(f"| {g} | {c} |")
    L.append("")

    # ---- 差集 ----
    L.append("## 7. 本期变更（v39 → v40）")
    L.append("")
    L.append(f"净算式：**{len(prev['sites'])} − {len(dropped)} + {len(added)} = {len(sites)}**；"
             f"`parses` {len(prev['parses'])} → {len(d['parses'])}")
    L.append("")
    L.append(f"### 7.1 新增（{len(added)}）")
    for a in added:
        L.append(f"- + {a}")
    L.append("")
    L.append(f"### 7.2 剔除（{len(dropped)}）")
    for a in dropped:
        L.append(f"- − {a}")
    L.append("")

    # ---- 未验证 ----
    L.append("## 8. 未验证边界")
    L.append("")
    L.append(f"1. **{len(nojudge)} 个 JS 源**本地无法判定搜索可用性，须实机试。")
    L.append("2. **提权后的展示次序**未实机验证：排序依据为接口中位耗时，非 App 展示结果。")
    L.append("3. **直播线路可用性**仅验证协议与字节可取，未验证播出内容与频道名是否一致（东莞新闻综合除外）。")
    L.append("")

    p = os.path.join(HERE, OUT)
    io.open(p, "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
    print("已生成:", OUT)
    print("站点", len(sites), "| 直播", ng, "分组", n, "线路 | 不可判", len(nojudge),
          "| 删", len(dropped), "增", len(added))
    print("状态分布:", dict(sc))


if __name__ == "__main__":
    main()
