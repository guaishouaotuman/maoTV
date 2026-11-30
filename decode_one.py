# -*- coding: utf-8 -*-
"""单条线路解码检查器（子进程隔离版）。

用法：python decode_one.py <url>
输出 JSON 到 stdout：{"ok": bool, "ms": float, "note": str}
被 sort_lines_v4.py 以子进程方式调用，卡死的流由父进程超时强杀。
"""
import json
import re
import socket
import sys
import time

import av
import av.logging

av.logging.set_level(av.logging.PANIC)


def probe(url, timeout=7):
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
            return {"ok": False, "ms": 0.0, "note": "无帧"}
        return {"ok": True, "ms": round(time.time() - t0, 2),
                "note": "%dx%d" % (fr.width, fr.height)}
    except Exception as e:
        return {"ok": False, "ms": 0.0, "note": type(e).__name__}


if __name__ == "__main__":
    url = sys.argv[1]
    try:
        r = probe(url)
    except Exception as e:
        r = {"ok": False, "ms": 0.0, "note": "outer:" + type(e).__name__}
    sys.stdout.write(json.dumps(r, ensure_ascii=False))
    sys.stdout.flush()
