# B站 / 斗鱼 / 虎牙 点播源：热门仓库调研与实测报告

- 日期：2026-12-01
- 触发：斗鱼自修复在真机仍为空，决定放弃自研修复，改从热门 TVBox / drpy 源仓库取现成脚本
- 验证环境：Windows 11 + Git Bash + Node v22；出口 IP 非中国大陆家宽
- **事实 / 推测分开标注**：【实测】= 本机 curl / Node 实际输出；【推测】= 未获真机确认

---

## 一、去了哪些仓库，找到了什么

| 仓库 | 定位 | 本次结果【实测】 |
|---|---|---|
| **hjdhnx/dr_py** | drpy 脚本生态的事实源头仓库（影视TV / OK影视 / TVBox 大量配置直接引用） | `js/斗鱼直播.js`(40 KB)、`js/虎牙直播.js`(22 KB)、`js/哔哩直播.js`(17 KB)、`js/我的哔哩.js`(79 KB)、`txt/lives/{douyu,huya,bili}.txt` ✅ 有效 |
| FongMi/CatVodSpider | FongMi 官方源仓库 | 全仓库只有 `csp_*` Java 内置源，**没有** 可外链的 bili/douyu/huya js 脚本；`js/` 目录下无对应文件 |
| qist/tvbox、PizazzGY/TVBox、gaotianliuyun/gao、UndCover/PyramidStore | 常被引用的聚合仓库 | jsDelivr 数据 API 查不到已发布版本（未打 tag / 已改名），本次未取到可外链脚本 |
| xhztv.top（xhz 托管） | 第三方 drpy 脚本托管站 | `虎牙直播.js` 可下载可用（作为 B 方案保留） |

> 一句话结论：**drpy 生态里"三平台直播脚本"真正的上游就是 hjdhnx/dr_py**，其它热门仓库基本都是转载或只做 Java 内置源。

---

## 二、三平台逐个实测

### 2.1 哔哩哔哩：热库原版不可用，免 Cookie 版可用

| 脚本 | 分类命中 | 说明 |
|---|---:|---|
| dr_py `js/哔哩直播.js` | **0 / 13**【实测】 | 走 `xlive/web-interface/v1/second/getList`，无 Cookie 直接 `{"code":-352}`；脚本靠 `Cookie:"<远端 txt 地址>"` 动态取 Cookie，该地址本机 25 s 超时 |
| 自建 `哔哩直播_免ck.js`（本次入仓） | **9 / 9，268 条**【实测】 | 走 `room/v1/area/getRoomList`，**完全免 Cookie**；`Room/playUrl` 免 Cookie 返回 m3u8 |

免 Cookie 版实测（每类 30 条上限）：

| 分类 | parent_area_id | 条数 | 首条 |
|---|---:|---:|---|
| 生活 | 10 | 30 | 中国U17vs塞尔维亚U17 |
| 网游 | 2 | 30 | NaVi vs MGLZ |
| 手游 | 3 | 30 | 和周大哥一起卫 |
| 单机 | 6 | 30 | 永不停歇对未知疆土的检视肃清 |
| 娱乐 | 1 | 30 | 我带整个cos甜妹团队来跳上车舞？ |
| 电台 | 5 | 30 | 【高质】古风戏腔民族高音 |
| 虚拟主播 | 9 | 30 | 12月我来也!! |
| 知识 | 11 | 30 | 艺术修养&残暴杀戮 |
| 赛事 | 13 | 28 | 【主舞台】PGL新加坡Major |

### 2.2 斗鱼：热库版直接可用，8/9 → 修 1 处后 9/9

dr_py 的斗鱼脚本和我们此前的版本**不是同一套写法**，这是关键差异：

| 项 | maoTV 旧版（真机空） | dr_py 热库版 |
|---|---|---|
| host | `https://m.douyu.com` | 同 |
| url | `/api/room/list?page=fypage&type=fyfilter` | 同 |
| `class_url` | 曾被改成 cateId 值 | `yl&PCgame&djry&syxx&yz&kjwh&yp&voice&znl`（一级短名） |
| `filter_def` 键 | 与 class_url 不配套 → `type=` 为空 → `code:2` | **键与 class_url 完全一一对应** |

实测（改 vs 未改）：

| 分类 | type | 原版条数 | 修后条数 |
|---|---|---:|---:|
| 娱乐天地 | yqk | 8 | 8 |
| 网游竞技 | LOL | 8 | 8 |
| 单机热游 | TVgame | 8 | 8 |
| 手游休闲 | wzry | 8 | 8 |
| 颜值 | yz | 8 | 8 |
| 科技文化 | smkj | 8 | 8 |
| 语音互动 | yiqiwan | 8 | 8 |
| **语音直播** | 原版 `yyzs`（已失效）/ 改 `ylkh` | **0** | **8** |
| 正能量 | znl | 4 | 6 |
| **合计** | | 60（8/9 类） | **70（9/9 类）** |

- 改动只有 1 处：`filter_def.voice.cateId: 'yyzs' → 'ylkh'`（`ylkh` 实测返回 8 个"轻娱××厅/官方派单厅"直播间）。
- 分类接口 `https://m.douyu.com/api/room/list?page=1&type=<cateId>` 本机长期稳定返回 `code:0`。

### 2.3 虎牙：两版都可用，接口同源

| 脚本 | 分类命中 | 首要接口 |
|---|---:|---|
| maoTV `虎牙直播.js` | **4 / 4，480 条**【实测】 | `www.huya.com/cache.php?m=LiveList...`，播放用 `mp.huya.com/cache.php?m=Live&do=profileRoom` |
| dr_py `js/虎牙直播.js` | **4 / 4，480 条**【实测】 | 列表接口相同；播放走 `live.yj1211.work`（JustLive） |

实测明细：娱乐(gameId 2135) 120 条、网游(1) 120 条、单机(1732) 120 条、手游(2336) 120 条。
⚠️ 该接口**返回 gzip**，curl 不带 `--compressed` 会拿到二进制、误判为"接口坏"；真机引擎自动解压，不影响。

---

## 三、播放链路的已知风险（都属事实）

| 平台 | 二级解析依赖 | 本机实测 | 影响 |
|---|---|---|---|
| 哔哩 | `room/v1/Room/playUrl`（官方，免 Cookie） | ✅ 返回 m3u8 | 播放无第三方依赖 |
| 斗鱼 | `live.yj1211.work`（JustLive 多线路） | ❌ DNS 000 / 代理 502 "不知道这样的主机" | 列表一定出得来；**能不能播要看真机能否访问该域名** |
| 虎牙 | maoTV 版走 `mp.huya.com`；dr_py 版走 yj1211 | mp 接口 ✅ 返回 stream | 优先用 maoTV 版 |

补充：斗鱼官方 `lapi/live/getH5Play` 需要 `tt/enc/sign` 签名（本机返回 `{"error":-9,"msg":"时间戳错误"}`），不适合放进脚本里硬实现，因此仍沿用 JustLive。

---

## 四、本次交付：5 个测试源

订阅文件：`output/vod_platform_live_test_v2.json`（完整 FongMi/TVBox 配置骨架，sites 只放 5 个测试源）

| # | 名称 | ext 来源 | 本机列表实测 |
|---|---|---|---:|
| 1 | ✅测试1 哔哩直播(免Cookie·9分类) | maoTV 仓库新文件 `哔哩直播_免ck.js` | 9/9，268 条 |
| 2 | ✅测试2 斗鱼直播(热库版·9分类) | maoTV 仓库新文件 `斗鱼直播_热库.js`（dr_py + ylkh） | 9/9，70 条 |
| 3 | ✅测试3 斗鱼直播(热库原版·8分类) | dr_py 原版外链（完全不经我方仓库/CDN） | 8/9，60 条 |
| 4 | ✅测试4 虎牙直播(maoTV·4分类) | maoTV `虎牙直播.js` | 4/4，480 条 |
| 5 | ✅测试5 虎牙直播(热库原版·4分类) | dr_py 原版外链 | 4/4，480 条 |

