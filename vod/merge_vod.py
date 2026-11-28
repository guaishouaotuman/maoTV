#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
点播源聚合器（TVBox / 影视仓 / OK影视）：
拉取多个配置源 -> 清洗解析 -> 展开多仓订阅 -> 站点去重合并
-> 输出「单仓聚合.json」+「多仓订阅.json」+ 统计报告。

与直播源（m3u）不同，点播配置是 JSON，且常见坑：
    - 文件头带 // 注释（需剔除）
    - JSON 内含未转义控制字符（需 strict=False）
    - 中文域名（需 punycode 编码后才能请求）
    - 单仓（顶层 sites）与多仓订阅（顶层 urls）两种格式
脚本已逐一处理。测活以「源可达 + 可解析 + 站点数>0」为准
（点播站点 API 形态各异、依赖 spider jar，无法统一逐个探测）。

用法:
    python merge_vod.py
    python merge_vod.py --config sources.json --out-dir output --workers 8
    python merge_vod.py --no-probe        # 不做可达性检查，直接用缓存/首次结果
纯标准库，Python 3.8+。
"""

import argparse
import concurrent.futures
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta

CST = timezone(timedelta(hours=8))
UA = "Mozilla/5.0 (Linux; Android 10) TVBox Config Aggregator/1.0"


def log(msg):
    print("[%s] %s" % (datetime.now(CST).strftime("%H:%M:%S"), msg), flush=True)


def cooldown_over(src, now):
    until = src.get("disabled_until")
    if not until:
        return True
    try:
        return datetime.strptime(until, "%Y-%m-%d").date() <= now.date()
    except Exception:
        return True


def update_source_health(src, err, parsed, now):
    """成功清零失败次数；连续失败 3 次自动停用 3 天后重试。"""
    sites = len(parsed.get("sites", [])) if parsed and "sites" in parsed else (
        len(parsed.get("urls", [])) if parsed else 0)
    # 用缓存兜底视为不健康，避免长期依赖过期配置
    if parsed and not (err or "").startswith("CACHE") and sites > 0:
        src["fail_count"] = 0
        src["last_ok"] = now.strftime("%Y-%m-%d")
        src["last_check"] = src["last_ok"]
        src["enabled"] = True
        src.pop("disabled_until", None)
        return True
    src["fail_count"] = int(src.get("fail_count", 0)) + 1
    src["last_check"] = now.strftime("%Y-%m-%d")
    if src["fail_count"] >= 3:
        src["enabled"] = False
        src["disabled_until"] = (now + timedelta(days=3)).strftime("%Y-%m-%d")
        src["fail_count"] = 0
        return False
    return True


def save_config(path, cfg):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
        f.write("\n")


# ---------------------------------------------------------------------------
# 拉取与清洗
# ---------------------------------------------------------------------------

def punycode_url(url):
    """把 URL 里的中文域名转成 punycode，避免 DNS 解析失败。"""
    try:
        parts = urllib.parse.urlsplit(url)
        host = parts.hostname or ""
        if not any(ord(c) > 127 for c in host):
            return url
        ascii_host = host.encode("idna").decode("ascii")
        netloc = ascii_host
        if parts.port:
            netloc += ":%d" % parts.port
        return urllib.parse.urlunsplit((parts.scheme, netloc, parts.path, parts.query, parts.fragment))
    except Exception:
        return url


def strip_comments(text):
    """剔除行首 // 注释（保留 URL 中的 http://）。"""
    lines = [ln for ln in text.splitlines() if not re.match(r"^\s*//", ln)]
    # 兼容整行 /* */ 注释
    lines = [ln for ln in lines if not re.match(r"^\s*/\*.*\*/\s*$", ln)]
    return "\n".join(lines)


def parse_config(text):
    """解析配置为 dict；兼容注释与控制字符。返回 (config, err)。"""
    clean = strip_comments(text.lstrip("\ufeff"))
    try:
        return json.loads(clean, strict=False), None
    except Exception as e:
        return None, "%s: %s" % (type(e).__name__, str(e)[:70])


