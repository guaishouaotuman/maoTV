#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成 TVBox 系列配置，直播与点播分离 + 合一三种形态：

  - output/tvbox_live.json  纯直播（由 m3u_to_tvbox.py 单独生成，本脚本不覆盖）
  - output/tvbox_vod.json   纯点播（只有 sites，直播专用软件不会被 sites 干扰）
  - output/tvbox.json       合一版（sites + lives，供 TVBoxOSC 等需要完整配置的版本）

背景：直播专用软件（HTV 等）若读到带 sites 的合一配置，部分版本会识别异常
（把点播站点当频道、直播列表为空）。因此把纯点播、纯直播拆成独立入口；
合一版仅作为 TVBoxOSC 完整配置的可选入口保留。

输出英文名，镜像地址无需 URL 编码。纯标准库，Python 3.8+。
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
                    help="输出合一配置（tvbox.json 为新文件名，避开 jsDelivr 对旧文件的缓存）")
    ap.add_argument("--vod-out", default="output/tvbox_vod.json",
                    help="输出纯点播配置（只有 sites，无 lives）")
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

    # 补齐 TVBox 解析所需的最小字段
    for key, default in [("name", "maoTV"), ("sites", []), ("parses", []), ("flags", [])]:
        cfg.setdefault(key, default)

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)

    # 纯点播配置：剥离 lives，只保留 sites，供点播专用软件订阅；
    # 直播专用软件读它时不会因 sites 干扰而识别异常。
    vod_cfg = dict(cfg)
    vod_cfg.pop("lives", None)
    with open(args.vod_out, "w", encoding="utf-8") as f:
        json.dump(vod_cfg, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    log("纯点播配置: %s (%d sites, %d 字节)" % (
        args.vod_out, len(vod_cfg.get("sites", [])), os.path.getsize(args.vod_out)))

    # 合一配置：注入直播 lives（覆盖点播源自带的零散 lives）
    cfg["lives"] = lives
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