**为什么斗鱼给两个**：2 号是我方仓库的修正版（9/9），3 号是 GitHub 热库原文件直链（8/9）。如果 2 号在真机仍空、3 号却能出内容，说明问题出在我方仓库/CDN 取文件这一环；如果两个都空，说明是该 App 引擎对 drpy 脚本的执行问题，与脚本内容无关。**这一组对照能一次性定位真机空的真正原因。**

### 订阅地址（三选一，内容一致）

- https://gh-proxy.com/https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/output/vod_platform_live_test_v2.json
- https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/vod_platform_live_test_v2.json
- https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/output/vod_platform_live_test_v2.json

三个入口均已实测 HTTP 200、46,070 B。

---

## 五、未纳入的候选与原因

| 候选 | 实测 | 处理 |
|---|---|---|
| dr_py `js/我的哔哩.js` | 依赖登录 Cookie / 大体积 | 不纳入（免 Cookie 版已足够） |
| dr_py `js/哔哩影视.js` | 搜索接口 412（已知问题，见 `EMPTY_SOURCES_FIX_REPORT.md`） | 不纳入 |
| dr_py `txt/lives/douyu.txt`（1.1 MB → base64 编码） | 内容是 `https://epg.112114.xyz/douyu/<rid>` 代理 m3u；本机该域名 HTTP 000 不可达 | 不纳入，仅记录：若能访问可作为**直播源(m3u)**补充 |
| dr_py `txt/py/py_bilibili*.py` | 需要 Python 运行时（drpy2 不支持 py 模块） | 不纳入 |
| xhz 版虎牙 | 可用但播放接口同样是 yj1211 | 作为 4 号源的备份，不入测试列表 |

---

## 六、参考来源（MLA）

- "hjdhnx/dr_py（js/斗鱼直播.js、js/虎牙直播.js、js/哔哩直播.js、txt/lives/*.txt）." *GitHub*, https://github.com/hjdhnx/dr_py. Accessed 1 Dec. 2026.
- "FongMi/CatVodSpider." *GitHub*, https://github.com/FongMi/CatVodSpider. Accessed 1 Dec. 2026.
- Bilibili. "直播间分区 / getRoomList 接口." *bilibili-API-collect*, https://github.com/RouyiLee/bilibili-API-collect/blob/master/live/live_area.md. Accessed 1 Dec. 2026.
- "guaishouaotuman/maoTV（vodlib/libs/js 脚本与 drpy2.min.js 引擎）." *GitHub*, https://github.com/guaishouaotuman/maoTV. Accessed 1 Dec. 2026.

---

## 七、第二轮：真机反馈与重做（2026-12-01 22:0x）

### 7.1 真机反馈（用户）

- 测试1（B站）：**分类下有节目**，但点进去提示「没找到数据」。
- 测试2~5（斗鱼×2、虎牙×2）：**分类里直接提示「没找到数据」**。

### 7.2 由此得出的两条硬结论

**结论 A：真机引擎不渲染 `filter_url` 模板。**
四个全空的源全部使用 `filter_url:'{{fl.cateId}}'` + `filter_def`；唯一有内容的 B站源用的是 `fyclass` 直填。两组的差别只有这一处，且本机同一套 drpy2 引擎渲染正常 → 差异在真机执行层。【推测，但排除法只剩这一个变量】

**结论 B：`live.yj1211.work`（JustLive）已彻底停服。**
本机 `nslookup` 返回 **Non-existent domain**，不是网络不通而是域名不存在。dr_py 的斗鱼/虎牙脚本、以及我方旧版虎牙脚本，二级全部依赖它 → 即使分类出得来，点进去也必然是「没找到数据」。这条同时解释了历史上多次「板块有内容但放不出来」。

### 7.3 重做方案

| 改动 | 原因 |
|---|---|
| `class_url` 直接写分类 ID（`yqk&LOL&…`、`2135&1&1732&2336`），URL 里用 `fyclass` | 绕开模板渲染，真机才能拼出正确请求 |
| 去掉 `filter/filter_def/filter_url/filterable` | 同上，且减少一层不确定 |
| 播放地址在**一级**直接给全，`二级:'*'` | 绕开二级钩子（B站已证实二级在真机不生效） |
| 虎牙播放改用 `mp.huya.com` 的 `profileRoom` | 返回的 hls 地址自带 wsSecret/wsTime，实测直接 200 可播 |
| 斗鱼播放改用 `epg.112114.xyz/douyu/<rid>` | 唯一剩下的公开房间代理；本机该域名被 DNS 污染不可测，留给真机验证 |

### 7.4 本机实测（改后）

| 源 | 分类 | 条目 | 播放地址 |
|---|---:|---:|---|
| B站·直出 | 9/9 | 135 | 每条都是 bilivideo m3u8（playUrl 返回 code 0） |
| B站·lazy | 9/9 | 180 | lazy 钩子产出 m3u8 |
| 斗鱼·直出 | 9/9 | 70 | `epg.112114.xyz/douyu/<rid>` |
| 虎牙·直出 | 4/4 | 60（每类 15） | 真实 hls，实测 HTTP 200 + `#EXTM3U` |
| 虎牙·二级 | 4/4 | 480 | 二级产出 2 条线路，均为 hls |

订阅：`output/vod_platform_live_test_v3.json`
- https://gh-proxy.com/https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/output/vod_platform_live_test_v3.json
- https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/vod_platform_live_test_v3.json

---

## 八、第三轮：v3 真机结果与最终写法（2026-12-01 22:2x）

### 8.1 真机结果

| 源 | 结果 | 结论 |
|---|---|---|
| 1️⃣ B站·直出 | ✅ 有内容 **且能播** | 「一级直出地址 + `二级:'*'`」是唯一被真机验证可用的写法 |
| 2️⃣ B站·lazy | 有内容，嗅探失败/超时 | 真机不执行 `lazy` 钩子 |
| 3️⃣ 斗鱼·直出 | 有内容，播放出错 | epg 代理不可用（见 8.2） |
| 4️⃣ 虎牙·直出(hls) | 有内容，播放出错/超时 | hls 内层地址 403（见 8.3） |
| 5️⃣ 虎牙·二级版 | 点开提示没找到数据 | 真机不执行 `二级` js 钩子（与 2️⃣ 互证） |

**总结论：本机 App 只执行 `一级`；`lazy` 与 `二级` 两个钩子都不生效。**

### 8.2 斗鱼：三条解析通道全部失效（都属实测）

| 通道 | 实测结果 |
|---|---|
| JustLive `live.yj1211.work` | DNS `Non-existent domain`（域名已注销） |
| epg 代理 `epg.112114.xyz` | 阿里 DNS 返回 `31.13.84.34`、腾讯 DNS 返回 `69.171.227.37`（均为 Facebook 段）→ **域名被污染/失活** |
| 官方 `lapi/live/getH5Play` | 需要 `enc` 签名；`swf_api/homeH5Enc` 返回 44,925 字节混淆 JS（`re7357c2c3`/`ub98484234` 等），无签名则返回“鉴权失败” |
| 移动端 `m.douyu.com/api/room/getPlayUrl` 等 | 一律返回 HTML 首页 |

→ 斗鱼**分类能出内容、无法播放**，本轮先不收录进订阅，等出现可用解析再上。

### 8.3 虎牙：hls 坏、flv 好