def http_get(url, timeout=25):
    req = urllib.request.Request(punycode_url(url), headers={
        "User-Agent": UA,
        "Accept": "*/*",
    })
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read(12 * 1024 * 1024)


def fetch_one(src, timeout, cache_dir):
    """尝试源的所有 url，取第一个能解析出内容的。返回 (cfg, used_url, err)。"""
    name = src.get("name", src.get("id", "?"))
    urls = src.get("urls", [])
    errs = []
    for url in urls:
        try:
            data = http_get(url, timeout)
            text = data.decode("utf-8", errors="replace")
            cfg, err = parse_config(text)
            if err:
                errs.append("%s -> %s" % (url[:40], err))
                continue
            if not isinstance(cfg, dict):
                errs.append("%s -> 非对象" % url[:40])
                continue
            # 必须是单仓(sites)或多仓(urls)
            if "sites" in cfg or "urls" in cfg:
                return cfg, url, None
            errs.append("%s -> 无 sites/urls" % url[:40])
        except urllib.error.HTTPError as e:
            errs.append("%s -> HTTP %d" % (url[:40], e.code))
        except Exception as e:
            errs.append("%s -> %s" % (url[:40], str(e)[:45]))
    # 全部失败：尝试缓存
    sid = src.get("id", "")
    cache_file = os.path.join(cache_dir, sid + ".json") if cache_dir else ""
    if cache_file and os.path.exists(cache_file):
        try:
            with open(cache_file, encoding="utf-8") as f:
                cfg = json.load(f)
            if isinstance(cfg, dict) and ("sites" in cfg or "urls" in cfg):
                return cfg, "缓存", "CACHE: " + "; ".join(errs[:2])
        except Exception:
            pass
    return None, None, "; ".join(errs[:3]) or "无可用地址"


# ---------------------------------------------------------------------------
# 合并
# ---------------------------------------------------------------------------

def expand_multi(cfg, seen=None):
    """若为多仓订阅(顶层 urls)，展开其中的子单仓配置。返回单仓配置列表。"""
    seen = seen or set()
    if "urls" in cfg and "sites" not in cfg:
        out = []
        for item in cfg.get("urls", []):
            if not isinstance(item, dict):
                continue
            url = item.get("url", "")
            if not url or url in seen:
                continue
            seen.add(url)
            try:
                data = http_get(url, 15)
                sub, err = parse_config(data.decode("utf-8", errors="replace"))
                if sub and isinstance(sub, dict) and "sites" in sub:
                    out.append(sub)
            except Exception:
                continue
        return out
    return [cfg]


# 网盘/磁力/工具类站点特征：这类站点需要用户配置 token/cookie，设置麻烦，
# 且多为搜索聚合而非直接高清播放源。按 api 的 csp_ 类名 + 名称特征精确剔除，
# 避免误杀真正的影视采集站（标准 http CMS 接口默认保留）。
PAN_API_RE = re.compile(
    r"(?i)(pan|alist|duopan|quark|xunlei|thunder|p115|ucshare|alishare|pikpak|"
    r"samba|seedhub|wobg|wogg|mydrive|mypan|myali|mybaidu|myuc|myxunlei|"
    r"pansou|pansearch|misou|mipan|libvio|kuaikes|renren|fourkzn|dovx|zhaozy|"
    r"xiaozhitiao|yiso|upyun|funletu|gitcafe|kks|uus|tgypan|panhj|shequ123|"
    r"psfish|psdju|aweom|macCMS|115share|quarkpanso|panta|xpanpan|yunpan|"
    r"eighteight|pikasou|hunhepan|miaosou|danpan|qianfan|yunso|panyq|kungsou|"
    r"configguard|sixv|xyqhiker|xbps|panda)")
