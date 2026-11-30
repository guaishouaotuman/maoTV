# -*- coding: utf-8 -*-
"""抓取指定 m3u 各线路的首帧并保存为 jpg，用于人工核对频道身份。"""
import os
import sys
import time

import av
import av.logging

av.logging.set_level(av.logging.ERROR)

OUT = sys.argv[1] if len(sys.argv) > 1 else "vf"
urls = []
for line in open(sys.argv[2], encoding="utf-8"):
    line = line.strip()
    if line and not line.startswith("#"):
        urls.append(line)

os.makedirs(OUT, exist_ok=True)
for i, u in enumerate(urls, 1):
    name = "L%d" % i
    t = time.time()
    try:
        c = av.open(u, options={"ssl_verify": "0", "timeout": "12000000"}, timeout=15)
        st = c.streams.video[0]
        st.thread_type = "AUTO"
        fr = None
        for f in c.decode(st):
            fr = f
            break
        if fr is None:
            print("%-5s no-frame  %s" % (name, u[:70]))
            c.close()
            continue
        fn = os.path.join(OUT, "%s.jpg" % name)
        fr.to_image().save(fn, quality=85)
        print("%-5s %-9s %dx%d  first=%.1fs  %s" % (
            name, st.codec_context.name, fr.width, fr.height, time.time() - t, fn))
        c.close()
    except Exception as e:
        print("%-5s FAIL %-18s %s" % (name, type(e).__name__, u[:60]))