- `profileRoom` 返回的 hls 主列表 HTTP 200，但内层 `http(s)://113.207.82.47/tx.hls.huya.com/...m3u8` **403**（加 Referer/Origin 仍 403）→ 播放器拿不到分片，表现为播放出错/超时。
- 同一接口的 `stream.flv.multiLine[0].url` 走 302 跳转后 **HTTP 200，实测抓到 200 KB 真实流数据**（抽检 3 个房间，2 个在线房间均成功）。
- maoTV 旧版虎牙脚本原本也是把 hls 改写成 flv 播放，与此一致。

### 8.4 交付

`output/vod_platform_live_test_v4.json`：只放 2 个源，均为「一级直出 + 二级 '*'」写法。
- 1️⃣ B站直播·直出（已验证可播，保持不变）
- 2️⃣ 虎牙直播·FLV 直出（每类 20 间，flv 地址实测出流）

---

## 九、第四轮：6 站真机全空 —— 根因是 CDN 缓存了 v1 旧文件（2026-12-02 上午，本地端）

### 9.1 真机反馈

用户导入 `output/vod_platform_all_test.json`（6 站）后反馈：**6 个站点全部无分组板块、且无法搜索**；同时昨天能用的 B站/虎牙直播源也变成「打开看不到任何分组和视频」。

### 9.2 排查过程（本地端，用仓库真实引擎）

按云端交接的教训，本地端重建了真引擎测试台 `maotv_tmp/engine/engine_harness.mjs`：把 `vodlib/libs/js/drpy2.min.js` 去掉 import/export 后用 Node `vm` 以非严格脚本执行，再由引擎自己的 `init()` 走 `eval(replace("var rule","rule"))` 加载 ext，与 App 的加载路径一致。

用它可以拿到「规则加载 → 分组 → 推荐 → 分类 → 搜索 → 详情」全链路：

| 源 | 分组 | 推荐 | 分类 | 搜索 | 详情 |
|---|---|---|---|---|---|
| drpy/bilibili_vod.js | 8 组 | 20 条 | 20 条 | 20 条 | 取到 720P |
| drpy/huya_vod.js | 20 组 | 20 条 | 20 条 | — | 取到原画 1920 |
| drpy/kpl_vod.js | 6 组 | 20 条 | — | 26 条 | — |
| drpy/bilibili_live_v5.js | 9 组 | — | 15 条 | — | 地址为原画 FLV |
| drpy/huya_live_v5.js | 4 组 | — | 20 条 | — | flv 实测 200 出流 |
| drpy/cookie_config.js | 说明页 | — | — | — | — |

**即脚本本身在真引擎里全部正常，问题不在脚本。**

### 9.3 根因（决定性证据）

逐一比对「同一文件」的四种取法，用 sha1 前 8 位判断内容：

| 文件 | jsDelivr `@main` | jsDelivr `@f437b817`（固定提交） | 结论 |
|---|---|---|---|
| bilibili_vod.js | 6218B / `44b7b6ed` | 8599B / `f796beeb` | @main 是 **v1 旧版** |
| huya_vod.js | `f947d365` | `0995d919` | 不一致 |
| kpl_vod.js | `b4260309` | `07507973` | 不一致 |
| cookie_config.js | `a3d83141` | `02760eb8` | 不一致 |
| bilibili_live_v5.js | `8b2161c1` | `01258ab1` | 不一致 |
| huya_live_v5.js | `a0a4597e` | `f9c17119` | 不一致 |

`diff` 显示 @main 下发的是 **v1**：注释写「哔哩哔哩点播源」，**没有 class_name/class_url/homeUrl/url/searchUrl** → 引擎不知道有哪些分类、input 也不按模板注入 → **界面上就是「无分组、搜不到」**。

订阅 JSON 里 6 个 `ext` 全部指向 `@main`，所以 6 站同时失效，且与「昨天能用的直播源也被弄坏」完全吻合——设备读到的不是昨天的脚本，而是 CDN 缓存下来的早期版本。

### 9.4 处置

1. 逐个 purge 7 条路径（6 个 ext + 订阅 JSON）：`https://purge.jsdelivr.net/gh/guaishouaotuman/maoTV@main/<path>`，全部返回 `status: finished / CF:true`。
2. purge 后复验：6 个文件的 `@main` 与 `@f437b8170794` **hash 完全一致**，即 @main 已下发正确内容。
3. 新写两个直播脚本待推（本地已就绪、真引擎实测通过）：
   - `drpy/bilibili_live_v6.js`：先用 `room/v1/Room/playUrl?platform=h5`（真机已验证可播的 m3u8，实测 200 + `#EXTM3U`），取不到再回退 `getRoomPlayInfo` 的原画 FLV；9 分类 15 条。
   - `drpy/huya_live_v6.js`：flv 线路 `http→https` 全量多线输出（去重），4 分类 20 条；抽检 flv 实测 200 且抓到 200KB 真实流。
   - 两个脚本都不在规则声明前放顶层语句、不用 `globalThis`、钩子变量统一 `v` 前缀、播放地址一级直出、二级 `'*'`。

### 9.5 推送与最终实测（网络恢复后，2026-12-02 09:2x）

推送链路恢复后一次性补齐：

| 文件 | commit | 内容 |
|---|---|---|
| `drpy/bilibili_live_v6.js` | `0cee1c25` | HLS 优先（`playUrl?platform=h5`）+ 原画 FLV 回退，9 分类 15 条 |
| `drpy/huya_live_v6.js` | `0cee1c25` | flv 全量 http→https 多线去重，4 分类 20 条 |
| `drpy/bilibili_vod.js` | `660a862e` | 播放改 `platform=html5&high_quality=1`，修 403 |
| `output/vod_platform_all_test_v2.json` | `686cf49f` | 6 站 ext 全钉 `@660a862e8ba3` |

本地网络实测（真引擎 + 真实拉流）：

| 源 | 分组 | 推荐 | 分类 | 搜索 | 播放地址 |
|---|---|---|---|---|---|
| B站点播 | 8 | 20 | 20 | 20 | 720P mp4，无 Referer 200/206 |
| 虎牙点播 | 20 | 20 | 20 | 6 | 原画1920 mp4，200 |
| KPL | 6 | 20 | — | 26 | — |
| B站直播v6 | 9 | — | 15 | — | m3u8 200（每类 15 条全通） |
| 虎牙直播v6 | 4 | — | 20 | — | flv 200（每房间 2~3 线全通） |

**B站点播 403 的根因与修法（新踩的坑）**：`x/player/playurl` 用默认 `platform=pc` 时，返回的是 `*.edge.mountaintoys.cn:4483` 边车域名，**请求头不带 `Referer: https://www.bilibili.com/` 一律 403**，而电视端播放器不会带 Referer。改用 `platform=html5&high_quality=1` 后返回 `upos-sz-mirror*.bilivideo.com`，**无任何请求头直接 200**，分段请求拿到 `ftypisom` 真实数据。画质仍是免登录上限 720P，与原来一致。

### 9.6 可复用结论

- **给 TVBox/FongMi 的 ext 不要长期挂在 `@main`**：新文件首次发布后若再改内容，jsDelivr 会一直下发首版，表现为「脚本明明改好了，设备行为没变」。要么换文件名，要么钉 `@<commit>`，要么每次改完 purge。
- 判断「是脚本问题还是分发问题」的最快办法：比对 `@main` 与 `@<commit>` 的同文件 sha1。不一致就是分发问题，别再改脚本。

---

## 十、第五轮：分辨率 / KPL 点开无数据 / 虎牙直播卡顿（2026-12-02 上午，本地端）

### 10.1 KPL「点击提示没有找到数据」——根因确定并已修

