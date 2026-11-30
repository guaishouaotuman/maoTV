#!/usr/bin/env bash
# maoTV 直播优化一键流水线
#
# 用法：
#   bash run_live_pipeline.sh                # 完整流程（合并→重构→测速→报告→推送）
#   bash run_live_pipeline.sh --no-push      # 只生成不推送
#   bash run_live_pipeline.sh --no-probe     # 跳过测活（快速验证）
#
# 产物：
#   output/iptv2.m3u / iptv.m3u / htv.m3u   直播订阅文件
#   output/LIVE_OPTIMIZATION_REPORT.md      优化报告（含完整频道清单）
#   output/LIVE_ADDRESSES.md                4 个源地址信息
set -euo pipefail

cd "$(dirname "$0")"
ROOT="$(pwd)"
PUSH=1
PROBE=1
for a in "$@"; do
  case "$a" in
    --no-push) PUSH=0 ;;
    --no-probe) PROBE=0 ;;
  esac
done

STAMP="$(date +%Y%m%d_%H%M%S)"
OUT_M3U="gen_${STAMP}_iptv2.m3u"
OUT_HTV="gen_${STAMP}_htv.m3u"
OUT_RPT="gen_${STAMP}_report.md"

echo "=== [1/5] 合并 + 重构（本地源优先，缺失则走网络） ==="
if [ -f live_sources_local.json ]; then
  CFG=live_sources_local.json
else
  CFG=live_sources.json
fi
if [ "$PROBE" -eq 1 ]; then
  python live_merge_iptv.py --config "$CFG" --out "$OUT_M3U" --report "$OUT_RPT" \
    --workers 40 --timeout 9 --source-timeout 30 --max-urls 8
else
  python live_merge_iptv.py --config "$CFG" --out "$OUT_M3U" --report "$OUT_RPT" --no-probe
fi

echo "=== [2/5] 生成镜像与纯净版 ==="
cp "$OUT_M3U" "gen_${STAMP}_iptv.m3u"
python live_make_htv_m3u.py --input "$OUT_M3U" --out "$OUT_HTV"

echo "=== [3/5] 线路深度校验与排序（两级判定：HTTP + 真实解码首帧） ==="
# 一级 HTTP 拉流筛选 → 二级子进程真实解码首帧
# 能解出画面的线路排最前；死链排最后；画质/速度/稳定性综合打分
python sort_lines_v4.py "$OUT_M3U" "gen_${STAMP}_sorted.m3u" line_cache.json 4
cp "gen_${STAMP}_sorted.m3u" "$OUT_M3U"
cp "gen_${STAMP}_sorted.m3u" "gen_${STAMP}_iptv.m3u"

echo "=== [3b/5] 剔除死频道（线路全失效且无备用线路） ==="
python drop_dead.py "$OUT_M3U" "gen_${STAMP}_alive.m3u" line_cache.json 1 2
mv "gen_${STAMP}_alive.m3u" "$OUT_M3U"
cp "$OUT_M3U" "gen_${STAMP}_iptv.m3u"
python live_make_htv_m3u.py --input "$OUT_M3U" --out "$OUT_HTV"

echo "=== [4/5] 生成报告与源地址文档 ==="
python make_docs.py --m3u "$OUT_M3U" --commit "PENDING" \
  --report LIVE_OPTIMIZATION_REPORT.md --addresses LIVE_ADDRESSES.md \
  --title "直播频道重构（去重·归一·分组·排序）"

echo "=== [4b/5] 生成标准版订阅地址文件（HTML + MD，工作区唯一） ==="
# 按 2026-11-29 版标准产出：maoTV订阅地址_最新版.html + .md
python make_address_docs.py --m3u "$OUT_M3U" --commit "PENDING" \
  --cache line_cache.json --out-dir .

echo "=== [5/5] 校验 ==="
python - <<'PY'
from pathlib import Path
import re, collections, glob, os
f = sorted(glob.glob("gen_*_iptv2.m3u"), key=os.path.getmtime)[-1]
lines = Path(f).read_text(encoding="utf-8", errors="replace").splitlines()
recs = []; cur = None
for l in lines:
    if l.startswith("#EXTINF"):
        m = re.search(r'group-title="([^"]+)"', l)
        cur = {"g": m.group(1) if m else "", "d": l.split(",", 1)[-1].strip(), "u": []}
        recs.append(cur)
    elif cur is not None and l.strip() and not l.startswith("#"):
        cur["u"].append(l.strip())
def cjk(s): return bool(re.search(r"[\u4e00-\u9fff]", s))
def norm(s):
    s = re.sub(r"\s+", "", s)
    s = re.sub(r"(HD|SD|FHD|高清|标清)$", "", s, flags=re.I)
    return re.sub(r"[-—_·]", "", s).upper()
c = collections.Counter(norm(r["d"]) for r in recs)
g = collections.Counter(r["g"] for r in recs)
dups = sum(1 for v in c.values() if v > 1)
no_cjk = sum(1 for r in recs if not cjk(r["d"]))
print("  文件      :", f)
print("  频道      :", len(recs))
print("  线路      :", sum(len(r["u"]) for r in recs))
print("  同名重复  :", dups, "PASS" if dups == 0 else "FAIL")
print("  无汉字台名:", no_cjk, "PASS" if no_cjk == 0 else "FAIL")
print("  分组      :", " → ".join(k for k in ["央视","卫视","地方","港澳台","新闻","少儿","游戏","影视","国际"] if g.get(k)))
print("  各组频道  :", dict(g))
assert dups == 0 and no_cjk == 0, "重构校验未通过"
print("  校验通过")
PY

echo "=== 产物 ==="
ls -la "$OUT_M3U" "gen_${STAMP}_iptv.m3u" "$OUT_HTV" "$OUT_RPT" \
       LIVE_OPTIMIZATION_REPORT.md LIVE_ADDRESSES.md \
       "maoTV订阅地址_最新版.html" "maoTV订阅地址_最新版.md"

if [ "$PUSH" -eq 1 ]; then
  echo "=== 推送仓库 ==="
  python push_v2.py
fi
echo "完成。"
