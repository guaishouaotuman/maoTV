# -*- coding: utf-8 -*-
"""快速线路校验：只对每个频道的前 N 条线路做真实解码判定与排序。

背景：电视端默认播放每个频道的第一线路，用户实测发现大量频道第一线路
打开后超 10 秒无画面。因此只需保证「前几条线路」里排在第一的那条真的能出画面。

用法：python sort_lines_top.py <in> <out> <cache> [topN]
"""
import json
import multiprocessing
import os
import re
import sys
import time

import av
import av.logging

av.logging.set_level(av.logging.PANIC)

TOPN = int(sys.argv[4]) if len(sys.argv) > 4 else 3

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


def decode_probe(url, timeout=7):
    """真实解码首帧。

    用 socket 默认超时兜底：PyAV 内部某些流会长时间阻塞在 read，
    设置 socket timeout 可让阻塞的 recv 抛异常，从而及时返回。
    """
    import socket
    try:
        socket.setdefaulttimeout(timeout)
    except Exception:
        pass
    t0 = time.time()
    try:
        c = av.open(url, options={"ssl_verify": "0", "timeout": "7000000"},
                    timeout=timeout)
        st = c.streams.video[0]
        st.thread_type = "AUTO"
        fr = None
        for f in c.decode(st):
            fr = f
            break
        try:
            c.close()
        except Exception:
            pass
        if fr is None:
            return False, 0.0, "无帧"
        return True, round(time.time() - t0, 2), ""
    except Exception as e:
        return False, 0.0, type(e).__name__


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
    if os.path.exists(cachep):
        try:
            cache = json.load(open(cachep, encoding="utf-8"))
        except Exception:
            cache = {}

    targets = []
    for i, r in enumerate(recs):
        for u in r["u"][:TOPN]:
            targets.append((i, u))
    print("待解码 %d 条（前 %d 线路/频道，共 %d 频道）"
          % (len(targets), TOPN, len(recs)), flush=True)

    from concurrent.futures import ThreadPoolExecutor

    def do(item):
        i, u = item
        if u in cache:
            c = cache[u]
            return i, u, c["ok"], c["ms"]
        ok, ms, note = decode_probe(u)
        cache[u] = {"ok": ok, "ms": ms, "note": note}
        return i, u, ok, ms

    info = {}
    n = 0
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=32) as ex:
        for i, u, ok, ms in ex.map(do, targets):
            info.setdefault(i, {})[u] = {"ok": ok, "ms": ms}
            n += 1
            if n % 100 == 0:
                print("  进度 %d/%d  (%.0fs)" % (n, len(targets), time.time() - t0),
                      flush=True)
                json.dump(cache, open(cachep + ".part", "w", encoding="utf-8"),
                          ensure_ascii=False)

    for i, r in enumerate(recs):
        if not r["u"]:
            continue

        def score(u):
            d = info.get(i, {}).get(u)
            if d is None:
                # 未在前 N 条内验证的，保持原相对顺序，排在已验证但失败的后面
                return (0, 0.0, 0.0)
            ok = d["ok"]
            ms = d["ms"]
            t = tier_of(u, r["d"])
            sp = speed_score(int(ms * 1000)) if ok else 0
            total = t * 8 + sp * 0.35 + (50 if ok else 0) * 0.20
            return (1 if ok else -1, round(total, 2), -ms)
        r["u"] = sorted(set(r["u"]), key=score, reverse=True)

    out = ["#EXTM3U"]
    for r in recs:
        out.append('#EXTINF:-1 tvg-name="%s" group-title="%s",%s'
                   % (r["d"].replace('"', "'"), r["g"], r["d"]))
        out.extend(r["u"])
    open(outp, "w", encoding="utf-8").write("\n".join(out) + "\n")
    json.dump(cache, open(cachep, "w", encoding="utf-8"), ensure_ascii=False)
    alive = sum(1 for c in cache.values() if c["ok"])
    tot = len(cache)
    print("完成：%d 条线路已解码，其中 %d 条能出画面（%.1f%%）"
          % (tot, alive, 100.0 * alive / max(tot, 1)))


if __name__ == "__main__":
    main()