引擎 `detail(id)` 会先把 id 拼进 `detailUrl` 模板（`/video/play/fyid.html`），所以二级钩子拿到的 `input` 是
`https://www.huya.com/video/play/bili_BV1Kzs36kErx.html`，**不是裸 id**。原代码用 `/^bili_/.test(input)` 判断，
永远不成立 → 掉进虎牙分支 → 抠不出数字 → `vod_play_url` 为空 → 真机就是「没有找到数据」。
推荐位和一级默认给的都是 B站条目，所以几乎每个视频都打不开。

修法：二级/lazy 都改用正则从任意位置取前缀 —— `/bili_([0-9A-Za-z]+)/`、`/huya_(\d+)/`。
修复后实测：B站条目取到 720P 直链（无 Referer 206 可播），虎牙条目取到原画1920 共 6 条线路。

### 10.2 B站分辨率：1080P 必须有登录态

免登录实测 `x/player/playurl`：请求 qn=80 返回 `quality=64`、`accept_quality=[64,16]` —— **720P 就是免登录硬上限**，
不是参数没写对。真机上 B站 App 能到 1080P 是因为它带着自己的登录态。

对策：`bilibili_vod.js` 与 `kpl_vod.js` 改成「配置了含 SESSDATA 的 `bili_cookie` 时先试 qn=80/74，未配置仍从 64 起退」，
线路名按实际 quality 标 `1080P / 720P / 360P`。
**待真机确认**：`platform=html5` 在有登录态时是否真的下发 1080P mp4，本机没有 SESSDATA 无法验证。

### 10.3 虎牙分辨率：站内视频没有 4K 档

抓取虎牙视频详情页实测，`definition` 字段只有三档：

| definition | 分辨率 | 含义 |
|---|---|---|
| `yuanhua` | 1080×1920 | 原画（竖屏 1080） |
| `1300` | 720×1280 | 超清 |
| `350` | 360×640 | 高清 |

**接口里不存在 2160（4K）档**，所以站内视频无论如何做不到 4K。KPL 想看到 4K 只能看**直播**，
而且取决于赛事方/主播是否推 4K；接口只给到「线路」不给清晰度标记。

### 10.4 虎牙直播「4 秒转圈后黑屏」

- `*.hls.huya.com` 的 m3u8 实测**一律 403**（改 `ratio` 参数、加 Referer、http/https 都试过），HLS 这条路彻底不通。
- flv 服务端没问题：https 跟随 302 到 IP 型 CDN 后，8 秒稳定读出 1,085,945 字节（约 2.3MB/s）。
- 同一次真机测试里 B站直播（https m3u8）正常，说明播放器本身支持 https 播放，问题更可能出在
  **flv 302 跳转到 IP 型 CDN（bytefcdnrd 等）**这一环（推测，未证实）。

对策：新增 `huya_live_v7.js`，同一房间输出 `TX-HTTP / TX-SSL / HS-HTTP / HS-SSL` 等 4~6 条线路，
**http 原址排在前面**，真机可直接在播放器里切线路对比，一次定位是协议问题还是 CDN 问题。

### 10.5 本轮提交

| 文件 | commit |
|---|---|
| `drpy/kpl_vod.js`（二级/lazy id 解析 + 登录态 1080P） | `e1ebc9e9` |
| `drpy/bilibili_vod.js`（登录态先试 1080P） | `e1ebc9e9` |
| `drpy/huya_live_v7.js`（HTTP 优先多线） | `e1ebc9e9` |
| `output/vod_platform_all_test_v2.json`（6 站钉 `@e1ebc9e9`） | `759e9a47` |

测试地址：
```
https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@759e9a4772c7349514a1180dcd3e352e7d9dae99/output/vod_platform_all_test_v2.json
```

---

## 十一、Cookie 设置源重做（2026-12-02 上午，本地端）

### 11.1 为什么「选中后什么也没有」

旧 `cookie_config.js` 只有 `推荐`/`一级` 两个钩子，**没有 `class_name`/`class_url`**，而且 `searchable: 0`。
真机进入后：没有分类 tab、没有搜索入口、`一级` 也拿不到分类 id → 整个源空白。所谓「App 里配变量」这条路
在 FongMi / TVBox / 影视仓 上并没有对应的编辑界面，等于给了一个用户无法执行的说明。

### 11.2 重做后的形态（电视端可操作）

| 分类 | 作用 |
|---|---|
| 📖使用说明 | 列出三步操作与 Cookie 来源 |
| 🔑粘贴Cookie | 提示在搜索框粘贴整串 Cookie，搜索即保存 |
| 👀当前Cookie | 显示已保存的 Cookie（首 8 + **** + 末 6），并判断是否含 SESSDATA |
| 🗑清除Cookie | 直接清除，回到免登录 720P |

搜索钩子读引擎注入的 `KEY`（= 搜索框原文），校验含 `SESSDATA=` 才保存，保存后**立即读回验证**，
读回为空会明确提示「本机可能不允许持久化」。

### 11.3 顺带解决跨源共享

引擎里 `RKEY = key || "drpy_" + (rule.title || rule.host)`，`getItem/setItem` 都以 RKEY 为命名空间。
三个源（设置源、B站点播、KPL）原本 title 各不相同 → 存进去的 Cookie 别的源读不到。
现已统一 `title: 'maoTV平台源'`，命名空间一致，保存一次三处共用。

另外 B站点播源的搜索钩子也加了同样的拦截：**直接把 Cookie 粘到 B站点播的搜索框里，也会被识别并保存**，
不依赖设置源，作为兜底路径。

### 11.4 本地实测（真引擎）

| 动作 | 结果 |
|---|---|
| 分组 | 📖使用说明 / 🔑粘贴Cookie / 👀当前Cookie / 🗑清除Cookie 四类正常 |
| 使用说明分类 | 4 条说明条目 |
| 搜索框粘贴含 SESSDATA 的串 | `✅ 登录Cookie已保存` |
| B站点播搜索框粘贴同串 | `✅ 登录Cookie已保存`，不影响正常关键词搜索（仍返回 20 条） |

### 11.5 提交

| 文件 | commit |
|---|---|
| `drpy/cookie_config.js`（重做） | `59a85bc2` |
| `drpy/bilibili_vod.js`（搜索框存 Cookie + 统一 title） | `59a85bc2` |
| `drpy/kpl_vod.js`（统一 title） | `59a85bc2` |
| `output/vod_platform_all_test_v2.json`（钉 `@59a85bc2`） | `de8106c9` |

地址：
```
https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@de8106c97c3f497735f3f788c4a686195937587b/output/vod_platform_all_test_v2.json
```

---

## 十二、真机截图反馈修正（2026-12-02 10:1x，本地端）

### 12.1 截图暴露的两个事实

1. **这个 App 的源页面里没有搜索框**（顶部只有「主页 / 分类」tab），所以「在搜索框粘贴 Cookie」的引导对用户不可执行。
   唯一能输入文字的入口是**主页层级的全局搜索**（放大镜），而且要能打字（外接键盘 / 手机遥控 / 输入法）。
2. 每个分类里同一条内容重复渲染 10 张卡片 —— 这是**分页 bug**：`一级` 没判断 `MY_PAGE`，
   第 2 页以后仍返回同一批内容，App 无限滚动就把同一批重复贴出来。

### 12.2 已修

- `cookie_config.js`：`一级` 加 `MY_PAGE` 守卫，`vpg > 1` 直接返回空 → 重复卡片消失。
  （说明条目本身仍保留，因为它是唯一能讲清操作步骤的载体。）

### 12.3 虎牙直播卡顿的真实原因（实测）

对同一个房间逐条拉流，结果很不整齐：

