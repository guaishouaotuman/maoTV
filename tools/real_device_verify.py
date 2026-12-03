#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
真机 adb 会话工具（雷电模拟器）。

背景：本执行环境会在工具调用间隙清理后台进程，导致 adb start-server 起的 daemon
每次被杀。本脚本把 adb daemon 作为本进程的子进程保持存活，在同一进程内完成所有
adb 命令，结束再 terminate —— 这是真机验收能跑通的关键。

用法：
  python tools/real_device_verify.py               # 只读探测：型号/版本/分辨率/已装包
  ADB_PATH=/path/to/adb.exe python ...             # 指定 adb 路径
"""
import subprocess, socket, time, sys, json, os

ADB = r"D:\Program Files\LDPlayer9\adb.exe"

def port_open(p, host='127.0.0.1', t=0.3):
    s = socket.socket(); s.settimeout(t)
    try:
        s.connect((host, p)); return True
    except Exception:
        return False
    finally:
        s.close()

def adb(args, timeout=30):
    try:
        p = subprocess.run([ADB] + args, capture_output=True, timeout=timeout)
        return p.returncode, p.stdout.decode('utf-8','replace').strip(), p.stderr.decode('utf-8','replace').strip()
    except subprocess.TimeoutExpired as e:
        o = e.stdout.decode('utf-8','replace') if isinstance(e.stdout, bytes) else ''
        return -99, o.strip(), 'TIMEOUT'

print('STEP1 启动 adb server 子进程(前台保持)', flush=True)
srv = subprocess.Popen([ADB, 'server'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
# 等 5037 就绪
for i in range(30):
    if port_open(5037):
        print(f'  5037 READY after {i*0.5:.1f}s', flush=True); break
    time.sleep(0.5)
else:
    print('  5037 NOT READY', flush=True)

print('STEP2 devices', flush=True)
rc, out, err = adb(['devices'], 25)
print(' ', rc, repr(out), repr(err), flush=True)

dev = None
for line in out.splitlines():
    if '\tdevice' in line:
        dev = line.split('\t')[0].strip(); break
if not dev:
    # 尝试 connect
    print('STEP2b connect 5555', flush=True)
    rc, o, e = adb(['connect', '127.0.0.1:5555'], 20)
    print(' ', rc, repr(o), repr(e), flush=True)
    rc, out, err = adb(['devices'], 20)
    print(' ', rc, repr(out), repr(err), flush=True)
    for line in out.splitlines():
        if '\tdevice' in line:
            dev = line.split('\t')[0].strip(); break

print('DEV =', dev, flush=True)
if not dev:
    srv.terminate()
    sys.exit(2)

pre = ['-s', dev]
cmds = [
    ('model', ['shell', 'getprop', 'ro.product.model']),
    ('version', ['shell', 'getprop', 'ro.build.version.release']),
    ('size', ['shell', 'wm', 'size']),
    ('packages', ['shell', 'pm', 'list', 'packages', '-3']),
]
res = {}
for name, c in cmds:
    rc, o, e = adb(pre + c, 30)
    res[name] = {'rc': rc, 'out': o, 'err': e}
    print(f'--- {name} rc={rc} ---', flush=True)
    print(o[:2500], flush=True)
    if e and e != 'TIMEOUT': print('ERR:', e[:300], flush=True)

with open('maotv_tmp/adb_session_result.json', 'w', encoding='utf-8') as f:
    json.dump({'dev': dev, 'results': res}, f, ensure_ascii=False, indent=2)
print('SAVED result; terminating server', flush=True)
srv.terminate()
