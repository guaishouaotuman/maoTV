# -*- coding: utf-8 -*-
"""为指定分组/频道抓取「每频道第一条线路」的首帧，生成台标拼版图供人工核对。

用法：python verify_by_group.py <m3u> <分组,分组> [输出目录] [每行张数]
"""
import os
import re
import sys

import av
import av.logging

av.logging.set_level(av.logging.PANIC)

m3u = sys.argv[1]
groups = sys.argv[2].split(",")
OUT = sys.argv[3] if len(sys.argv) > 3 else "vf_grp"
PER = int(sys.argv[4]) if len(sys.argv) > 4 else 6

recs = []
cur = None
for raw in open(m3u, encoding="utf-8", errors="replace"):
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

jobs = [r for r in recs if r["g"] in groups and r["u"]]
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "_result.txt"), "w", encoding="utf-8")
def log(*a):
    msg = " ".join(str(x) for x in a)
    LOG.write(msg + "\n"); LOG.flush()
    print(msg)
log("待验证频道 %d 个" % len(jobs))
ok = 0
for i, r in enumerate(jobs, 1):
    u = r["u"][0]
    safe = re.sub(r"[^\w一-鿿-]", "_", r["d"])[:24]
    try:
        c = av.open(u, options={"ssl_verify": "0", "timeout": "9000000"}, timeout=8)
        st = c.streams.video[0]
        st.thread_type = "AUTO"
        fr = None
        for f in c.decode(st):
            fr = f
            break
        if fr is None:
            log("  %-26s NO-FRAME" % r["d"][:26])
            c.close()
            continue
        fr.to_image().save(os.path.join(OUT, "%02d_%s.jpg" % (i, safe)), quality=82)
        ok += 1
        log("  %02d %-26s %s %dx%d" % (i, r["d"][:26], st.codec_context.name,
                                    fr.width, fr.height))
        c.close()
    except Exception as e:
        log("  %02d %-26s FAIL %s" % (i, r["d"][:26], type(e).__name__))
log("成功 %d/%d" % (ok, len(jobs)))