| 房间 | AL | TX | HS | TX15 | HS24 |
|---|---|---|---|---|---|
| 660000（官方） | 200 但 **0 字节** | 200 但 **0 字节** | 403 | 403 | 403 |
| 11336726（普通） | — | 200，8 秒读 1MB+ | — | — | — |

即：**不少房间是「假在线」，flv 返回 200 后立刻 EOF**；`HS` 系列一律 403。
线路给得越多，播放器越容易在坏线之间来回跳，表现就是「播 4 秒→自动切线路→卡死」。

`huya_live_v8.js` 的应对：
- 只取人气前 12 的房间（`totalCount` 降序），坏房概率更低；
- 丢掉全部 `HS*` 线路（实测 403），每房间最多 3 条（TX-HTTP / TX-SSL / AL-SSL）；
- 每页只出第一页内容。

**但要说清**：这是「降低踩雷概率」，不是修复。虎牙 CDN 这一侧的空流/403 我们改不了。
若 v8 仍卡，建议直接从订阅里去掉虎牙直播，不要继续耗。

### 12.4 提交

| 文件 | commit |
|---|---|
| `drpy/cookie_config.js`（分页守卫） | `18667095` |
| `drpy/huya_live_v8.js`（人气房精简） | `18667095` |
| `output/vod_platform_all_test_v2.json`（钉 `@18667095`） | `4751f7a3` |

### 12.5 用户反馈「电视能输入但很麻烦」后的优化（2026-12-02 10:2x）

目标是**把要打的字降到最少**，并且保存当场就知道成败，不用回点播源试。

| 改动 | 说明 |
|---|---|
| 三种输入都认 | ①整串 Cookie ②只贴 `SESSDATA=xxx` ③只贴 SESSDATA 的值（无等号时自动补 `SESSDATA=`） |
| 保存前真实校验 | 调 `x/web-interface/nav`，只有 `isLogin=true` 才写入 `bili_cookie` |
| 失败说清原因 | `code=-101` → 「这段 Cookie 未登录」；其他 code → 「校验失败(code=x)」；并回显前 40 字便于判断是否被截断 |
| 新增 👀检查登录 | 随时复核：显示「已登录：用户名」或「已过期」，不用去 B站点播猜 |
| 说明页精简 | 4 条，每条只说一件事 |

本地实测：粘贴伪造 `SESSDATA=fake...` → 返回「⚠ 这段 Cookie 未登录（B站返回未登录）」，未写入；
分类页正常 4 个 tab，翻页不再重复。

提交：`5c0d5825`（cookie_config.js）→ 订阅 `3f0416d2`。

### 12.6 Cookie 失效 + B站"点击播放没找到数据"的修复（2026-12-02 10:4x）

真机：粘贴后 👀检查登录 显示「Cookie 已失效」，且 B站点播**能出列表但点开全部「没有找到数据」**。查到三个问题：

| 问题 | 成因 | 修复 |
|---|---|---|
| Cookie 存进去就是坏的 | 搜索框内容被 `decodeURIComponent` 处理，而 `SESSDATA` 本身含 `%2C`，解码后变成裸逗号 → Cookie 非法 → B站判未登录 | 来自搜索框（`KEY`）的值**一律不 decode**；只有从 URL 取值时才解码。校验失败且含 `%` 时再试一次解码版 |
| 存了失效 Cookie 会把整站播放带崩 | `blCookie()` 优先返回存储值，失效 Cookie 让 `view`/`playurl` 拿到异常响应 → 播放地址为空 → 「没有找到数据」 | 新增 `blRequestSafe()`：响应为空 / `code=-101`(`-101`/`412`) / HTML 风控页时，自动清除并改用免登录 Cookie 重试；`blGetPlay` 再强制用免登录 Cookie 跑一轮 |
| 失败不可见 | 播放地址为空时详情页什么都没写 | 失败时把原因写进 `vod_content`，例如「取播放地址失败：code=-101」，真机直接能截到 |
| 解析器介入 | `play_parse: true` 会让 App 走解析链路 | B站/KPL 都改成 `play_parse: false`（二级给的就是直链 mp4） |
| 输入被截断 | 搜索框有长度限制，SESSDATA 一般 100 字以上 | 小于 60 字直接提示「疑似被截断」，不写库 |

本地实测：注入 `SESSDATA=abc,def ghi`、`SESSDATA=abc,def,jkl*99` 等脏值，详情仍能取到 720P 直链（自动回退生效）；
短内容返回「⚠ 内容只有 15 字，疑似被截断」；长度正常但伪造的返回「未登录」。

提交：`0ade4c6d`（三个脚本）→ 订阅 `a30d440d`。

### 12.7 登录成功但仍 720P：画质阶梯（2026-12-02 11:0x）

真机：Cookie 校验通过（显示已登录），播放仍标 720P。

实测各平台在 `qn=80` 请求下的返回（免登录态）：

| platform | 返回 quality | accept_quality | 播放地址 host |
|---|---|---|---|
| html5 | 64 | [64,16] | `upos-sz-mirror*.bilivideo.com`（**免 Referer**） |
| pc / android / ios | 64 | [64,16] | `809al93l.edge.mountaintoys.cn:4483`（**无 Referer 必 403**） |

也就是说：**唯一免 Referer 的 html5 通道把画质封在 720P**；能出 1080P 的 pc 通道，给的又是边车域名，
而不带 Referer 就 403。另外试过把 pc 地址的 host 换成 upos 镜像域，仍然 403（`e=` 令牌绑定原 host）。

因此 `bilibili_vod.js` 改为画质阶梯：登录态下 `html5 qn=80 → pc qn=80 → html5 qn=64 → 16`，
取真实 `data.quality` 打标签，不虚标。若最终落在 pc 通道：

- host 含 `edge.` / `mountaintoys` → 只输出一条 `1080P(需Referer)$url|{"Referer":"https://www.bilibili.com/"}`
- 其它 host → 输出 `直连` + `需Referer` 两条，让播放器试

**判读**：线路名显示 1080P 但播不出 → App 不支持给播放地址附带请求头，这条路在 TVBox 类 App 里走不通；
线路名仍是 720P → B站 服务端不给 1080P mp4（1080P 只有 DASH，音画分离，TVBox 不能合并）。

提交：`5da464dc`（bilibili_vod.js）→ 订阅 `dde682cb`。

### 12.8 用户质疑「是不是脚本默认选 720」——不是，但查出更可能的原因（2026-12-02 11:2x）

**先回答**：`B站·720P` 这个标签是脚本按接口返回的 `data.quality` 打的，不是写死的；截图里地址尾部的 `-1-192.mp4` 是 B站 的文件命名，与画质档位无关。

**再查根因**：脚本此前只把 `SESSDATA` 当 Cookie 发出去，**缺 `buvid3`/`buvid4` 设备指纹**。
B站 对「有登录态但没有设备指纹」的请求常按可疑登录处理——`nav` 照样返回 `isLogin:true`（所以显示已登录），
但 `playurl` 会降级到 720P。这解释了「登录成功却仍 720P」的矛盾。

**修复**：`blCookie()` 在「含 SESSDATA 且不含 buvid3」时，自动调
`x/frontend/finger/spi` 取 `b_3`/`b_4`，拼成 `buvid3=...; buvid4=...; b_nut=...` 追加到 Cookie 并缓存到 `bili_buvid`，
下次直接复用，不重复请求。

实测（本地，假 SESSDATA）请求序列确认：`finger/spi` → `view` → `playurl(html5,80)` → `playurl(pc,80)` → `playurl(html5,64)` → `playurl(html5,16)`，阶梯按预期执行。

提交：`2c64d8e3`（bilibili_vod.js）→ 订阅 `790a6779`。

### 12.9 新增「手机扫码登录」（2026-12-02 11:3x）

