# -*- coding: utf-8 -*-
"""线路多维排序：清晰度 + 首包延迟 + 稳定性 + 线路类型偏好。

对每个频道的多条线路实测首包延迟与首包大小，按综合分排序：
  综合分 = 画质分 × 0.45 + 速度分 × 0.40 + 稳定分 × 0.15
速度分由首包耗时换算（越快越高）；稳定分由多次采样成功率换算。
"""
import json
import re
import ssl
import sys
import time
import urllib.request
import urllib.error
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

QUALITY_RANK = [
    (re.compile(r"8k|2160|uhd", re.I), 100),
    (re.compile(r"4k|1440|超高清", re.I), 92),
    (re.compile(r"1080|fhd|1080p", re.I), 84),
    (re.compile(r"720|hd\b|高清", re.I), 66),
    (re.compile(r"576|sd\b|标清", re.I), 48),
    (re.compile(r"360|240|240p", re.I), 26),
]


def quality_score(url, disp):
    s = (url or "") + " " + (disp or "")
    for pat, sc in QUALITY_RANK:
        if pat.search(s):
            return sc
    return 56


def quality_tier(url, disp):
    """画质档位：同档位内的线路按速度优先，跨档位按档位优先。

    档位：3=8K/4K超清 2=1080 1=720 0=标清及未标注
    """
    s = (url or "") + " " + (disp or "")
    # 排除"4k 藏在接口参数里"的伪装（如 api.php?id=hnws4k 实为普通频道）
    if re.search(r"[?&]id=[a-z0-9_]*4k", s, re.I) or re.search(r"/(api|iptv)\.php", s, re.I):
        s2 = re.sub(r"[?&]id=[a-z0-9_]*4k", "", s, flags=re.I)
    else:
        s2 = s
    if re.search(r"8k|2160|uhd", s2, re.I):
        return 4
    if re.search(r"4k|1440|超高清", s2, re.I):
        return 3
    if re.search(r"1080|fhd|1080p", s, re.I):
        return 2
    if re.search(r"720|hd|高清", s, re.I):
        return 1
    return 0


def probe(url, timeout=7, sample=1024):
    """返回 (ok, 首包毫秒, 字节数, 错误)。"""
    t0 = time.time()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
            data = r.read(sample)
        ms = int((time.time() - t0) * 1000)
        if len(data) > 0:
            return True, ms, len(data), ""
        return False, ms, 0, "空响应"
    except urllib.error.HTTPError as e:
        return False, int((time.time() - t0) * 1000), 0, "HTTP%d" % e.code
    except Exception as e:
        return False, int((time.time() - t0) * 1000), 0, type(e).__name__


def speed_score(ms):
    """首包耗时 → 速度分（0-100）。<=150ms 满分，>=3000ms 0 分。"""
    if ms <= 0:
        return 0
    if ms <= 150:
        return 100
    if ms >= 3000:
        return 0
    return int(100 - 80 * (ms - 150) / 2850)


def main():
    inp, outp, cachep = sys.argv[1], sys.argv[2], sys.argv[3]
    recs = []
    cur = None
    for raw in open(inp, encoding="utf-8", errors="replace"):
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

    # 只对多线路频道做测速（单线路无需排序）
    targets = []
    for i, r in enumerate(recs):
        if len(r["u"]) >= 2:
            for u in r["u"]:
                targets.append((i, u))
    print("需测速线路 %d 条（多线路频道 %d 个）"
          % (len(targets), sum(1 for r in recs if len(r["u"]) >= 2)))

    cache = {}
    if cachep:
        try:
            cache = json.load(open(cachep, encoding="utf-8"))
        except Exception:
            cache = {}

    def do(item):
        i, u = item
        if u in cache:
            c = cache[u]
            return i, u, c["ok"], c["ms"], c["bytes"], c["err"], c["tries"]
        ok = 0
        times = []
        bytes_ = 0
        err = ""
        for _ in range(2):          # 两次采样算稳定性
            o, ms, b, e = probe(u)
            if o:
                ok += 1
                times.append(ms)
                bytes_ = max(bytes_, b)
            else:
                err = e
        avg = int(sum(times) / len(times)) if times else 0
        c = {"ok": ok, "ms": avg, "bytes": bytes_, "err": err, "tries": len(times) + (2 - ok)}
        cache[u] = c
        return i, u, ok, avg, bytes_, err, 2

    results = []
    with ThreadPoolExecutor(max_workers=40) as ex:
        for n, r in enumerate(ex.map(do, targets), 1):
            results.append(r)
            if n % 200 == 0:
                print("  测速进度 %d/%d" % (n, len(targets)))

    # 汇总到每条线路
    info = defaultdict(dict)
    for i, u, ok, ms, b, err, tries in results:
        info[i][u] = {"ok": ok, "ms": ms, "bytes": b, "err": err}

    # 排序
    for i, r in enumerate(recs):
        if len(r["u"]) < 2:
            continue
        def score(u):
            d = info[i].get(u, {})
            ok = d.get("ok", 0)
            ms = d.get("ms", 9999)
            q = quality_score(u, r["d"])
            sp = speed_score(ms) if ok else 0
            st = 50 if ok == 2 else (25 if ok == 1 else 0)
            # 多维综合：画质档位 45% + 速度 35% + 稳定 20%
            # 档位差 1 档 = 10 分权重；速度差 100ms ≈ 2.8 分，
            # 因此同档位内速度优先，跨档位需速度优势明显才反超
            tier = quality_tier(u, r["d"])
            # 画质档位每档 8 分；速度分 0-100 权重 0.35（1 档画质 ≈ 23 分速度）
            # 稳定性 0-50 权重 0.20
            # 速度优势需约 400ms 才足以反超 1 档画质 —— 兼顾清晰度与不卡顿
            total = tier * 8 + sp * 0.35 + st * 0.20
            # 可播线路绝对前置；同分时更快者在前
            return (1 if ok else 0, round(total, 2), -ms, tier)
        r["u"] = sorted(set(r["u"]), key=score, reverse=True)

    out = ["#EXTM3U"]
    for r in recs:
        out.append('#EXTINF:-1 tvg-name="%s" group-title="%s",%s'
                   % (r["d"].replace('"', "'"), r["g"], r["d"]))
        out.extend(r["u"])
    open(outp, "w", encoding="utf-8").write("\n".join(out) + "\n")
    json.dump(cache, open(cachep, "w", encoding="utf-8"), ensure_ascii=False)
    alive = sum(1 for c in cache.values() if c["ok"] > 0)
    print("完成：%d 条线路已测速，其中 %d 条可播" % (len(cache), alive))


if __name__ == "__main__":
    main()
