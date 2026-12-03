# 点播源全量实测 · 小区宽带 · 2026-12-03 21:42

- 配置：`output\vod_tvbox_v28.json`
- 环境：本机小区宽带直连（运行时清除 http_proxy/https_proxy）
- 源总数：**489**

## 分层覆盖

| 类型 | 数量 | HTTP 可达/通过 | 失败 | 未覆盖 | 说明 |
|---|---:|---:|---:|---:|---|
| ENGINE_JS | 260 | 217 | 38 | 5 | 仅校验 ext 脚本可达；搜索/播放需 App drpy2 引擎 |
| CSP | 104 | 0 | 0 | 104 | 内置 spider，HTTP 层无法执行，不计失败率 |
| PY | 83 | 45 | 29 | 9 | 仅校验 ext 可达；PY 蜘蛛执行需真机 |
| CMS | 35 | 27 | 0 | 8 | ac=list/detail/search + 首集 m3u8 全链路 HTTP 实测 |
| PLATFORM | 7 | 7 | 0 | 0 | 仅校验 ext 脚本可达；搜索/播放需真机 |

## 关键结论

- CMS 采集接口：27/35 可拉到合法 JSON 且分类/总量非空。
- 严格搜索（庆余年/三体，命中或 total 显著下降）：16/35。
- 首集播放探测：1/35 返回 m3u8 或非空二进制。
- 外链脚本/平台源 ext：269/350 可达，失败 67。
- 内置 csp 与 PY 源不纳入 HTTP 通过率分母；type3 搜索/播放必须真机判读。

## 失败明细（前 30）

- `华视影视.py` 🌀 华视：ext 0B / HTTP 000 / 0B（搜索与播放需真机）
- `drpy_js_NyaFun` 🌀 NyaFunjs：ext 469B / HTTP 200 / 469B（搜索与播放需真机）
- `csp_310直播` 🌀 310看球：ext 503B / HTTP 200 / 503B（搜索与播放需真机）
- `drpy_js_JangoIndex` 🌀 JangoIndexjs：ext 927B / HTTP 200 / 927B（搜索与播放需真机）
- `快映fox` 🌀 快映：ext 49B / HTTP 200 / 49B（搜索与播放需真机）
- `皮皮虾` 🌀 皮皮：ext 48B / HTTP 200 / 48B（搜索与播放需真机）
- `drpy_js_有声绘本网` 🌀 有声绘本js：ext 550B / HTTP 200 / 550B（搜索与播放需真机）
- `NyaFun` 🌀 NyaFun：ext 469B / HTTP 200 / 469B（搜索与播放需真机）
- `js_a8音乐` 🌀 奥迪音乐：ext 567B / HTTP 200 / 567B（搜索与播放需真机）
- `drpy_js_爱车MV` 🌀 爱车MVjs：ext 643B / HTTP 200 / 643B（搜索与播放需真机）
- `drpy_js_18哈` 🌀 18哈js：ext 793B / HTTP 200 / 793B（搜索与播放需真机）
- `drpy_js_中国人` 🌀 中国人js：ext 972B / HTTP 200 / 972B（搜索与播放需真机）
- `drpy_js_啦啦DJ` 🌀 啦啦DJjs：ext 694B / HTTP 200 / 694B（搜索与播放需真机）
- `drpy_js_爱上你听书网` 🌀 爱上你听书js：ext 985B / HTTP 200 / 985B（搜索与播放需真机）
- `drpy_js_中国人线上看` 🌀 中国人线上看js：ext 850B / HTTP 200 / 850B（搜索与播放需真机）
- `js_好趣` 🌀 直播2：ext 0B / HTTP 400 / 0B（搜索与播放需真机）
- `双星` 🌀 双星：ext 0B / HTTP 400 / 0B（搜索与播放需真机）
- `drpy_js_akjs` 🌀 爱看机器人DRPY：ext 0B / HTTP 400 / 0B（搜索与播放需真机）
- `努努影院` 🌀 努努影院：ext 0B / HTTP 000 / 0B（搜索与播放需真机）
- `央视综艺` 🌀 综艺：ext 0B / HTTP 400 / 0B（搜索与播放需真机）
- `歪比巴卜` 🌀 巴卜：ext 0B / HTTP 400 / 0B（搜索与播放需真机）
- `drpy_js_有声小说吧` 🌀 有声小说吧：ext 255B / HTTP 404 / 255B（搜索与播放需真机）
- `py_网易云音乐` 🌀 网易：ext 0B / HTTP 400 / 0B（搜索与播放需真机）
- `夸克影视` 🌀 影视：ext 0B / HTTP 000 / 0B（搜索与播放需真机）
- `py_爱听` 🌀 爱听：ext 0B / HTTP 400 / 0B（搜索与播放需真机）
- `drpy_js_310直播` 🌀 310直播：ext 0B / HTTP 000 / 0B（搜索与播放需真机）
- `drpy_js_JRKAN直播` 🌀 JRKAN直播：ext 255B / HTTP 404 / 255B（搜索与播放需真机）
- `爱听音乐py` 🌀 爱听音乐：ext 0B / HTTP 400 / 0B（搜索与播放需真机）
- `央视片库` 🌀 央视：ext 0B / HTTP 400 / 0B（搜索与播放需真机）
- `csp_XYQHikerNm` 🌀 在线：ext 0B / HTTP 400 / 0B（搜索与播放需真机）