用户希望有登录界面。**事实约束**：drpy2 源运行在 App 的 JS 引擎里，只有 `request()`，没有 WebView/浏览器控件，
无法渲染网页登录页。可行替代是把 B站 官方扫码登录做成「一张海报」：

| 步骤 | 接口 |
|---|---|
| 生成二维码 | `passport.bilibili.com/x/passport-login/web/qrcode/generate` → `url` + `qrcode_key` |
| 显示 | `img` 字段放二维码图床：主 `api.pwmqr.com`，备用 `api.qrserver.com`（两张码内容相同） |
| 轮询 | `.../qrcode/poll?qrcode_key=xxx` → `86038` 过期 / `86101` 未扫 / `86090` 已扫待确认 / `0` 成功 |
| 落库 | 成功时从 `data.url` 的查询串里取 `SESSDATA`、`bili_jct`、`DedeUserID`、`DedeUserID__ckMd5`，拼 Cookie 存 `bili_cookie`，并清 `bili_buvid` 让指纹重新取 |

分类结构改为：`📱扫码登录 / ✅我已扫码 / 🔑粘贴Cookie / 👀检查登录 / 🗑清除Cookie`。
扫码页每次进入都重新生成（180 秒有效期），「我已扫码」负责轮询并把结果用人话回显。

**需要向用户说明的风险**：二维码是第三方图床渲染的，登录 URL（含一次性 `qrcode_key`）会经过图床服务商一次。
该 key 只能用于「扫码登录到你的电视」，不能读取账号数据；且扫码后仍需手机端手动确认。

提交：`2f40b263`（cookie_config.js）→ 订阅 `a596e932`。

### 12.10 二维码「显示不全」（2026-12-02 11:5x）

真机截图显示：卡片底部有标题遮罩，方形二维码被裁/被挡，扫不了。

原因：点播列表的卡片是竖版（约 250×330 ≈ 0.76），方形 600×600 的二维码按宽度铺满后，底部落在被遮罩区域。

处置：
1. 二维码本身先留 50px 静区：`api.qrserver.com/...?size=600x600&margin=50`（实测 `margin` 参数单位是像素，但超过约 50 会被忽略）；
2. 再用图片代理撑成竖版：`images.weserv.nl/?url=<上一步>&w=600&h=800&fit=contain&cbg=white`
   → 实测输出 600×800，二维码落在 y=150..649，底部留白 150px，正好避开标题遮罩；
3. 仍保留一条「方形原图」作备用线路，万一代理加载不出来时用。

提交：`ab0100ed`（cookie_config.js）→ 订阅 `f2611a08`。

### 12.11 扫码识别不了的定位（2026-12-02 12:0x）

**先确认图没坏**：把生成的 PNG 丢给 `api.qrserver.com/v1/read-qr-code/` 解码，返回内容正是
`https://account.bilibili.com/h5/account-h5/auth/scan-web?navhide=1&callback=close&qrcode_key=...`，
说明二维码内容正确。

**所以是「屏幕上的码太小/太密」**：卡片宽度约 250px，二维码在其中约 210–225px，B站 这个登录链接有 105 字符
（QR 版本较高、模块多），加上电视像素大、屏幕反光和摩尔纹，手机相机很难稳定识别。

本轮调整：
- 纠错级别 `ecc=L`（模块更少、单格更粗）；
- 静区 `margin=30`（既够用又不浪费宽度）；
- 仍用 weserv 撑成 600×800 竖版，实测二维码占 y=130..669，底部留白 130px。

**结论**：扫码这条路的收益是「省去手打 Cookie」，但电视屏扫码本身不稳；用户已用粘贴方式登录成功，
建议以粘贴为主，扫码作备选。注意两个第三方服务（二维码渲染 + 图片代理）在部分网络下会超时。

提交：`c43ba6c6`（cookie_config.js）→ 订阅 `af6c7146`。

### 12.12 虎牙直播「4 秒后跳地址/播不出」的最终判定（2026-12-02 12:4x）

真机截图暴露两个独立问题：

**问题 A：图 2/图 3 的「地址变成线路名」「地址尾部带 #AL-SSL」——这是我方 bug，已修。**
TVBoxOSC 把 `vod_play_url` 里的 `#` 当作**分集**分隔符。我们原来用 `名称$地址#名称$地址` 拼多线路，
App 于是把它当两集：第 1 集正常，第 2 集的「地址」就成了线路名，或把 `#AL-SSL` 当成 URL 的一部分 → 播放出错。
处置：`huya_live_v9.js`、`huya_vod.js`、`kpl_vod.js`、`bilibili_vod.js` 全部改为**每条只输出一条地址**，不再出现 `#`。

**问题 B：只能播约 4 秒——这是虎牙 CDN 限流，改脚本修不了。**
对同一个 flv 直链做持续读取实测：

| 请求 | 结果 |
|---|---|
| 原样（`ctype=tars_mp`） | 200，1,402,300 字节，**0.25 秒读完即断开** |
| 改 `ctype=huya_live` | 200，1,315,779 字节，0.31 秒断开 |
| 去掉 `ctype` | 200，1,539,716 字节，0.27 秒断开 |
| 加 Referer / 换 UA | 同上，仍为突发后断开 |

1.4MB ≈ 2500kbps 下约 4 秒，与真机「播 4 秒就停」完全吻合。也就是说接口下发的是一条**限量/限时的预览流**，
不是持续直播流。

**结论**：问题 B 不可修。建议把「虎牙直播」从订阅里移除；保留 B站点播、虎牙点播、KPL、B站直播四个确实能用的源。

提交：`7c030be5`（四个脚本）→ 订阅 `ef36487f`。

---

## 十三、9 源合并测试订阅（2026-12-02 13:0x）

按用户要求：把新改造的 **酷狗MV**、**CNFLIX** 与 **快车资源**、**360资源**，连同已评估的 B站/虎牙 平台源，合并成一个测试订阅，真机实测后再统一并入 v20。

### 13.1 新增四个源的做法与实测

| 源 | 类型 | 关键接口 | 本地实测 |
|---|---|---|---|
| 酷狗MV `drpy/kugou_mv.js` | drpy | 列表 `mobilecdn.kugou.com/api/v3/mv/hot`；取址 `m.kugou.com/app/i/mv.php?cmd=100&hash=` | 列表 20 条、搜索 20 条、详情取到 flv/mkv 地址，**206 可拉流** |
| CNFLIX `drpy/cnflix.js` | drpy（HTML 站） | 分类 `/type/{slug}/`、搜索 `/vodsearch/?wd=`、详情 `/detail/{id}/`、播放页内嵌 `player_aaaa` | 分类 40 条、搜索 10 条、详情解出 4 集 m3u8，**首集 200** |
| 快车资源 | type:1 苹果CMS | `kuaichezy.com/api.php/provide/vod/` | 59 分类 / 127,999 部 / 首条播放 **200** |
| 360资源 | type:1 苹果CMS | `360zy.com/api.php/provide/vod/` | 51 分类 / 76,270 部 / 首条播放 **200** |

CNFLIX 的两个坑（都已在代码里处理）：
1. **搜索关键词必须自己 `encodeURIComponent`**——引擎是把原文直接拼进 URL，中文会失败；
2. **播放地址要解两层**：`base64解码` 后得到 `%XX` 串，再做一次 unescape 才是 m3u8；
3. 详情页没有直链，只能逐集打开播放页取，故**二级只解析第一线路前 4 集**（控制耗时）；
4. 海报是 `.avif`，部分播放器不显示，属外观问题。

### 13.2 订阅结构（9 源）

