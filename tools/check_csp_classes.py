#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""csp 类名门禁（P0-1）：核对点播配置里每个 csp_* 站点指向的 Java spider 类，
是否真实存在于仓库 jar 的 classes.dex 中。

TVBox/FongMi 的 type3 + api=csp_Xxx 会在内置 jar 里找 com.github.catvod.spider.Xxx。
类不存在 → 该站点加载必失败（表现为「点开没数据」）。实测 v21：362 个 csp 站点里
274 个既无内置类名、又无自带外部 jar，属于当前配置下必然失败的坏源。

设计原则（严格遵守项目铁律）：
  - 先隔离不硬删：本工具只产出隔离清单 output/csp_quarantine.json，不改主配置。
  - 灰区保护：带 jar 字段（自带外部 jar）的站点一律不隔离，仅标记 suspicious，交人工核实。
  - 基线 diff：只有「新增坏类」才让 CI 失败；已确认的存量不计入失败（避免误伤）。

用法：
  python tools/check_csp_classes.py                       # 检查 output/vod_fongmi_v21.json
  python tools/check_csp_classes.py <config.json>         # 指定配置
  python tools/check_csp_classes.py --ci                  # CI 模式：新增坏类退出码 1
  python tools/check_csp_classes.py --refresh-jars        # 重建 jar 类名缓存

产物：
  output/csp_quarantine.json   隔离清单（bad/suspicious/ok 明细 + 基线）
  reports/csp_class_check.md   可读报告

