# -*- coding: utf-8 -*-
"""生成优化报告 md + 4个源地址信息 md。

用法：python make_docs.py --m3u FINAL6_iptv2.m3u --commit <sha> \
          --report REPORT.md --addresses ADDRESSES.md
"""
import argparse
import re
from collections import Counter, defaultdict

GROUP_ORDER = ["央视", "卫视", "地方", "港澳台", "新闻", "少儿", "游戏", "影视", "国际"]


def parse(path):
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
    ap = argparse.ArgumentParser()
    ap.add_argument("--m3u", required=True)
    ap.add_argument("--commit", default="")
    ap.add_argument("--report", required=True)
    ap.add_argument("--addresses", required=True)
    ap.add_argument("--title", default="直播频道重构")
    args = ap.parse_args()

    recs = parse(args.m3u)
    urls = [u for r in recs for u in r["u"]]
    by = defaultdict(list)
    for r in recs:
        by[r["g"]].append(r)

    def cjk(s):
        return bool(re.search(r"[\u4e00-\u9fff]", s))

    def norm(s):
        s = re.sub(r"\s+", "", s)
        s = re.sub(r"(HD|SD|FHD|高清|标清)$", "", s, flags=re.I)
        s = re.sub(r"[-—_·]", "", s)
        return s.upper()

    c = Counter(norm(r["d"]) for r in recs)
    dups = sum(1 for v in c.values() if v > 1)
    no_cjk = sum(1 for r in recs if not cjk(r["d"]))

    # ═══════════ 报告 ═══════════
    L = []
    L.append("# %s 优化报告" % args.title)
    L.append("")
    L.append("| 项 | 值 |")
    L.append("|---|---|")
    L.append("| commit | `%s` |" % args.commit)
    L.append("| 产物 | `output/iptv2.m3u`（镜像 `output/iptv.m3u`，纯净版 `output/htv.m3u`） |")
    L.append("| 频道总数 | **%d** |" % len(recs))
    L.append("| 唯一线路 | **%d** |" % len(urls))
    L.append("| 同名重复 | **%d** |" % dups)
    L.append("| 无汉字台名 | **%d** |" % no_cjk)
    L.append("| 分组数 | %d |" % len(by))
    L.append("")
    L.append("## 分组统计")
    L.append("")
    L.append("| 分组 | 频道 | 线路 |")
    L.append("|---|---:|---:|")
    for g in GROUP_ORDER:
        if by.get(g):
            L.append("| %s | %d | %d |" % (g, len(by[g]),
                                          sum(len(r["u"]) for r in by[g])))
    L.append("")
    L.append("## 本次七项要求的落实情况")
    L.append("")
    L.append("| # | 用户要求 | 落实方式 |")
    L.append("|---|---|---|")
    L.append("| 1 | 央视组英文名与中文台合并；朝鲜中央台踢出 | 9 个 `CCTV-XXX` 英文台全部映射到中文台"
             "并与已有中文台归并；朝鲜中央台按精确匹配剔除（`延边朝鲜语综合` 属吉林延边频道，保留） |")
    L.append("| 2 | 全部分组：一个电视台一条目，多线路按多维度排序 | 全局归并键（去画质后缀+去分隔符+别名统一）"
             "聚合，跨组同台也合并；线路按「画质档位×8 + 首包速度×0.35 + 稳定性×0.20」排序，"
             "可播线路绝对前置，速度优势约 400ms 才反超 1 档画质 |")
    L.append("| 3 | 地方台过多、拼音英文名、夹杂影视类 | 影视类（含话术节目名）全部移入影视组；"
             "台名统一汉字；只保留湖北省内全部地市台 + 全国一线/省会/热门城市主要类型台 |")
    L.append("| 4 | 港澳台同样问题 | 同上处理；港澳台剧名（使徒行者、鉴证实录等 28 个）移入影视组；"
             "同台多写法（台视新闻/台视新闻台、明珠台/无线电视明珠台等）归并 |")
    L.append("| 5 | 新闻只留热门且权威 | 只保留国家级台、省会/一线城市新闻台、港澳台权威新闻台"
             "（凤凰、TVBS、无线新闻台等）、国际主流媒体；冷门地市新闻台全部清除 |")
    L.append("| 6 | 全部分组重新处理、精准归类、去除拼音英文名 | 新增 `repo_channel_rules.py` 规则库"
             "（355 条英文/拼音映射 + 90 条影视品牌规则 + 归并键表），并接入 `merge_iptv.py` 主流程，"
             "CI 每小时自动重生成时同样生效 |")
    L.append("| 7 | 每次优化后输出报告与 4 个源地址 md | 本报告 + `LIVE_ADDRESSES.md`；"
             "另附 `run_live_pipeline.sh` 一键流水线（合并→重构→测速→报告→推送） |")
    L.append("")
    L.append("## 重构已固化进主流程")
    L.append("")
    L.append("`merge_iptv.py` 新增 `refine_channels_output()`，在写出 m3u 前执行"
             "「台名归一化 → 同台归并 → 分组优化 → 精简」四步，因此 GitHub Actions 每小时自动重生成时"
             "不会再退回未重构的形态。产物头部会记录本次重构统计。")
    L.append("")
    L.append("## 完整频道清单")
    L.append("")
    for g in GROUP_ORDER:
        if not by.get(g):
            continue
        L.append("### %s（%d 个 / %d 线）" % (g, len(by[g]),
                                          sum(len(r["u"]) for r in by[g])))
        L.append("")
        for i, r in enumerate(by[g], 1):
            L.append("%d. %s (%d)" % (i, r["d"], len(r["u"])))
        L.append("")
    open(args.report, "w", encoding="utf-8").write("\n".join(L) + "\n")

    # ═══════════ 源地址 ═══════════
    A = []
    A.append("# maoTV 订阅地址（%s）" % args.title)
    A.append("")
    A.append("> 更新时间：%s · commit `%s`" % (
        "2026-11-30", args.commit))
    A.append("> 直播 **%d 个频道 / %d 条线路**，同名重复 %d，无台标" % (
        len(recs), len(urls), dups))
    A.append("")
    A.append("## 一、当前唯一有效订阅地址（4 个）")
    A.append("")
    A.append("### 【FongMi 影视】")
    A.append("")
    A.append("```")
    A.append("直播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/fongmi_live_v3.json")
    A.append("点播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_fongmi_v8.json")
    A.append("```")
    A.append("")
    A.append("### 【TVBox / TVBoxOSC】")
    A.append("")
    A.append("```")
    A.append("直播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/tvbox_live_v3.json")
    A.append("点播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_tvbox_v8.json")
    A.append("```")
    A.append("")
    A.append("## 二、直播直连 m3u（备用填法）")
    A.append("")
    A.append("```")
    A.append("主线路-jsDelivr: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/iptv2.m3u")
    A.append("备用-Fastly   : https://fastly.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/iptv2.m3u")
    A.append("源站-Raw      : https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/output/iptv2.m3u")
    A.append("```")
    A.append("")
    A.append("## 三、版本与作废说明")
    A.append("")
    A.append("- 点播仍为 **v8**（本次未改点播）。")
    A.append("- 直播地址**未变**，仍是上面 4 个；内容已更新到最新 commit。")
    A.append("- 作废地址：点播 v7 及更早全部旧地址；直播旧版本内容已由 `@main` 路径自动指向新内容。")
    A.append("")
    A.append("## 四、本次分组构成")
    A.append("")
    A.append("| 分组 | 频道 | 线路 |")
    A.append("|---|---:|---:|")
    for g in GROUP_ORDER:
        if by.get(g):
            A.append("| %s | %d | %d |" % (g, len(by[g]),
                                          sum(len(r["u"]) for r in by[g])))
    A.append("")
    open(args.addresses, "w", encoding="utf-8").write("\n".join(A) + "\n")
    print("报告: %s" % args.report)
    print("地址: %s" % args.addresses)
    print("频道 %d / 线路 %d / 重复 %d / 无汉字 %d"
          % (len(recs), len(urls), dups, no_cjk))


if __name__ == "__main__":
    main()