| # | 源 | 类型 |
|---|---|---|
| 1 | 🔐B站Cookie设置 | drpy |
| 2 | 🎬B站视频·站内点播 | drpy |
| 3 | 🎬虎牙视频·站内点播 | drpy |
| 4 | 🏆王者荣耀KPL赛事 | drpy |
| 5 | 📺B站直播 | drpy |
| 6 | 🎵酷狗MV | drpy |
| 7 | 🎬CNFLIX | drpy |
| 8 | 🌀快车资源 | 苹果CMS |
| 9 | 🌀360资源 | 苹果CMS |

7 个 drpy 源的 ext 全部钉在 `@c49a5a794ff2`；2 个采集源直连官方接口。本地逐个回拉验证：7 个 ext 均 200（Cookie 源偶发 jsdelivr 返回 0 字节，raw 侧确认为 13332 字节正常文件），2 个采集源接口均 200。

提交：`c49a5a79`（两个新脚本）→ 订阅 `3b3594ed`。

---

## 十四、真机第三轮反馈：酷狗扩板块 / CNFLIX 全集 / 快车360 空板块（2026-12-02 14:2x）

### 14.1 酷狗 MV：从 1 个板块扩到 9 个

探测结果（同一天实测）：

| 接口 | 结果 |
|---|---|
| `mv/hot?page=N&pagesize=20` | 可用，**总量 50**（3 页） |
| `mv/list?tag=all&page=1` | 可用，仅 **6 条**（编辑精选） |
| `mv/recommend` | 可用，顶层直接是分组：`mainland / hktw / japan / korea / west / new / live / hot`，**每组 4 条** |
| `mv/rank`、`mv/class`、`mv/tag`、`mv/search`、`mv/new`、`mv/rec`、`mv/special`、`mv/category`、`singer/mv` | 一律 `Access Deny ! No Actions !` 或「参数不合法」 |

所以板块只能做成：**热门MV / 内地 / 港台 / 日韩 / 韩国 / 欧美 / 新歌 / 现场 / 精选MV**（`class_url` = `hot&mainland&hktw&japan&korea&west&new&live&choice`）。
「推荐」类每类固定 4 条、内容偏旧（多为 2017 年前后），这是接口本身的数据，不是分页没做。

### 14.2 CNFLIX「只显示 4 集」——根因是集与线路认反了

详情页里 `/play/{id}-{A}-{B}/`，实测：

| 请求 | 得到 | 说明 |
|---|---|---|
| `622622-1-1` | `xiguam3u8` · `49457_...` | 第 1 集 · 线路 1 |
| `622622-2-1` | `xiguam3u8` · `49458_...` | **第 2 集** · 线路 1 |
| `622622-1-2` | `xiguam3u8` · `49458_...`（不同文件）| 第 1 集 · **线路 2** |

即 **A = 集数、B = 线路**。一个 34 集的剧，详情页 275 条链接 = 34 集 × 8 线路。
旧代码把 A 当线路、固定 A=1 取 B=1..8，再截断到 4 条 → 永远只出 4 集。

修法（不增加加载耗时）：

1. 二级只拉 1 次详情页，把 A 从小到大全部列出来（1..34 集全有），标签写「第N集」；
2. 每条记录的「地址」填播放页 URL（`https://www.cnflix.tv/play/{id}-{A}-{B}/`），**点开时才去解**；
3. `play_parse: true` + `lazy` 钩子：点第 N 集时才请求那一页，解 `player_aaaa` 得 m3u8；
4. `play_json: [{re:'*', json:{jx:0,parse:0}}]` 强制当直链播（否则引擎会把 `parse` 覆写成 1，走解析器）。

**这里有个容易踩死的引擎细节**：`playParse` 里是
`if(!rule.play_parse || !rule.lazy){ 走直链 } else if(rule.play_parse && rule.lazy) { eval(lazy) }`，
即 **`play_parse: false` 会让 `lazy` 完全不执行**。之前 KPL 用 `play_parse:false` 没问题，是因为它二级直接给了直链。

实测：`detail 622622` → 34 集 × 2 线路；`play .../622622-5-1/` → `{"jx":0,"parse":0,"url":"https://vip.dytt-kan.com/.../index.m3u8"}`，直链 200。

### 14.3 快车 / 360「所有板块无内容」——一级分类是空壳

type:1 直连时，App 的分类完全来自接口 `ac=list` 的 `class`，**不能裁剪**。而这两站的一级分类实测 `total=0`：

| 站 | 空壳分类（total=0） | 有内容示例 |
|---|---|---|
| 快车（59 类） | 电影1 / 电视剧2 / 综艺3 / 动漫4 / 科幻片9 / 恐怖片10 / 日剧16 / 港剧17 / 台剧18 / 纪录片20 / 大陆综艺25 … | 剧情片11 **22812**、喜剧片7 **8094**、国产剧13 8635、动作片6 5117、日韩动漫30 4545、反转爽剧65 3900、4K电影62 256 |
| 360（51 类） | 电影1 / 连续剧2 / 综艺3 / 动漫4 / 体育17 / 篮球42 … | 爽文短剧46 **28400**、剧情片11 **16760**、国产剧13 4628、喜剧片7 4071、动作片6 3870、国产动漫38 2715 |

所以点「电影」「电视剧」就是白屏——这不脚本的错，但可以绕开。

处置：**改成 drpy 包装**（`drpy/kuaiche_vod.js` / `drpy/s360_vod.js`），自己定义 `class_name/class_url`，只留实测有量的 14 类：

- 快车：动作片、喜剧片、爱情片、剧情片、4K电影、战争片、国产剧、欧美剧、韩剧、泰剧、日韩综艺、国产动漫、日韩动漫、反转爽剧
- 360：动作片、喜剧片、爱情片、科幻片、剧情片、悬疑片、国产剧、欧美剧、韩国剧、大陆综艺、日韩综艺、国产动漫、日韩动漫、爽文短剧

另外：**快车不支持搜索**（`?ac=detail&wd=` 返回「暂不支持搜索」），`searchable` 置 0；360 搜索正常（`庆余年` → 3 条）。

### 14.4 本轮实测

| 源 | 首页推荐 | 分类 | 搜索 | 详情/播放 |
|---|---|---|---|---|
| 酷狗MV | 20 | 9 板块（热门 20 / 推荐 4 / 精选 6） | 20 | 取址到 flv/mkv |
| CNFLIX | 40 | 7 板块，每页 40 | 10 | **34 集 × 2 线路**，lazy 解出 m3u8 200 |
| 快车 | 20 | 14 类，每页 20 | —（站方不支持） | 单集 m3u8 200 |
| 360 | 20 | 14 类，每页 20 | 3（庆余年） | 36 集，首集 720P m3u8 200 |

### 14.5 提交

| 文件 | commit |
|---|---|
| `drpy/kugou_mv.js`（9 板块） | `d0d24ba1` |
| `drpy/cnflix.js`（全集合 + lazy + 2 线路） | `d0d24ba1` |
| `drpy/kuaiche_vod.js`（新增，精简 14 类） | `d0d24ba1` |
| `drpy/s360_vod.js`（新增，精简 14 类） | `d0d24ba1` |
| `output/vod_platform_all_test_v2.json`（9 源全钉 `@d0d24ba1`） | `0fc84848` |

地址：

```
https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@0fc848481acf5967ade857ded935c545554b7fbb/output/vod_platform_all_test_v2.json
```

**顺带一条通用教训**：drpy 的列表项字段必须是 `url / title / img / desc`（引擎 `setResult` 只认这几个），
写成 `vod_id / vod_name / vod_pic` 会得到「数量对、内容全空」的列表；`vod_*` 只在二级 `VOD = {...}` 里用。

---

