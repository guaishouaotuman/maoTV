# -*- coding: utf-8 -*-
"""线路排序 v4：两级判定 + 子进程隔离解码。

一级（快）：HTTP 拉流确认连通且像媒体流（4s 超时）
二级（准）：用独立子进程真实解码首帧（10s 硬超时，超时强杀该子进程）
只有二级通过的线路算「有效」，排最前。

用法：python sort_lines_v4.py <in> <out> <cache> [topN]
"""
import json
import os
import re
import ssl
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
DECODER = os.path.join(HERE, "decode_one.py")
PY_EXE = sys.executable

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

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
    if re.search(r"\.mzu8|\.m3u8|/live/|/hls/|tsfile|newlive|gslb", s, re.I):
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


def http_alive(url, timeout=4):
    t0 = time.time()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
            data = r.read(2048)
        dt = time.time() - t0
        if not data:
            return False, dt, "空响应"
        head = data[:400].decode("utf-8", "ignore")
        if head.startswith("#EXTM3U") or "#EXT-X-" in head:
            return True, dt, "hls"
        if len(data) >= 512:
            return True, dt, "media"
        return False, dt, "过短"
    except Exception as e:
        return False, time.time() - t0, type(e).__name__


def decode_isolated(url, hard_timeout=11):
    """子进程解码：卡死的流由父进程强杀，不影响整体。"""
    try:
        p = subprocess.run([PY_EXE, DECODER, url], capture_output=True,
                           timeout=hard_timeout)
        out = (p.stdout or b"").decode("utf-8", "replace").strip()
        if out:
            return json.loads(out)
        return {"ok": False, "ms": 0.0, "note": "空输出"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "ms": 0.0, "note": "超时"}
    except Exception as e:
        return {"ok": False, "ms": 0.0, "note": type(e).__name__}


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
    topn = int(sys.argv[4]) if len(sys.argv) > 4 else 3
    recs = parse_m3u(inp)
    cache = {}
    if os.path.exists(cachep):
        try:
            cache = json.load(open(cachep, encoding="utf-8"))
        except Exception:
            cache = {}

    targets = []
    for i, r in enumerate(recs):
        use = r["u"] if topn <= 0 else r["u"][:topn]
        for u in use:
            targets.append((i, u))
    print("待校验 %d 条（前 %d 线路/频道，共 %d 频道）" % (len(targets), topn, len(recs)),
          flush=True)

    def stage1(item):
        i, u = item
        c = cache.get(u) or {}
        if "http" in c:
            return i, u, c["http"], c.get("ms", 0)
        ok, ms, note = http_alive(u)
        cache.setdefault(u, {})["http"] = ok
        cache[u]["ms"] = ms
        cache[u]["note"] = note
        return i, u, ok, ms

    t0 = time.time()
    res1 = []
    with ThreadPoolExecutor(max_workers=48) as ex:
        for res in ex.map(stage1, targets):
            res1.append(res)
    print("一级HTTP完成 %d/%d (%.0fs)，通过 %d"
          % (len(res1), len(targets), time.time() - t0,
             sum(1 for r in res1 if r[2])), flush=True)
    json.dump(cache, open(cachep, "w", encoding="utf-8"), ensure_ascii=False)

    def stage2(item):
        i, u = item[0], item[1]
        c = cache.get(u) or {}
        if "dec" in c:
            return i, u, c["dec"], c.get("dms", 0)
        r = decode_isolated(u)
        cache.setdefault(u, {})["dec"] = r["ok"]
        cache[u]["dms"] = r["ms"]
        cache[u]["dnote"] = r["note"]
        return i, u, r["ok"], r["ms"]

    pass2 = [r for r in res1 if r[2]]
    print("开始二级解码 %d 条..." % len(pass2), flush=True)
    n = 0
    with ThreadPoolExecutor(max_workers=12) as ex:
        for i, u, ok, ms in ex.map(stage2, pass2):
            n += 1
            if n % 50 == 0:
                print("  二级 %d/%d (%.0fs)" % (n, len(pass2), time.time() - t0),
                      flush=True)
                json.dump(cache, open(cachep, "w", encoding="utf-8"), ensure_ascii=False)
    json.dump(cache, open(cachep, "w", encoding="utf-8"), ensure_ascii=False)

    info = {}
    for i, u, ok, ms in res1:
        c = cache.get(u) or {}
        info.setdefault(i, {})[u] = {"ok": c.get("dec", False),
                                     "ms": c.get("dms", 0),
                                     "http": ok}

    for i, r in enumerate(recs):
        if not r["u"]:
            continue

        def score(u):
            d = info.get(i, {}).get(u)
            if d is None:
                return (0, 0.0, 0.0)
            ok = d["ok"]
            ms = d["ms"]
            t = tier_of(u, r["d"])
            sp = speed_score(int(ms * 1000)) if ok else 0
            total = t * 8 + sp * 0.35 + (50 if ok else 0) * 0.20
            if ok:
                return (2, round(total, 2), -ms)
            if d.get("http"):
                return (1, round(total, 2), -ms)
            return (0, round(total, 2), -ms)
        r["u"] = sorted(set(r["u"]), key=score, reverse=True)

    out = ["#EXTM3U"]
    for r in recs:
        out.append('#EXTINF:-1 tvg-name="%s" group-title="%s",%s'
                   % (r["d"].replace('"', "'"), r["g"], r["d"]))
        out.extend(r["u"])
    open(outp, "w", encoding="utf-8").write("\n".join(out) + "\n")
    dec = sum(1 for c in cache.values() if c.get("dec"))
    httpn = sum(1 for c in cache.values() if c.get("http"))
    print("完成：HTTP通 %d / 解码出画面 %d" % (httpn, dec))


if __name__ == "__main__":
    main()
