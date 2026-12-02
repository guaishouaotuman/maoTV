# 点播源全量实测 · 小区宽带 · 2026-12-02 20:18

- 配置：`output\vod_fongmi_v20.json`
- 环境：本机小区宽带直连（运行时清除 http_proxy/https_proxy）
- 源总数：**751**

## 分层覆盖

| 类型 | 数量 | HTTP 可达/通过 | 失败 | 未覆盖 | 说明 |
|---|---:|---:|---:|---:|---|
| CSP | 362 | 0 | 0 | 362 | 内置 spider，HTTP 层无法执行，不计失败率 |
| ENGINE_JS | 260 | 216 | 39 | 5 | 仅校验 ext 脚本可达；搜索/播放需 App drpy2 引擎 |
| PY | 83 | 45 | 29 | 9 | 仅校验 ext 可达；PY 蜘蛛执行需真机 |
| CMS | 39 | 30 | 0 | 9 | ac=list/detail/search + 首集 m3u8 全链路 HTTP 实测 |
| PLATFORM | 7 | 7 | 0 | 0 | 仅校验 ext 脚本可达；搜索/播放需真机 |

## 关键结论

- CMS 采集接口：30/39 可拉到合法 JSON 且分类/总量非空。
- 严格搜索（庆余年/三体，命中或 total 显著下降）：15/39。
- 首集播放探测：4/39 返回 m3u8 或非空二进制。
- 外链脚本/平台源 ext：268/350 可达，失败 68。
- 内置 csp 与 PY 源不纳入 HTTP 通过率分母；type3 搜索/播放必须真机判读。

## 失败明细（前 30）

- `js_好趣` 🌀 直播2：ext 0B / HTTP 400 / 0B（搜索与播放需真机）
- `drpy_js_310直播` 🌀 310直播：ext 0B / HTTP 000 / 0B（搜索与播放需真机）
- `双星` 🌀 双星：ext 0B / HTTP 400 / 0B（搜索与播放需真机）
- `drpy_js_akjs` 🌀 爱看机器人 DRPY：ext 0B / HTTP 400 / 0B（搜索与播放需真机）
- `drpy_js_JRKAN直播` 🌀 JRKAN直播：ext 255B / HTTP 404 / 255B（搜索与播放需真机）
- `努努影院` 🌀 努努 影院：ext 0B / HTTP 000 / 0B（搜索与播放需真机）
- `爱听音乐py` 🌀 爱听 音乐：ext 0B / HTTP 400 / 0B（搜索与播放需真机）
- `央视片库` 🌀 央视：ext 0B / HTTP 400 / 0B（搜索与播放需真机）
- `央视综艺` 🌀 综艺：ext 0B / HTTP 400 / 0B（搜索与播放需真机）
- `csp_XYQHikerNm` 🌀 在线：ext 0B / HTTP 400 / 0B（搜索与播放需真机）
- `py_kkys` 🌀 可可：ext 0B / HTTP 000 / 0B（搜索与播放需真机）
- `歪比巴卜` 🌀 巴卜：ext 0B / HTTP 400 / 0B（搜索与播放需真机）
- `drpy_js_NyaFun` 🌀 NyaFun js：ext 469B / HTTP 200 / 469B（搜索与播放需真机）
- `山楂影视` 🌀 山楂 影视：ext 0B / HTTP 400 / 0B（搜索与播放需真机）
- `泥巴视频` 🌀 泥巴：ext 0B / HTTP 400 / 0B（搜索与播放需真机）
- `人人电影` 🌀 人人 电影：ext 0B / HTTP 000 / 0B（搜索与播放需真机）
- `csp_310直播` 🌀 310 看球：ext 503B / HTTP 200 / 503B（搜索与播放需真机）
- `drpy_js_有声小说吧` 🌀 有声小说吧：ext 255B / HTTP 404 / 255B（搜索与播放需真机）
- `麦田影院[AppV2]` 🌀 麦田：ext 138B / HTTP 404 / 138B（搜索与播放需真机）
- `drpy_js_JangoIndex` 🌀 JangoIndex js：ext 927B / HTTP 200 / 927B（搜索与播放需真机）
- `drpy_js_虎牙直播` 🌀 虎牙直播：ext 255B / HTTP 404 / 255B（搜索与播放需真机）
- `py_网易云音乐` 🌀 网易：ext 0B / HTTP 400 / 0B（搜索与播放需真机）
- `采集之王` 🌀 采集 之王：ext 0B / HTTP 000 / 0B（搜索与播放需真机）
- `夸克影视` 🌀 影视：ext 0B / HTTP 000 / 0B（搜索与播放需真机）
- `py_爱听` 🌀 爱听：ext 0B / HTTP 400 / 0B（搜索与播放需真机）
- `py_jutouse` 🌀 剧透：ext 0B / HTTP 400 / 0B（搜索与播放需真机）
- `网络直播` 🌀 网络 直播：ext 0B / HTTP 400 / 0B（搜索与播放需真机）
- `csp_七猫` 🌀 七猫：ext 0B / HTTP 400 / 0B（搜索与播放需真机）
- `快映fox` 🌀 快映：ext 49B / HTTP 200 / 49B（搜索与播放需真机）
- `py_4K影院` 🌀 4K 影院：ext 0B / HTTP 000 / 0B（搜索与播放需真机）
