# -*- coding: utf-8 -*-
"""线路排序（v3）：两级判定，避免卡死。

判定流程：
  第一级（快，3s 超时）：HTTP 拉清单 + 前若干 KB 数据，确认连通且像媒体流
  第二级（慢，8s 超时）：PyAV 真实解码首帧，确认能出画面

只有通过第二级的线路才被认为「有效」，会被排到最前。
第一级就失败的直接判死，不进入解码（避免大量 hang 源拖垮整体）。

用法：python sort_lines_v3.py <in> <out> <cache> [topN]
"""
import json
import os
import re
import socket
import ssl
import threading
import sys
import time
import urllib.request

import av
import av.logging

av.logging.set_level(av.logging.PANIC)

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


def http_alive(url, timeout=4):
    """第一级：确认 URL 连通且返回媒体内容。返回 (ok, 首包秒, 说明)。"""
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
            return True, dt, "hls清单"
        if len(data) >= 512:
            return True, dt, "媒体流"
        return False, dt, "响应过短"
    except Exception as e:
        return False, time.time() - t0, type(e).__name__


def decode_probe(url, timeout=8):
    """第二级：真实解码首帧。"""
    try:
        socket.setdefaulttimeout(timeout)
    except Exception:
        pass
    t0 = time.time()
    try:
        c = av.open(url, options={"ssl_verify": "0", "timeout": "8000000"}, timeout=timeout)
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
        for u in r["u"][:topn]:
            targets.append((i, u))
    print("待校验 %d 条（前 %d 线路/频道，共 %d 频道）" % (len(targets), topn, len(recs)),
          flush=True)

    from concurrent.futures import ThreadPoolExecutor

    def stage1(item):
        i, u = item
        if u in cache and "http" in cache[u]:
            c = cache[u]
            return i, u, c["http"], c["ms"], c.get("note", "")
        ok, ms, note = http_alive(u)
        cache.setdefault(u, {})["http"] = ok
        cache[u]["ms"] = ms
        cache[u]["note"] = note
        return i, u, ok, ms, note

    stage1_res = []
    n = 0
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=48) as ex:
        for res in ex.map(stage1, targets):
            stage1_res.append(res)
            n += 1
            if n % 200 == 0:
                print("  一级HTTP %d/%d (%.0fs)" % (n, len(targets), time.time() - t0),
                      flush=True)
                json.dump(cache, open(cachep + ".part", "w", encoding="utf-8"),
                          ensure_ascii=False)
    alive1 = sum(1 for r in stage1_res if r[2])
    print("一级通过 %d/%d，开始二级解码" % (alive1, len(targets)), flush=True)

    # 二级：只对一级通过的做解码
    pass2 = [r for r in stage1_res if r[2]]

    def stage2(item):
        i, u = item
        if "dec" in cache.get(u, {}):
            c = cache[u]
            return i, u, c["dec"], c["dms"]
        ok, ms, note = decode_probe(u)
        cache.setdefault(u, {})["dec"] = ok
        cache[u]["dms"] = ms
        cache[u]["note"] = note
        return i, u, ok, ms

    # 二级解码：用「看门狗」包装，卡死的流在 12s 后被放弃，不阻塞整体
    def stage2_wd(item):
        i, u = item[0], item[1]
        if "dec" in cache.get(u, {}):
            c = cache[u]
            return i, u, c["dec"], c["dms"]
        box = {}

        def run():
            try:
                box["r"] = decode_probe(u)
            except Exception:
                box["r"] = (False, 0.0, "异常")

        th = threading.Thread(target=run, daemon=True)
        th.start()
        th.join(12)
        ok, ms, note = box.get("r", (False, 0.0, "看门狗超时"))
        cache.setdefault(u, {})["dec"] = ok
        cache[u]["dms"] = ms
        cache[u]["note"] = note
        return i, u, ok, ms

    n = 0
    with ThreadPoolExecutor(max_workers=24) as ex:
        for i, u, ok, ms in ex.map(stage2_wd, pass2):
            n += 1
            if n % 100 == 0:
                print("  二级解码 %d/%d (%.0fs)" % (n, len(pass2), time.time() - t0),
                      flush=True)
                json.dump(cache, open(cachep + ".part", "w", encoding="utf-8"),
                          ensure_ascii=False)

    info = {}
    for i, u, ok, ms, note in stage1_res:
        c = cache.get(u, {})
        info.setdefault(i, {})[u] = {"ok": c.get("dec", False), "ms": c.get("dms", 0),
                                     "http": ok, "hms": ms}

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
            return (1 if ok else (-1 if d.get("http") else -2), round(total, 2), -ms)
        r["u"] = sorted(set(r["u"]), key=score, reverse=True)

    out = ["#EXTM3U"]
    for r in recs:
        out.append('#EXTINF:-1 tvg-name="%s" group-title="%s",%s'
                   % (r["d"].replace('"', "'"), r["g"], r["d"]))
        out.extend(r["u"])
    open(outp, "w", encoding="utf-8").write("\n".join(out) + "\n")
    json.dump(cache, open(cachep, "w", encoding="utf-8"), ensure_ascii=False)
    dec = sum(1 for c in cache.values() if c.get("dec"))
    httpn = sum(1 for c in cache.values() if c.get("http"))
    print("完成：HTTP通 %d 条，其中能解码出画面 %d 条" % (httpn, dec))


if __name__ == "__main__":
    main()
