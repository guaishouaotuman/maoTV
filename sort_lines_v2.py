# -*- coding: utf-8 -*-
"""线路排序（增强版）：以「实际能否解码出画面」为首要判据。

与旧版 sort_lines.py 的差别：
- 旧版只用 HTTP 首包判断「可播」，但很多源 HTTP 200 却解不出画面（RTP 私网地址、
  死链、鉴权过期），导致电视端打开后黑屏或超时。
- 新版用 PyAV 真正解码首帧：拿到画面 = 有效线路，拿不到 = 视为不可播并降权。

综合分 = 画质档位×8 + 首帧速度×0.35 + 稳定性×0.20
输出时：能出画面的线路全部排在前面，再按综合分排序。
"""
import json
import os
import re
import sys
import time

import av
import av.logging

av.logging.set_level(av.logging.ERROR)

QUALITY_TIER = [
    (re.compile(r"8k|2160|uhd", re.I), 4),
    (re.compile(r"4k|1440|超高清", re.I), 3),
    (re.compile(r"1080|fhd|1080p", re.I), 2),
    (re.compile(r"720|hd\b|高清", re.I), 1),
    (re.compile(r"576|sd\b|标清", re.I), 0),
]


def tier_of(url, disp):
    s = (url or "") + " " + (disp or "")
    if re.search(r"[?&]id=[a-z0-9_]*4k", s, re.I) or re.search(r"/(api|iptv)\.php", s, re.I):
        s = re.sub(r"[?&]id=[a-z0-9_]*4k", "", s, flags=re.I)
    for pat, t in QUALITY_TIER:
        if pat.search(s):
            return t
    if re.search(r"\.m3u8|/live/|/hls/|tsfile|newlive|gslb", s, re.I):
        return 1
    return 0


def speed_score(ms):
    if ms <= 0:
        return 0
    if ms <= 150:
        return 100
    if ms >= 3000:
        return 0
    return int(100 - 80 * (ms - 150) / 2850)


def decode_probe(url, timeout=8, tries=1):
    """真正解码首帧。返回 (ok, 平均首帧秒, 说明)。

    ok=True 表示确实解出了画面帧。
    """
    best = None
    note = ""
    for _ in range(tries):
        t0 = time.time()
        try:
            c = av.open(url, options={"ssl_verify": "0", "timeout": "8000000"},
                        timeout=timeout)
            st = c.streams.video[0]
            st.thread_type = "AUTO"
            fr = None
            for f in c.decode(st):
                fr = f
                break
            if fr is None:
                note = "无帧"
            else:
                dt = time.time() - t0
                best = dt if best is None else min(best, dt)
            c.close()
        except Exception as e:
            note = type(e).__name__
        if best is not None:
            break
    return (best is not None, round(best, 2) if best is not None else 0.0, note)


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
    recs = parse_m3u(inp)
    cache = {}
    if cachep and os.path.exists(cachep):
        try:
            cache = json.load(open(cachep, encoding="utf-8"))
        except Exception:
            cache = {}

    targets = []
    for i, r in enumerate(recs):
        if len(r["u"]) >= 2:
            for u in r["u"]:
                targets.append((i, u))
    # 单线路频道也要验证（可能是死链）
    for i, r in enumerate(recs):
        if len(r["u"]) == 1:
            targets.append((i, r["u"][0]))
    print("待解码线路 %d 条" % len(targets))

    from concurrent.futures import ThreadPoolExecutor

    def do(item):
        i, u = item
        if u in cache:
            c = cache[u]
            return i, u, c["ok"], c["ms"], c["note"]
        ok, ms, note = decode_probe(u)
        cache[u] = {"ok": ok, "ms": ms, "note": note}
        return i, u, ok, ms, note

    info = {}
    n = 0
    with ThreadPoolExecutor(max_workers=40) as ex:
        for i, u, ok, ms, note in ex.map(do, targets):
            info.setdefault(i, {})[u] = {"ok": ok, "ms": ms, "note": note}
            n += 1
            if n % 50 == 0:
                print("  解码进度 %d/%d" % (n, len(targets)))

    for i, r in enumerate(recs):
        if not r["u"]:
            continue

        def score(u):
            d = info.get(i, {}).get(u, {})
            ok = d.get("ok", False)
            ms = d.get("ms", 9999)
            t = tier_of(u, r["d"])
            sp = speed_score(int(ms * 1000)) if ok else 0
            st = 50 if ok else 0
            total = t * 8 + sp * 0.35 + st * 0.20
            # 出画面的排前面；同分时更快者在前
            return (1 if ok else 0, round(total, 2), -ms)
        r["u"] = sorted(set(r["u"]), key=score, reverse=True)

    out = ["#EXTM3U"]
    for r in recs:
        out.append('#EXTINF:-1 tvg-name="%s" group-title="%s",%s'
                   % (r["d"].replace('"', "'"), r["g"], r["d"]))
        out.extend(r["u"])
    open(outp, "w", encoding="utf-8").write("\n".join(out) + "\n")
    json.dump(cache, open(cachep, "w", encoding="utf-8"), ensure_ascii=False)
    alive = sum(1 for c in cache.values() if c["ok"])
    print("完成：%d 条线路已解码，其中 %d 条能出画面" % (len(cache), alive))


if __name__ == "__main__":
    main()