## 十五、真机第四轮：CNFLIX 时有时无 / 酷狗板块薄 / 搜索无结果 / 取消登录源（2026-12-02 15:2x）

### 15.1 CNFLIX「有时能播、有时无资源」——一半是我这边的转义 bug

这个必须认：写 `lazy` 时，正则里的 `\/` 在一个 JS **模板字符串**里会被当成转义，落到运行时就变成 `/`，
于是 `match(/\/play\/.../)` 变成 `match(//play/.../)` —— `//` 开头就是注释，后面整行被吃掉，
引擎 `eval` 直接抛 `Unexpected token 'var'`，`lazy` 整体失效，播放地址退回那个播放页 URL，
真机表现就是「点开没资源」。

修法两条：

1. **模板字符串里的正则一律双写反斜杠**（`\\/`、`\\d`、`\\s`）。文件里必须是两个字符，运行时才是一个；
2. 顺手加了个检查器 `maotv_tmp/check_hooks.js`：把每个规则文件 eval 出来，对所有 `js:` 钩子逐个 `new Function()` 编译，
   一次性揪出这类「看着对、跑起来炸」的钩子。9 个文件现已全部通过。

另外把「线路兜底」做进 `lazy`：同集的 B（线路）有 1..N 条，第一条 CDN 抽风时自动接着试 2、3，最多三次。
实测 `622622-5-1` → `vip.dytt-kan.com/...index.m3u8`，`622622-20-1` → `vod1.maowushi.com/...index.m3u8`，都 200。

**但要说清**：CNFLIX 的片源挂在 `svip.xgplay*.com`、`play.xluuss.com`、`vip.dytt-kan.com`、`vod1.maowushi.com` 这类第三方 CDN 上，
这些域名本身就会间歇性抽风或限流。三线兜底只能降低概率，不能保证 100%。

### 15.2 酷狗「后面的板块只有 5 个」——接口就这么点

`mv/recommend` 每个分组固定返回 4 条（个别 5~6 条），**没有分页参数**；`mv/list?tag=all` 只有 6 条。
唯一有量的是 `mv/hot`（50 条，3 页）。

所以现在的分类名里直接把条数写出来了：`🔥热门MV(50) / 内地(4) / 港台(4) / 日韩(4) / 韩国(4) / 欧美(4) / 新歌(4) / 现场(4) / 精选MV(6)`，
点进去之前就知道有多少，不至于再误会是加载失败。

清晰度一般也是同一原因：MV 源给的是 `sd` 档的 flv/mkv（四档里只有它常见有地址），码率由音源决定，不是高清片源。

### 15.3 搜索：脚本层三种来源都通过，设备端要排除「多配置抢时间」

脚本层实测（同一台机器、同一引擎）：

| 源 | 关键词「庆余年」 | 编码后关键词 | 备注 |
|---|---|---|---|
| 酷狗MV | 20 | 20 | 关键词宽松匹配 |
| CNFLIX | 10 | 10 | 站点自身也宽松 |
| 360资源 | 3 | 3 | 「周杰伦」→ 0，属正常无结果 |

三个源的订阅条目标记都是 `searchable:1`、`quickSearch:1`，`搜索` 钩子都显式用 `KEY` + `encodeURIComponent` 自建 URL，
不依赖引擎的 `**` 替换。本轮把站点超时从 15s 提到 **30s**。

**如果真机仍然只有 B站/虎牙出结果**，最可能是两件事，按顺序排查：

1. **同时启用了 v19 那份 744 源的配置**：全局搜索会按站点顺序并发，排在后面的站点常在总超时前没跑完，
   表现就是「前面的有、后面的没有」。测试搜索时先只启用本订阅；
2. **关键词本身没命中**：360 只有 7.6 万部、以国产剧为主，酷狗是 MV，CNFLIX 是海外剧集。
   建议先用「庆余年」这类确定存在的词验证机制，再判断内容覆盖。

### 15.4 取消登录源

单文件 mp4 通道封顶 720P 已多次实测确认，登录只影响画质不影响能否播放，且扫码在电视屏上识别不稳。
本轮把 `🔐B站Cookie设置` 从测试订阅里移出（**脚本仍留在仓库**，`B站Cookie配置步骤.md` 也在，将来要用可以直接挂回来），
订阅从 9 源降到 8 源。

### 15.5 提交

| 文件 | commit |
|---|---|
| `drpy/cnflix.js`（lazy 转义修复 + 三线兜底） | `b0634bf6` |
| `drpy/kugou_mv.js`（分类名标条数） | `b0634bf6` |
| `output/vod_platform_all_test_v2.json`（8 源，去登录，超时 30s） | `87a5caaf` |

地址：

```
https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@87a5caaf204268f2f6c4c1b22ac0358000fa9839/output/vod_platform_all_test_v2.json
```

---

## 十六、快车搜索能力定性（含证据）/ 移除酷狗（2026-12-02 16:0x）

### 16.1 快车：搜索是站方关掉的，不是脚本问题

把所有能找到的入口都试了一遍：

| 请求 | 返回 |
|---|---|
| `?ac=detail&wd=庆余年` | 39 字节纯文本 **「暂不支持搜索」** |
| `?ac=videolist&wd=` / `?ac=list&wd=` / `?ac=detail&t=0&wd=` / `?ac=detail&t=11&wd=` / POST body `wd=` | 同上，一律「暂不支持搜索」 |
| `?ac=detail&keyword=庆余年` | 返 200 和 10KB 数据，但 `total=128013`（等于全站总数）、前 5 条是「蓄谋已久的心动」等无关片 → **keyword 被忽略** |
| 网页搜索 `/index.php/vod/search.html?wd=` | 返回 499 字节**「系统安全验证 请输入验证码」**，加 Referer/Cookie/浏览器头也一样 |
| 镜像域 `kuaichezy.tv`/`.tv`/`.cc`/`.net`/`api.` | 000 或 520，无可用镜像 |

结论：**快车的搜索被站方彻底关掉**，API 直接拒绝、网页需要人机验证。这是供应商策略，任何脚本都绕不过去——
即使退回 `type:1` 直连，App 原生搜索打的还是同一个 `wd` 参数，同样只会收到「暂不支持搜索」。

因此 `drpy/kuaiche_vod.js` 保持 `searchable: 0`，站点名改为「🌀快车资源(精简14类·站方不支持搜索)」，避免再误以为是加载失败。

**它值得保留的理由**：同批对比的 5 个采集站里，只有快车有 `4K电影` 分类（256 部），
量子/极速/红牛/360 的分类表里都没有 4K 或蓝光类（实测）。所以它的定位是「4K + 128k 片库的分类浏览补充」，搜索交给 360 与正式版里的其他源。

### 16.2 移除酷狗 MV

板块条数受接口限制（每组 4 条、无分页、清晰度只有 sd 档），价值不足以占据一个源位，已从订阅移除。
脚本 `drpy/kugou_mv.js` 留在仓库存档，要用随时挂回。

### 16.3 当前 7 源

| # | 源 | 搜索 |
|---|---|---|
| 1 | 🎬B站视频·站内点播 | ✅ |
| 2 | 🎬虎牙视频·站内点播 | ✅ |
| 3 | 🏆王者荣耀KPL赛事 | ✅ |
| 4 | 📺B站直播(9分类) | — |
| 5 | 🎬CNFLIX(全集+lazy 三线兜底) | ✅ |
| 6 | 🌀360资源(精简14类) | ✅ |
| 7 | 🌀快车资源(精简14类·不支持搜索) | ❌ 站方关闭 |

提交：`c08df9a0`（订阅 v5）。

地址：

```
https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@c08df9a0aa3da7c138b242f25d4b5fc5a9adb6c4/output/vod_platform_all_test_v2.json
```