PAN_NAME_RE = re.compile(
    r"(网盘|云盘|盘搜|盘Se|盘她|盘他|盘友|磁力|种子|"
    r"阿里|夸克|迅雷|115|UC|天翼|123盘|我的盘|设置|Token|登录|"
    r"Alist|AList|alist|Duopan|秒搜|混合盘|LIBVIO|皮卡搜|盘迷|"
    r"分享\[jar\]|分享\[js\]|我配置)")


def is_pan_site(site):
    """判断是否网盘/磁力/工具类站点（需 token，设置麻烦）或配置中心模块。"""
    api = str(site.get("api", "") or "")
    name = str(site.get("name", "") or "")
    # 白名单：用户要求保留夸克、UC 两类网盘源（社区常用、免复杂配置）。
    # 只放行这两个类别的代表站点，其余网盘/磁力/工具站仍剔除。
    KEEP_PAN = ("夸克", "quark", "优囍", "优熙", "myquark", "myuc",
                "uc分享", "ucshare", "｜uc", "┃uc", "uc┃", "type=uc")
    if any(k in (name + " " + api).lower() for k in KEEP_PAN):
        # 仍需排除配置中心模块
        if not re.search(r"(?i)(配置中心|配置\|中心)", name):
            return False
    # 配置中心模块：加载外部配置(多为已删的网盘源)，点进去一堆失效入口，清理掉
    if re.search(r"(?i)(配置中心|配置\|中心|配置接口|分享配置)", name) or \
            re.search(r"(?i)csp_(Config|ConfigCenter|AAConfigAmns)", api):
        return True
    # 标准 http CMS 采集接口默认保留，除非名称明确是网盘/工具
    if api.startswith("http") and not PAN_NAME_RE.search(name):
        return False
    return bool(PAN_API_RE.search(api) or PAN_NAME_RE.search(name))


def dedup_sites(all_sites, prefix_map):
    """按 key 归一化去重：同 key 只保留一条，优先保留字段更完整的站点。

    同时过滤网盘/磁力/工具类站点（需 token/cookie，设置麻烦），
    只保留可直接播放的高清影视采集站。标准 http CMS 接口默认保留。
    """
    seen = {}
    result = []
    skipped_pan = 0
    for src_id, sites in all_sites:
        for site in sites:
            if not isinstance(site, dict):
                continue
            if is_pan_site(site):
                skipped_pan += 1
                continue
            key = str(site.get("key", "") or site.get("name", "")).strip()
            if not key:
                continue
            norm = re.sub(r"\s+", "", key).lower()
            if norm not in seen:
                seen[norm] = len(result)
                result.append(dict(site))
            elif len(site) > len(result[seen[norm]]):
                # 同 key 保留字段更全的一条，避免丢掉更完整的 api/spider 信息
                result[seen[norm]] = dict(site)
    if skipped_pan:
        log("已剔除网盘/磁力/工具类站点 %d 个（需 token，设置麻烦）" % skipped_pan)
    return result


def merge_configs(configs):
    """把多个单仓配置合并成一个：sites 去重，公共字段取第一个非空。"""
    merged = {}
    all_sites = []
    list_fields = {"parses", "lives", "rules", "flags"}
    for idx, (sid, cfg) in enumerate(configs):
        for k, v in cfg.items():
            if k == "sites":
                all_sites.append((sid, v if isinstance(v, list) else []))
                continue
            if k in list_fields and isinstance(v, list):
                base = merged.setdefault(k, [])
                for item in v:
                    marker = json.dumps(item, ensure_ascii=False, sort_keys=True)
                    if marker not in [json.dumps(x, ensure_ascii=False, sort_keys=True) for x in base]:
                        base.append(item)
            elif k not in merged or merged[k] in (None, "", [], {}):
                merged[k] = v
    merged["sites"] = dedup_sites(all_sites, None)
    return merged


# ---------------------------------------------------------------------------
# 输出
# ---------------------------------------------------------------------------

def safe_name(name):
    return re.sub(r"[^\w\u4e00-\u9fff-]", "_", name)[:40]


