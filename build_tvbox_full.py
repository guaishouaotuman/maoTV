#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成 TVBoxOSC 完整配置：以点播单仓配置为主体，注入直播 lives。

原因：TVBoxOSC 官方原版的「配置地址」入口要解析完整 JSON（含 sites），
只有 lives 的配置会被判为无效 → 电视端拉取不到源。合一的完整配置
（sites + lives）一个地址通吃直播与点播，所有 TVBox 系版本都能用。

输出英文文件名 output/tvbox_full.json，镜像地址无需 URL 编码。
纯直播版 output/tvbox_live.json 仍保留，供只需直播的版本使用。
纯标准库，Python 3.8+。
"""
import argparse
import json
import os
from datetime import datetime, timedelta, timezone

CST = timezone(timedelta(hours=8))


def log(msg):
    print("[%s] %s" % (datetime.now(CST).strftime("%H:%M:%S"), msg), flush=True)


def main():
    ap = argparse.ArgumentParser(description="合并点播单仓 + 直播 lives 为 TVBoxOSC 完整配置")
    ap.add_argument("--vod", default="vod/output/单仓聚合.json", help="点播单仓配置")
    ap.add_argument("--live", default="output/tvbox_live.json", help="直播 lives 配置")
    ap.add_argument("--out", default="output/tvbox.json",
                    help="输出完整配置（tvbox.json 为新文件名，避开 jsDelivr 对旧文件的缓存）")
    args = ap.parse_args()

    # 读直播 lives
    try:
        with open(args.live, encoding="utf-8") as f:
            live = json.load(f)
    except Exception as e:
        log("错误: 读取直播配置失败 %s" % e)
        return 1
    lives = live.get("lives", [])
    if not lives:
        log("错误: lives 为空，终止")
        return 1
    n_ch = sum(len(g.get("channels", [])) for g in lives)

    # 读点播单仓配置作为主体
    cfg = {}
    if os.path.exists(args.vod):
        try:
            with open(args.vod, encoding="utf-8") as f:
                cfg = json.load(f)
            log("载入点播主体: %d sites" % len(cfg.get("sites", [])))
        except Exception as e:
            log("点播主体解析失败，将降级为直播专用完整配置: %s" % e)
            cfg = {}
    else:
        log("未找到点播主体 %s，降级为直播专用完整配置" % args.vod)

    # 注入直播 lives（覆盖点播源自带的零散 lives）
    cfg["lives"] = lives
    # 补齐 TVBox 解析所需的最小字段
    for key, default in [("name", "maoTV"), ("sites", []), ("parses", []), ("flags", [])]:
        cfg.setdefault(key, default)

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")

    # 新版 lives 是 proxy:// 经典格式或远程 m3u 引用（每条线路可切换），
    # 旧版是内嵌 group/channels
    s = json.dumps(lives, ensure_ascii=False)
    if "proxy://" in s:
        kind = "proxy 经典格式"
    elif all("url" in g for g in lives):
        kind = "远程m3u引用"
    else:
        kind = "内嵌 channels"
    log("完成: %s (%d 点播站点 / %d 条直播线路[%s], %d 字节)" % (
        args.out, len(cfg.get("sites", [])), len(lives), kind,
        os.path.getsize(args.out)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
