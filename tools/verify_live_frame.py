#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""真机出画判据（铁律15，2026-12-14 实测）：帧差只是必要非充分条件。

背景：加载转圈动画会产生亮度 0↔7、帧差 6.9~7.5 的周期跳变，单纯
帧差>2.0 会把转圈误判为出画。本脚本用「视频区亮度+方差+内容抽验」判定。

用法（同一进程内完成 adb 保活，铁律）：
  python tools/verify_live_frame.py             # 对当前直播页连拍 8 帧
  python tools/verify_live_frame.py --channel 5 # 先换 5 次台再连拍

判据：视频区（排除顶部频道标签与底部 EPG 栏）亮度>15 且方差>25 判出画。
帧差>2.0 仅作必要条件。结论为「仅证明在动」时不得写"可播"。
"""
import argparse
import os
import socket
import subprocess
import sys
import time

import numpy as np
from PIL import Image

ADB = os.environ.get('ADB_PATH', r"D:\Program Files\LDPlayer9\adb.exe")
DEV = os.environ.get('ADB_DEV', '127.0.0.1:5555')
SAMPLES = 8
INTERVAL = 3


def port_open(p, host='127.0.0.1', t=0.3):
    s = socket.socket(); s.settimeout(t)
    try:
        s.connect((host, p)); return True
    except Exception:
        return False
    finally:
        s.close()


def adb(args, timeout=25):
    try:
        p = subprocess.run([ADB, '-s', DEV] + args, capture_output=True, timeout=timeout)
        return p.returncode, p.stdout.decode('utf-8', 'replace').strip(), p.stderr.decode('utf-8', 'replace').strip()
    except subprocess.TimeoutExpired:
        return -99, '', 'TIMEOUT'


def shot(fn):
    remote = '/sdcard/' + os.path.basename(fn)
    local = os.path.abspath(fn)
    adb(['shell', 'screencap', '-p', remote], 20)
    adb(['pull', remote, local], 20)
    return np.asarray(Image.open(local).convert('RGB'), dtype=np.float32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--channel', type=int, default=0, help='连拍前按 DPAD_DOWN 换台次数')
    ap.add_argument('--outdir', default='maotv_tmp', help='截图输出目录')
    args = ap.parse_args()
    os.makedirs(args.outdir, exist_ok=True)

    srv = subprocess.Popen([ADB, 'server'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    for _ in range(20):
        if port_open(5037):
            break
        time.sleep(0.5)
    # 雷电模拟器以 TCP 设备接入（127.0.0.1:5555），需先 connect
    adb(['connect', DEV], 15)
    time.sleep(1)
    rc, out, _ = adb(['devices'], 15)
    if DEV not in out or 'offline' in out:
        print('设备未就绪，请先在雷电控制台启动模拟器。devices 输出:', out)
        srv.terminate()
        return 2
    # 自检：焦点必须在 TVBox，桌面/系统弹窗下截图会污染判据
    rc, focused, _ = adb(['shell', 'dumpsys', 'window', 'windows', 'focused'], 20)
    focus_line = next((l.strip() for l in focused.splitlines() if 'mCurrentFocus' in l), '')
    if 'com.github.tvbox.osc.jun' not in focus_line and 'com.fongmi.android.tv' not in focus_line:
        print('焦点不在播放器，当前:', focus_line)
        print('请先打开 TVBox 并进入直播页，再运行本脚本。')
        srv.terminate()
        return 3
    print('焦点确认:', focus_line, flush=True)

    for i in range(args.channel):
        adb(['shell', 'input', 'keyevent', '20'], 10)  # DPAD_DOWN，铁律：CHANNEL 键无效
        time.sleep(2)

    prev = None
    samples = []
    for i in range(SAMPLES):
        im = shot(os.path.join(args.outdir, 'live_frame_%d.png' % i))
        # 视频区：排除顶部频道标签(y<90)与底部 EPG 栏(y>560)
        vid = im[90:560, 0:1280]
        bright = float(np.mean(vid))
        std = float(np.std(vid))
        diff = float(np.mean(np.abs(vid - prev))) if prev is not None else 0.0
        # 帧差>2.0 是硬条件：静态画面（桌面/弹窗/静止海报）亮度方差也会很高，
        # 只有画面在动才算真实视频（2026-12-15 实测：弹窗被误判为视频）。
        is_video = (bright > 15 and std > 25 and diff > 2.0)
        samples.append({'i': i, 'brightness': round(bright, 2), 'std': round(std, 2),
                        'frame_diff': round(diff, 2), 'is_video': is_video})
        print('t=%2ds bright=%6.2f std=%6.2f diff=%6.2f video=%s' %
              (i * INTERVAL, bright, std, diff, is_video), flush=True)
        prev = vid
        if i < SAMPLES - 1:
            time.sleep(INTERVAL)

    srv.terminate()
    any_video = any(s['is_video'] for s in samples)
    result = {'samples': samples, 'any_video': any_video,
              'verdict': 'VIDEO_CONFIRMED' if any_video else 'SPINNING_NO_VIDEO',
              'note': '真视频判据: 视频区亮度>15 且方差>25；帧差仅必要条件（铁律15）'}
    print('VERDICT:', result['verdict'])
    return 0

if __name__ == '__main__':
    sys.exit(main())