def write_json(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write("\n")


def build_outputs(configs, base_url, out_dir, repo, id_to_name=None):
    """写各源独立配置 + 单仓聚合 + 多仓订阅。返回统计。"""
    vod_dir = os.path.join(out_dir, "vod")
    cache_dir = os.path.join(vod_dir, "cache")
    os.makedirs(cache_dir, exist_ok=True)

    single_configs = []
    multi_entries = []

    # 源 id -> 中文名，用于子源命名兜底
    id_to_name = id_to_name or {}

    for sid, cfg in configs:
        # 判断是单仓还是多仓
        if "urls" in cfg and "sites" not in cfg:
            subs = expand_multi(cfg)
            for j, sub in enumerate(subs):
                sub_id = "%s_%d" % (sid, j) if len(subs) > 1 else sid
                single_configs.append((sub_id, sub))
                write_json(os.path.join(vod_dir, "%s.json" % sub_id), sub)
                label = sub.get("name") or id_to_name.get(sid, sid)
                if len(subs) > 1:
                    label = "%s-%d" % (label, j)
                multi_entries.append({
                    "name": label,
                    "url": "%s/output/vod/%s.json" % (base_url, sub_id),
                })
        else:
            single_configs.append((sid, cfg))
            write_json(os.path.join(vod_dir, "%s.json" % sid), cfg)
            multi_entries.append({
                "name": cfg.get("name") or id_to_name.get(sid, sid),
                "url": "%s/output/vod/%s.json" % (base_url, sid),
            })
        # 缓存成功配置
        write_json(os.path.join(cache_dir, "%s.json" % sid), cfg)

    # 单仓聚合
    agg = merge_configs(single_configs)
    agg["name"] = "单仓聚合（自动生成）"
    write_json(os.path.join(out_dir, "单仓聚合.json"), agg)

    # 多仓订阅
    multi = {"urls": multi_entries}
    write_json(os.path.join(out_dir, "多仓订阅.json"), multi)

    total_sites = sum(len(v) for _, v in [(sid, c.get("sites", [])) for sid, c in single_configs])
    return {
        "single_count": len(single_configs),
        "multi_count": len(multi_entries),
        "merged_sites": len(agg.get("sites", [])),
        "raw_sites": total_sites,
    }


def write_report(stats, src_stats, out_dir, repo):
    now = datetime.now(CST).strftime("%Y-%m-%d %H:%M:%S CST")
    lines = [
        "# 点播源聚合报告",
        "",
        "- 生成时间: %s" % now,
        "- 源配置数: %d" % stats["src_total"],
        "- 成功源: %d" % stats["src_ok"],
        "- 展开后单仓数: %d" % stats["single_count"],
        "- 原始站点数: %d，去重合并后: %d" % (stats["raw_sites"], stats["merged_sites"]),
        "",
        "## 各源拉取情况",
        "",
        "| 源 | 站点数 | 使用地址 | 状态 |",
        "|---|---:|---|---|",
    ]
    for name, cnt, url, err in src_stats:
        status = "OK" if not err else ("缓存" if err.startswith("CACHE") else err[:40])
        lines.append("| %s | %d | %s | %s |" % (name, cnt, (url or "-")[:45], status))
    lines += [
        "",
        "## 订阅地址",
        "",
        "- 多仓订阅（推荐，App 内可切换各源）：",
        "  `%s/vod/output/多仓订阅.json`" % stats["base_url"],
        "- 单仓聚合（所有站点合并，开箱即用）：",
        "  `%s/vod/output/单仓聚合.json`" % stats["base_url"],
        "",
        "## 说明",
        "",
        "- 测活以「配置源可达 + 可解析 + 站点数>0」为准；点播站点 API 形态各异且依赖 spider jar，无法统一逐个探测。",
        "- 失效源会自动回退到上次成功的缓存配置，保证产物始终可用。",
        "- 所有配置来自互联网公开分享，版权归原作者，仅供学习交流。",
    ]
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "vod_report.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="vod_sources.json")
    ap.add_argument("--out-dir", default="output")
    ap.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", "guaishouaotuman/maoTV"))
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--timeout", type=int, default=25)
    ap.add_argument("--no-probe", action="store_true", help="保留参数兼容；当前始终做源级可达检查")
    ap.add_argument("--write-health", action="store_true",
                    help="把源健康度写回 vod_sources.json（自动停用失效源/到期重试）")
    args = ap.parse_args()

    repo = args.repo
    base_url = "https://raw.githubusercontent.com/%s/main" % repo

    with open(args.config, encoding="utf-8") as f:
        cfg = json.load(f)
    now = datetime.now(CST)
    for s in cfg.get("sources", []):
        # 只恢复「自动停用且冷却到期」的源；手动 enabled=false 保持停用
        if (not s.get("enabled", True) and s.get("disabled_until")
                and cooldown_over(s, now)):
            s["enabled"] = True
            s.pop("disabled_until", None)
            s["fail_count"] = 0
            log("冷却结束，重新启用源: %s" % s.get("name", s.get("id", "?")))

    sources = [s for s in cfg.get("sources", []) if s.get("enabled", True)]
    if not sources:
        log("错误: 没有启用的源")
        return 1

    vod_dir = os.path.join(args.out_dir, "vod")
    cache_dir = os.path.join(vod_dir, "cache")

    log("源配置 %d 个，开始拉取..." % len(sources))
    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(args.workers, len(sources))) as ex:
        futures = {ex.submit(fetch_one, s, args.timeout, cache_dir): s for s in sources}
        for fut in concurrent.futures.as_completed(futures):
            s = futures[fut]
            sid = s.get("id", s.get("name", "?"))
            name = s.get("name", sid)
            try:
                parsed, used_url, err = fut.result()
            except Exception as e:
                parsed, used_url, err = None, None, "%s: %s" % (type(e).__name__, str(e)[:50])
            results[sid] = (parsed, used_url, err)
            cnt = len(parsed.get("sites", [])) if parsed and "sites" in parsed else (
                len(parsed.get("urls", [])) if parsed else 0)
            log("  %s -> %s (%s)%s" % (name, cnt, used_url or "失败",
                (" [" + err[:40] + "]") if err else ""))
            if not update_source_health(s, err, parsed, now):
                log("  已自动停用该源（连续失败 3 次，3 天后重试）")

    # 组装成功配置
    src_stats = []
    configs = []
    src_ok = 0
    for s in sources:
        sid = s.get("id", s.get("name", "?"))
        name = s.get("name", sid)
        parsed, used_url, err = results.get(sid, (None, None, "未执行"))
        if parsed:
            src_ok += 1
            configs.append((sid, parsed))
            cnt = len(parsed.get("sites", [])) if "sites" in parsed else len(parsed.get("urls", []))
            src_stats.append((name, cnt, used_url, err))
        else:
            src_stats.append((name, 0, None, err))

    if not configs:
        log("错误: 所有源均失败且无缓存，终止")
        return 1

    id_to_name = {s.get("id"): s.get("name", s.get("id")) for s in sources}
    stats_out = build_outputs(configs, base_url, args.out_dir, repo, id_to_name)
    stats_out["src_total"] = len(sources)
    stats_out["src_ok"] = src_ok
    stats_out["base_url"] = base_url
    write_report(stats_out, src_stats, args.out_dir, repo)

    log("完成: 成功 %d/%d 源，展开 %d 单仓，原始 %d 站点 -> 合并 %d 站点" % (
        src_ok, len(sources), stats_out["single_count"],
        stats_out["raw_sites"], stats_out["merged_sites"]))
    log("产物: %s/单仓聚合.json, %s/多仓订阅.json" % (args.out_dir, args.out_dir))
    if args.write_health:
        save_config(args.config, cfg)
        log("已写回源健康状态到 %s" % args.config)
    return 0


if __name__ == "__main__":
    sys.exit(main())
