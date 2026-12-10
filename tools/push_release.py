#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""push_release.py — 推送 v40（点播 158 站）/ v32（直播，合并层 v27）发布包

用法（用户确认变更清单后再执行）:
    echo <PAT> > .gh_token        # 细粒度 PAT，Contents: Read and write
    python tools/push_release.py
    rm .gh_token                  # 推完立即删除

两段提交（gcore 备线必须钉到本仓库的真实 commit sha，故不能与产物同批）：
  第一段：点播双端 + 合并层 v27 txt/m3u + 本轮脚本与报告（不含 config / live json）
  第二段：用第一段 commit sha 生成 live v32 双端，再推 live json + config/current.json
"""
import base64
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

REPO = "guaishouaotuman/maoTV"
API = "https://api.github.com/repos/" + REPO
BRANCH = "main"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PHASE1 = [
    ("output/vod_fongmi_v40.json", "release(vod): v40 双端产物（158 站·剔 26 站·恢复爱奇艺资源站·并入巨量资源）"),
    ("output/vod_tvbox_v40.json", None),
    ("live/iptv_merged_v27.txt", "release(live): 合并层 v27（删 3 条 mp4/flv 伪装直播）"),
    ("live/iptv_merged_v27.m3u", None),
    ("tools/check_vod_chain.py", "gate: 赌博判定拆 HARD 阻断 / SOFT 告警两级，并修正 206 可播性口径"),
    ("tools/build_vod_v40_final.py", "tools: v40 重建脚本（首屏门户站锁定 + 采集源提权）"),
    ("tools/patch_live_v27.py", "tools: v27 补丁（删伪装直播）"),
    ("tools/txt_to_m3u.py", None),
    ("tools/build_live_v32.py", None),
    ("reports/vod_chain_20261211.md", "reports: 12-11 链路体检（HARD 0 / SOFT 1）"),
    ("reports/vod_chain_20261211.csv", None),
    ("reports/latency_probe_20261210.md", "reports: CMS 源耗时实测（提权排序依据）"),
    ("reports/latency_probe_20261210.csv", None),
    ("reports/type3_probe_20261210.md", "reports: 161 个 JS 源目标站探测"),
    ("reports/type3_probe_20261210.csv", None),
    ("reports/dead_recheck_20261210.md", "reports: 死源三重复核（洗清星辰/被窝/蔬菜误判）"),
    ("reports/cms_keyword_matrix_20261210.md", None),
    ("reports/cms_keyword_matrix_20261210.csv", None),
    ("reports/maoTV_全局搜索可用源结论_20261210.md", None),
    ("reports/maoTV_全局搜索验证方法与经验教训_20261211.md",
     "docs: 全局搜索验证方法 + 12-10 实机测试台账 + 11 条经验教训"),
    ("reports/maoTV_v40发版前变更清单_20261211.md", "docs: v40 发版前变更清单（逐项可核对）"),
    ("reports/maoTV_增量评估记录_20261210.md", "docs: 增量评估记录（历史数据，v41 编号作废）"),
]
PHASE2 = [
    ("output/fongmi_live_v32.json", "release(live): v32 双端指向合并层 v27 + config 指向 v40/v32"),
    ("output/tvbox_live_v32.json", None),
    ("config/current.json", None),
    ("TASK_BOARD.md", None),
]


def token():
    p = os.path.join(HERE, ".gh_token")
    if not os.path.exists(p):
        sys.exit("缺少 .gh_token：请把 PAT 写进仓库根的 .gh_token（推完即删）")
    return open(p, encoding="utf-8").read().strip()


TOK = token()
HDR = {"Authorization": "Bearer " + TOK, "Accept": "application/vnd.github+json",
       "User-Agent": "maotv-release/1.0", "X-GitHub-Api-Version": "2022-11-28",
       "Content-Type": "application/json"}


def api(method, path, data=None, retries=3):
    body = json.dumps(data).encode() if data is not None else None
    for i in range(retries):
        try:
            req = urllib.request.Request(API + path, data=body, headers=HDR, method=method)
            with urllib.request.urlopen(req, timeout=90) as r:
                raw = r.read()
                return r.status, (json.loads(raw) if raw else {})
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", "ignore")
            if e.code in (409, 422) and i < retries - 1:
                time.sleep(2)
                continue
            return e.code, raw[:400]
        except Exception as e:
            if i == retries - 1:
                return -1, str(e)[:200]
            time.sleep(2)


def head_sha():
    st, j = api("GET", "/git/ref/heads/" + BRANCH)
    if st != 200:
        sys.exit("取 HEAD 失败: %s %s" % (st, j))
    return j["object"]["sha"]


def put(path, message, sha):
    # GitHub Contents API 的路径里含中文必须百分号编码，否则 urllib 报 ascii codec 错
    qp = urllib.parse.quote(path, safe='/')
    st, j = api("GET", "/contents/%s?ref=%s" % (qp, sha))
    local = os.path.join(HERE, path)
    if not os.path.exists(local):
        sys.exit("本地缺失待推文件: %s" % path)
    content = base64.b64encode(open(local, "rb").read()).decode()
    if st == 200:
        payload = {"message": message or ("release: " + path), "content": content,
                   "sha": j["sha"], "branch": BRANCH}
    elif st == 404:
        payload = {"message": message or ("release: " + path), "content": content,
                   "branch": BRANCH}
    else:
        sys.exit("读远端 %s 失败: %s %s" % (path, st, j))
    st, r = api("PUT", "/contents/" + qp, payload)
    if st not in (200, 201):
        sys.exit("写入 %s 失败: %s %s" % (path, st, r))
    return r["commit"]["sha"]


def put_existing(pairs):
    sha = head_sha()
    commit = None
    for path, msg in pairs:
        commit = put(path, msg, sha)
        sha = commit
        print("  ok  %-52s %s" % (path, commit[:8]))
    return commit


def main():
    print("[1/2] 推产物、脚本与报告…")
    c1 = put_existing(PHASE1)
    print("第一段 commit:", c1)
    subprocess.check_call([sys.executable, "tools/build_live_v32.py", c1], cwd=HERE)
    print("[2/2] 推 live v32 + config…")
    c2 = put_existing(PHASE2)
    print("第二段 commit:", c2)
    print("HEAD 应为:", c2)


if __name__ == "__main__":
    main()
