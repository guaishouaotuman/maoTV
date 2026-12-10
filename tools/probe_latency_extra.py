#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""补测 latency_probe 未覆盖的 type=1 源，供源报告引用。输出 JSON 证据文件。"""
import json
import os
import subprocess
import time
import urllib.parse

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = "okhttp/3.12.0"
WORDS = ["哪吒", "庆余年", "花儿与少年"]


def curl(u, t=20):
    a = ["curl", "-sSL", "-A", UA, "-m", str(t), "--connect-timeout", "8",
         "-w", "\n__C__%{http_code}|%{time_total}", u]
    try:
        p = subprocess.run(a, capture_output=True, timeout=t + 6)
    except Exception:
        return 0, 0.0, b""
    o = p.stdout
    i = o.rfind(b"\n__C__")
    if i < 0:
        return 0, 0.0, b""
    m = o[i + 6:].decode().split("|")
    return int(m[0]), float(m[1]), o[:i]


def main():
    d = json.load(open(os.path.join(HERE, "output/vod_fongmi_v40.json"), encoding="utf-8"))
    # 仅测 latency_probe 未覆盖的 type=1
    covered = {"⚡ 索尼资源", "⚡ 非凡影视", "⚡ 淘片采集", "⚡ 魔都资源", "⚡ 爬虫",
               "⚡ 樱花资源", "⚡ 豪华资源", "⚡ 火狐采集", "⚡ 金鹰资源", "⚡ 速播资源"}
    targets = [s for s in d["sites"] if s.get("type") == 1 and s["name"] not in covered]
    print("待补测:", [s["name"] for s in targets])

    out = {}
    for s in targets:
        api = s["api"]
        times, hits, notes = [], 0, []
        for w in WORDS:
            u = api + ("&" if "?" in api else "?") + "ac=detail&wd=" + urllib.parse.quote(w)
            code, sec, body = curl(u)
            times.append(sec)
            try:
                j = json.loads(body.decode("utf-8", "ignore"))
                lst = j.get("list") or []
                h = sum(1 for x in lst if w in (x.get("vod_name") or ""))
                hits += 1 if h else 0
                notes.append(f"{w}:{h}")
            except Exception:
                notes.append(f"{w}:解析失败(HTTP{code})")
            time.sleep(0.6)
        times.sort()
        med = int(times[len(times) // 2] * 1000)
        out[s["name"]] = {"ms": med, "hits": f"{hits}/3", "detail": " ".join(notes),
                          "api": api}
        print(f"  {s['name']:<16} {med}ms {hits}/3 {notes}")

    p = os.path.join(HERE, "reports/latency_extra_20261211.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"date": time.strftime("%Y-%m-%d"), "words": WORDS, "result": out},
                  f, ensure_ascii=False, indent=1)
    print("已写入", p)


if __name__ == "__main__":
    main()
