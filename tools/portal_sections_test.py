"""门户源板块内容实测：切换首页站源 → 逐个板块点击 → 计时 + 截图。

用法：python tools/portal_sections_test.py <源名> <板块1,板块2,...>
需要 adb daemon 保活（本环境会杀后台 daemon）。
"""
import subprocess, time, os, re, sys, json

ADB = r'D:\Program Files\LDPlayer9\adb.exe'
OUT = 'C:/Users/12492/WorkBuddy/2026-12-02-19-29-38/maoTV/reports/local_test/portal/'
srv = subprocess.Popen([ADB, 'server'], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
time.sleep(2)


def adb(a, t=60):
    p = subprocess.run([ADB, '-s', 'emulator-5554'] + a, capture_output=True, timeout=t)
    return (p.stdout.decode('utf-8', 'replace') + p.stderr.decode('utf-8', 'replace')).strip()


def dump():
    adb(['shell', 'uiautomator', 'dump', '/sdcard/ui.xml'])
    return adb(['shell', 'cat', '/sdcard/ui.xml'])


def shot(p):
    adb(['shell', 'screencap', '-p', '/sdcard/ptz.png'])
    adb(['pull', '/sdcard/ptz.png', p])


def tap_text(text, ui=None):
    ui = ui or dump()
    m = re.search(r'<node[^>]*text="([^"]*' + re.escape(text) + r'[^"]*)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', ui)
    if not m:
        return False
    g = m.groups()
    x = list(map(int, g[-4:]))
    adb(['shell', 'input', 'tap', str((x[0] + x[2]) // 2), str((x[1] + x[3]) // 2)])
    return True


def main():
    src = sys.argv[1]
    navs = sys.argv[2].split(',') if len(sys.argv) > 2 else []
    os.makedirs(OUT, exist_ok=True)

    # 回首页 → 设置 → 首页站源
    for _ in range(4):
        adb(['shell', 'input', 'keyevent', '4']); time.sleep(1)
        if '主页' in re.findall(r'text="([^"]+)"', dump()):
            break
    tap_text('设置'); time.sleep(2)
    tap_text('首页站源'); time.sleep(2)
    ui = dump()
    if not tap_text(src, ui):
        print('SOURCE NOT FOUND', src, re.findall(r'text="([^"]+)"', ui)[:30])
        return
    time.sleep(3)
    # 返回首页
    adb(['shell', 'input', 'keyevent', '4']); time.sleep(3)
    adb(['shell', 'input', 'keyevent', '4']); time.sleep(5)

    ui = dump()
    texts = re.findall(r'text="([^"]+)"', ui)
    print('HOME', texts[:15], flush=True)
    # 首页板块列表（导航）：取"主页"之后、"历史"之前的文本
    home_navs = []
    if '主页' in texts and '历史' in texts:
        home_navs = texts[texts.index('主页') + 1:texts.index('历史')]
    if not navs:
        navs = home_navs
    print('NAVS', navs, flush=True)

    results = []
    for nav in navs:
        ui = dump()
        m = re.search(r'<node[^>]*text="' + re.escape(nav) + r'"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', ui)
        if not m:
            print(nav, 'NOT FOUND', flush=True)
            results.append({'nav': nav, 'found': False})
            continue
        x = list(map(int, m.groups()))
        t0 = time.time()
        adb(['shell', 'input', 'tap', str((x[0] + x[2]) // 2), str((x[1] + x[3]) // 2)])
        time.sleep(3)  # 板块加载观察窗口
        elapsed = round(time.time() - t0, 1)
        p = OUT + f'{src}_{nav}.png'
        shot(p)
        size = os.path.getsize(p)
        print(nav, 't', elapsed, 'size', size, flush=True)
        results.append({'nav': nav, 'found': True, 'seconds': elapsed, 'size': size})
        adb(['shell', 'input', 'keyevent', '4']); time.sleep(1)
    json.dump(results, open(OUT + f'{src}_sections.json', 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    srv.terminate()


if __name__ == '__main__':
    main()