依赖：仅 Python 标准库（zipfile + re 直接解析 dex 字符串，不依赖 unzip/strings）。
"""
import datetime
import io
import json
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JAR_DIRS = [
    os.path.join(ROOT, 'vodlib', 'libs', 'jar'),
    os.path.join(ROOT, 'vodlib', 'vodlib', 'libs', 'jar'),
    os.path.join(ROOT, 'vodlib'),          # vox.jar 等
]
JAR_CLASS_RE = re.compile(rb'com/github/catvod/spider/([A-Za-z0-9_$]+)')
CACHE = os.path.join(ROOT, 'config', 'jar_classes.json')
DEFAULT_CFG = os.path.join(ROOT, 'output', 'vod_fongmi_v21.json')
QUARANTINE = os.path.join(ROOT, 'output', 'csp_quarantine.json')
REPORT = os.path.join(ROOT, 'reports', 'csp_class_check.md')


def extract_classes_from_jars():
    """从所有 jar 的 classes.dex 提取 spider 类名（唯一集合）。"""
    classes = set()
    per_jar = {}
    seen_jars = set()
    for d in JAR_DIRS:
        if not os.path.isdir(d):
            continue
        for fn in os.listdir(d):
            if not fn.lower().endswith('.jar'):
                continue
            p = os.path.join(d, fn)
            key = os.path.basename(p)
            if key in seen_jars:       # 同名 jar（如 Panda.jar/P4.jar 同内容）去重
                continue
            # 跳过非 zip 的空壳/损坏文件（如下载失败的 404 文本），静默忽略
            if not zipfile.is_zipfile(p):
                continue
            seen_jars.add(key)
            try:
                with zipfile.ZipFile(p) as z:
                    blob = b''.join(z.read(n) for n in z.namelist() if n.endswith('.dex'))
                cs = set(m.decode('ascii') for m in JAR_CLASS_RE.findall(blob))
                per_jar[key] = sorted(cs)
                classes |= cs
            except Exception as e:
                per_jar[key] = []
                print(f'  [WARN] 读取 {key} 失败: {e}', file=sys.stderr)
    return sorted(classes), per_jar


def load_classes(refresh=False):
    if not refresh and os.path.isfile(CACHE):
        try:
            return json.load(open(CACHE, encoding='utf-8'))['classes']
        except Exception:
            pass
    classes, per_jar = extract_classes_from_jars()
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    json.dump({'generated': datetime.date.today().isoformat(),
               'per_jar': per_jar, 'classes': classes},
              open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    return classes


def classify(config_path, classes):
    d = json.load(open(config_path, encoding='utf-8'))
    sites = d.get('sites', [])
    class_set = set(classes)
    ok, suspicious, bad = [], [], []
    for idx, s in enumerate(sites):
        api = str(s.get('api', ''))
        if not api.startswith('csp_'):
            continue
        cls = api[4:]
        entry = {'idx': idx, 'key': s.get('key'), 'name': s.get('name'),
                 'api': api, 'class': cls, 'searchable': s.get('searchable', 0)}
        if cls in class_set:
            entry['reason'] = '类名存在于内置 jar'
            ok.append(entry)
        elif s.get('jar'):
            entry['reason'] = '自带外部 jar，类名待真机核实（灰区不隔离）'
            entry['jar'] = str(s['jar'])[:120]
            suspicious.append(entry)
        else:
            entry['reason'] = '内置 jar 无此类且无自带 jar → 当前配置下必然加载失败'
            bad.append(entry)
    return {'total_sites': len(sites), 'csp_sites': len(ok) + len(suspicious) + len(bad),
            'ok': ok, 'suspicious': suspicious, 'bad': bad}


def main():
    args = [a for a in sys.argv[1:]]
    ci_mode = '--ci' in args
    refresh = '--refresh-jars' in args
    args = [a for a in args if not a.startswith('--')]
    cfg = args[0] if args else DEFAULT_CFG

    print(f'=== csp 类名门禁 ===\n配置: {cfg}')
    classes = load_classes(refresh=refresh)
    print(f'内置 jar spider 类: {len(classes)} 个')
    r = classify(cfg, classes)
    print(f"站点总数 {r['total_sites']}，csp 站点 {r['csp_sites']}")
    print(f"  OK（类名存在）      : {len(r['ok'])}")
    print(f"  灰区（自带jar待核实）: {len(r['suspicious'])}")
    print(f"  坏源（应隔离）      : {len(r['bad'])}")

    # 基线 diff：读取旧清单里的 bad api 集合
    old_bad = set()
    if os.path.isfile(QUARANTINE):
        try:
            old_bad = set(json.load(open(QUARANTINE, encoding='utf-8')).get('bad_apis', []))
        except Exception:
            pass
    new_bad = set(e['api'] for e in r['bad'])
    added = sorted(new_bad - old_bad)
    removed = sorted(old_bad - new_bad)

    out = {
        'generated': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'config': os.path.relpath(cfg, ROOT),
        'jar_class_count': len(classes),
        'summary': {'total_sites': r['total_sites'], 'csp_sites': r['csp_sites'],
                    'ok': len(r['ok']), 'suspicious': len(r['suspicious']), 'bad': len(r['bad'])},
        'bad_apis': sorted(new_bad),
        'added_since_baseline': added,
        'removed_since_baseline': removed,
        'bad': r['bad'],
        'suspicious': r['suspicious'],
        'note': 'bad=内置jar无类且无自带jar，建议隔离（先隔离不硬删）；suspicious=自带外部jar，待真机核实，勿自动隔离。',
    }
    os.makedirs(os.path.dirname(QUARANTINE), exist_ok=True)
    json.dump(out, open(QUARANTINE, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

    # 报告
    md = [f"# csp 类名门禁报告（{out['generated']}）", '',
          f"- 配置：`{out['config']}`",
          f"- 内置 jar spider 类：**{len(classes)}** 个",
          f"- csp 站点：**{r['csp_sites']}**（OK {len(r['ok'])} / 灰区 {len(r['suspicious'])} / 坏源 {len(r['bad'])}）",
          f"- 较基线新增坏类：**{len(added)}**", '',
          '## 判定依据', '`type3 + api=csp_Xxx` 需在 jar 找到 `com.github.catvod.spider.Xxx`；找不到即加载必失败。', '',
          '## 坏源清单（建议隔离，先隔离不硬删）', '',
          '| 站点 | api | 搜索 | 原因 |', '|---|---|---|---|']
    for e in r['bad']:
        md.append(f"| {e['name']} | `{e['api']}` | {e['searchable']} | {e['reason']} |")
    md += ['', '## 灰区（自带外部 jar，待真机核实，**勿自动隔离**）', '',
           '| 站点 | api | jar |', '|---|---|---|']
    for e in r['suspicious']:
        md.append(f"| {e['name']} | `{e['api']}` | {e.get('jar', '')} |")
    if added:
        md += ['', '## ⚠ 新增坏类（相对基线）', ''] + [f"- `{a}`" for a in added]
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    io.open(REPORT, 'w', encoding='utf-8', newline='\n').write('\n'.join(md) + '\n')

    print(f'\n隔离清单: {QUARANTINE}\n报告: {REPORT}')
    if ci_mode and added:
        print(f'\n[CI FAIL] 新增 {len(added)} 个坏类，请核实后再发布: {added[:10]}', file=sys.stderr)
        sys.exit(1)
    print('\n[PASS]' if not added else '\n[WARN] 存量坏源已记录，未新增')


if __name__ == '__main__':
    main()
