# maoTV 项目交接手册（PROJECT HANDOFF · 唯一事实源）

> **本文件是 maoTV 项目的唯一事实源（Single Source of Truth）**，优先级高于任何一端 WorkBuddy 的本地记忆、历史会话或口头约定。
> 任何智能体（云电脑 / 本地电脑 / 其他）在接手本项目任何优化前，**必须先完整读完本文件**；完成优化后，**必须把关键信息回写到本文件并推送到仓库**。
> 最近更新：2026-12-02 晚（**家庭宽带实测收口**：正式版本点播 v21 / 直播 v13；旧版本已归档到 `archive/`）· 发布主体 commit `4348581c`、直播精选源钉版 `733e95ca`、报告修正 `3b0b7c94` · 云电脑接手请先读 `CLOUD_HANDOFF_2026-12-02_家庭宽带实测收口.md` 与 `交接_最新版优化说明_V21_V13_2026-12-02.md` · 仓库 HEAD 以线上为准
>
> ⚠️ 本文件下方历史快照仍部分停留在 v19/v11，属于历史记录；当前有效状态以上述收口文档和 `output/` 中 v21/v13 产物为准。

---

## 0. 给接手智能体的第一句话

这是一个**电视盒子/影视 App 的订阅源配置维护项目**。用户在电视端（FongMi 影视 / TVBox）用订阅地址加载直播和点播源。你的任务是持续优化这两份配置（去重、排序、过滤、补全），并保证线上地址始终可用。
**动手前先读第 1 节定律、第 3 节地址、第 5 节规则、第 10 节陷阱——这几节踩坑最多。**

---

## 1. 第一定律：双端协同定律（项目最高约定）

> **定律内容**：maoTV 项目由**云电脑 WorkBuddy** 与**本地电脑 WorkBuddy** 共同、平等地维护与优化。任一端产出的任何优化，都必须把"结论 + 方法 + 线上状态"回写到仓库内的本文件（`PROJECT_HANDOFF.md`）及经验库；另一端每次接手，必须先完整读取本文件再动手。本文件是唯一事实源，高于任何一端的本地记忆、缓存或历史会话。

**排班约定（用户 2026-11-30 明确）**：本地电脑端已在本地通过 WorkBuddy 正式接手本项目。**上班时间由本地电脑端完成优化，下班时间由云电脑端（本端）接手优化**。两端平等、可随时互相接续，但默认按该时段分工推进，避免重复劳动。

由此派生的**五条守则**（违反任一即为不合格）：

1. **先读后动**：任何优化开始前，先读本文件全文（尤其第 3/5/10 节），确认当前 commit、当前版本、既定规则，不凭记忆。
2. **写完即回写**：优化完成后，依次更新 ①线上配置 ②本文件状态快照与规则变更 ③版本台账 ④HTML/MD 报告 ⑤经验库，缺一不可。
3. **双端可接续**：所有记录必须写到"另一端拿到就能独立继续"的粒度——写清做了什么、为什么、用什么方法、文件放哪、下一步是什么。禁止只写"已处理"。
4. **仓库为准**：本地工作区的副本可能与仓库不同步；以 GitHub 仓库 `guaishouaotuman/maoTV` 上的本文件为准，本地改动完成后必须推回仓库。
5. **凭证不入库**：本仓库是 **Public**，任何 PAT / Token / 密钥严禁写进本文件、脚本或提交。凭证由各端使用者本地安全配置（见第 9 节）。

---

## 2. 项目现状快照（截至 2026-12-02，已按线上真实状态对齐）

| 项目 | 当前值 |
|---|---|
| 仓库 | `guaishouaotuman/maoTV`（**Public**，default branch `main`） |
| 线上订阅配置基线 commit | 点播 `610dd4be7071`（v19 内容）/ 直播 `2f883c621749`（v11 内容） |
| 仓库 HEAD（当前） | `6f7bdc0b8acf`（平台点播/直播源 v3 真机修复 + 6 站合并测试订阅 + 报告；正式配置未动） |
| 点播版本 | **v19**（744 点播源 / 72 解析源；豆瓣 jar sites[0] **永久第一**保持，金牌 drpy 后移属实测有意重排——用户 12-02 明确 v19 正常不回退、**金牌不再固定第二**；v16 精简无内容板块 → v17 🏆腾讯视频提第一梯队 → v18 空源移末尾当搜索源 → v19 清理 14 个死源）。**当前唯一有效点播地址 = `vod_fongmi_v19.json` / `vod_tvbox_v19.json`**；v18 及更早作废 |
| 直播版本 | **v11**（跳转文件 `fongmi_live_v11.json`/`tvbox_live_v11.json` → `iptv2_v11.m3u`，**335 频道 / 1682 线路**，9 组；v7 影视综艺组精品重构 → v8 补 21 个传统文化轮播(393频道) → v9 清 502 失效备用线路 → v10 清 67 个死频道(少儿77→36/游戏24→10/国际22→10) → v11 清假流+补 12 个严格验证源）。**当前唯一有效直播地址 = v11**；v10 及更早作废 |
| 版本基准 | `9a576f92569ffa4ba109d0f3a63a310e971133c0`（1096 源，永久锁定，用于回滚） |
| 当前保留版本 | 点播 v19 / v18 / v17…（v19 唯一有效，v18 及更早作废）；直播 v11 / v10 / v9…（v11 唯一有效，v10 及更早作废） |
| 订阅头像 | WorkBuddy 绿色机器人 logo，SHA 锁定 `47eed314b7a7d40267d6d5813e81748beb25f92f` |
| 自动更新 | 直播 `update.yml` 每小时（北京时间每小时第 5 分钟）；点播 `update_vod.yml` 每 4 小时 |
| 协同状态 | **本地端已正式接手（2026-11-30）**；排班：上班本地 / 下班云端；共执行机制见第 11 节，`TASK_BOARD.md` 为任务看板 |

### 2.1 直播同名频道与分组专项优化（2026-11-30 上午，本地端）

用户指令要点：所有频道只允许一条、每条下面多个源，不要出现多个同名频道；增加影视、游戏、儿童、动画片类视频源，要求高清起步且极速响应；影视只收网上轮播的、不要地方台影视频道；少儿与动画分组合并；地方台只留热门城市；国际台保留本机可打开且热门的；所有验证用本机网络实测。

可验证事实：

- 改动前线上直播文件存在同名频道：6 组显示名重复（「东方卫视4K」「南国都市」「浙江教科」「浙江民生」「浙江经济」「浙江钱江」），另有两条上游 EXTINF 的 `tvg-name` 被浏览器 UA 残串污染形成假频道。
- 归并键改为「规范化显示名优先 + 输出前 `dedupe_same_display()` 二次合并」，并新增 `sanitize_name()` 清洗 UA 残串；实测输出零同名重复。
- 分组由 8 组扩为 9 组：新增「游戏」；少儿与动画合并；影视组只保留网上轮播型频道（Cinemax / Pluto TV / Rakuten TV / CHC / 淘电影 / 欢喜剧场 / 都市剧场等）。
- **关键修正**：原 `exclude_groups` 里的「电影频道 / 电视剧频道 / 虎牙影视 / 斗鱼影视」正好把轮播影视整体过滤掉；已收敛为只拦点播的八项（春晚/历年春晚/点播电影/更新时间/测试/解说频道/原创IP/一起看），影视组由 101 个增至 400+ 个。
- 地方台按热门城市白名单精简，冷门偏僻地市台被剔除（单次生成剔除 2000+ 条原始条目）；湖北地市台全部保留并在地方组内优先。
- 国际台用本机 Windows 网络逐条探测 40 条线路，26 条可播、14 条不可播（Discovery 东南亚系列、新加坡、马来西亚、LLBN、天映电影等），只保留可播的热门台；「地方」组中的 94 条境外/英文名候选同样按本机实测筛选，保留 29 条。
- 新增源（均已实测 HTTP 200 可拉取）：`iptvorg-movies`、`CCSH-live`（首包中位数 148ms 最快）、`doms9-TV`、`iptvorg-classic/kids/series/comedy/entertainment`、`lituatui-M3UPT`、`fanmingming-itv`、`zhaozhaozha-vbsky-huya`、`mavin521-syiptv-dy`、`vbskycn-iptv4-hacks`。
- 「埋堆堆」溯源结论：`mddcloud.com.cn` 是点播站不提供 m3u；用户说的「网上那种轮播的」实为埋堆堆品牌的虎牙/YY 轮播直播频道，线路托管在 `live.metshop.top`，本机实测 27/27 全通。

### 2.2 湖北联通源替换 + 游戏组扩充（2026-11-30 下午，本地端）

用户指令：把湖北联通 RTSP 源换成能直接播的；游戏组也补充一些轮播源；并去 GitHub 活跃热门仓库（含直播软件仓库）查找可用源。

可验证事实：

- **原 RTSP 源实为零贡献**：`xiaoganjiulin90/IPTV-` 的「湖北联通闲鱼.m3u」117 频道中 108 条为 `rtsp://`，而 `parse_m3u()` 只接受 http/https，RTSP 从未被接收；剩余 9 条 HTTP 线路本机实测全部超时或 404。该源已从 `sources.json` 移除。
- **找到可公网直连的替代源**：湖北广电 IPTV 平台 `http://120.40.39.246:352/newlive/live/hls/<频道号>/live.m3u8`，本机实测 **37/37 全部可播**（HTTP/HLS，首包 100–450ms），含湖北卫视、湖北经视、湖北综合、湖北垄上、湖北影视、湖北教育，以及武汉新闻综合/电视剧/都市文体/教育电视台。
  - 频道号与名称的对应依据两处交叉验证：`best-fan/iptv-sources` 的 `cn_all.m3u8`（CCTV6=7、CCTV10=11、CCTV11=12、CCTV14=15、广东卫视=34、黑龙江卫视=38）与公开的「湖北IPTV(长江云TV)武汉移动版频道一览」编号体系完全一致。
  - 另有已实测可播的地市台：宜昌三峡综合/旅游生活（`liveplay.ycrmt.cn`）、荆门新闻综合（`stream.jmtv.com.cn`）、十堰新闻/十堰经济（`p8.vzan.com`）、武汉一台（`ls.qingting.fm`）、江夏新闻综合（`59.175.226.142`）。
  - 合计 **44 个湖北台**已作为 `sources/hubei_guangdian.m3u` 入库并接入 `sources.json`（含荆门教育旅游、荆门公共农谷两个台，以及湖北卫视的第二条冗余线路 `183.11.239.36:808/hls/46/`）。
- **已排除的湖北路径（避免他人重复踩坑）**：`itv.aptv.app/china-iptv/hblt.m3u` 整站 404；`simonyu2603/MyIPTV` 的「湖北长江云县市频道」74 条本机实测 0 可播（多数 `*.live.cjyun.org` 子域名 DNS 不解析）；恩山 tid=4083228 的 `39.135.x.x` 内网 IP 超时、`*-live21.cjyun.org` 与 `enshi-live21.cjyun.org` 因 `auth_key` 首段为过期时间戳（2021-12-31）返回 403、`stream.appwuhan.com` 返回 418、`cg01.hrtn.net` DNS 不解析、`p2bj.weizan.cn` 十堰三台 404。
- **游戏组扩充**：游戏源原先仅 2 个，现为 10 个轮播台（本机实测 9/9 可播）：Estrella Games、Pluto TV Game Shows、eSports Max TV、Gametoon、ESPNEWS、Esport3 Originals、World of Freesports、广州竞赛频道、天元围棋。已入库为 `sources/game_roundup.m3u`。
- 国内游戏台（游戏风云、哒啵电竞、爱电竞、赛事睛彩竞技、咪咕赛事等）线路全部走运营商内网 CDN 或带鉴权，本机实测超时/403，暂无法纳入；B 站游戏赛事直播地址带 `expires` 签名，本机实测 403，不作为订阅源使用。
- **`fetch_source()` 新增多地址回退**：支持 `urls` 数组，主地址失败自动切备用，解决 CDN 瞬时抖动导致整源丢失（2026-11-30 实测出现过 jsDelivr SSL 握手超时）。

---

### 2.3 海阔小程序改造为 drpy 源 + 金牌并入点播 v9（2026-11-30 下午，本地端）

用户指令：把微信目录 9 个海阔视界小程序 TXT 按此前网飞猫的方法改造为 TVBox 点播源，并把验证通过的部分并入点播源。

可验证事实：

- 9 个 TXT 全部是 v2 口令（`￥home_rule_v2￥base64://@名称@<base64>`），全部解码成功；解码 JSON 存本地工作区 `work/rules/`，分类报告见 `work/rules/改造报告.md`。
- 只有金牌是纯 REST API，其余 8 个深度依赖海阔专有运行时：瓜子影视是 `evalPrivateJS` 密文、影猫仓库/影视合集依赖 `x5_webview`、青豆剧场 37 页 100 万字符且含网盘登录、123TV 首页 404、聚阅与聚阅 v1 动态加载外部 JS、枫叶 4K 需把 `pdfa/pdfh/pd` 映射为 drpy `jsp.*`。
- 金牌签名算法为 `SHA1(MD5(query + key + t))`，密钥来自源文件。本机全链路实测：分类 30 条、详情取到剧集 nid、lazy 实时签名取到真实 m3u8。用户 TVBoxOSC 真机确认正常。
- 网飞猫在本机沙箱可跑通，但用户真机反馈服务端反爬无法获取数据，未纳入 v9。
- 新增 `drpy/jinpai.js` 与说明文件 `drpy/JINPAI_README.md`；点播 v9 曾把金牌置于 sites 首位，违背「豆瓣永久第一」定律；v10 已将豆瓣 jar 恢复 sites[0]、金牌 drpy 移至 sites[1]，其余 776 源不动。

排错记录（重要）：

- jsdelivr 对新建文件存在索引延迟：新推送的 `test_simple.json` 在 raw 源站 HTTP 200 但 jsdelivr 返回 404 超过 15 秒；已缓存文件 purge 后仍可能返回旧版本。这曾导致用户端反复出现"配置无法解析"。
- 根因排除顺序：先确认主配置在 TVBoxOSC 正常（用户确认），再确认订阅地址 HTTP 200 且 JSON 合法，最后定位到 CDN 缓存/索引层。改用 `gh-proxy.org` 代理 raw 地址验证即时生效。
- drpy 引擎主文件依赖 `assets://` 与同目录 JS 库，TVBox 内置解析器处理这些依赖；不能替换为不完整的引擎副本。配置中 api 使用仓库已验证的 maoystv 引擎 URL。

### 2.4 网飞猫二次改造（2026-11-30 傍晚，本地端）

用户反馈首版网飞猫在 TVBoxOSC 上因服务端反爬无法获取数据，要求换办法再试。

可验证事实：

- 根因一：首版脚本假设 drpy 的 `request` 返回 hex 字符串，但引擎实际返回 `res.content`。原海阔规则用 `fetch(..., {toHex:true})`，两者编码路径不同。已改为引擎原生 `toBase64: true`，解密函数兼容 base64/hex 两种输入。
- 根因二：引擎会自动注入 `Referer: getHome(url)`，原规则没有 Referer。已显式传 `"Referer": ""` 阻止注入；同时双写 `user-agent` 与 `User-Agent`，防止底层覆盖成浏览器 UA。
- 解密兼容函数 `wfmDecrypt` 的校验改为"可读文本"判定，不再强制含 `{`，否则 DoH 的 TXT（CSV 文本）会被误判失败。
- 本机验证通过：推荐 21 条、详情取到 m3u8。新增独立测试配置 `drpy/test_wfm2.json`（只含网飞猫 v2），不影响已正常的金牌 v9。
- 状态：**待用户真机验证**。若通过，再决定是否并入点播 v10。

### 2.5 红果短剧点播自改造 + 测试订阅（2026-12-01 早，云端）——**待本地端实测**

完整交接见仓库根目录 `CLOUD_HANDOFF_2026-12-01.md`（本地端接手先读）。要点：

- 用户给两个海阔 v2 规则要求「优先自改、行不通多抓接口、分辨参考价值」。规则A「红果果短剧AI」= `hongguoguo.tv` MACCMS 纯 REST → 已改写为 `drpy/hongguo_duanju.js`；规则B「红果短剧 v277」= 字节 fqnovel 官方 API（spade/argus 设备签名 + gitee 外链 eval + registerkey 解密），作者真机都因权限无法播放 → 判定不可移植、未采用。
- 脚本按**金牌真机写法**二次修正定稿：rule 加 `homeUrl/url/searchUrl` 模板驱动翻页、列表 URL 转绝对、`lazy` 返回对象 `{jx:0,url,parse:0}`、修复模板区正则 `\/`→`\\/` 转义 bug。端到端实测：推荐24/一级24/搜索17/二级取到m3u8/lazy对象，全通过。
- 多抓接口：360zy（7.6万部，爽文短剧 id46 共 28291 部）为真正新增候选；其余 4 个已在线上 v11。
- **已推测试订阅 `output/vod_test_hongguo.json`**（CDN+raw 均 HTTP200 验证），只含红果改造源 + 360zy 对照源，供本地真机实测。**线上正式配置仍未改，仍 v19/v11**。
- **待本地端**：实测测试订阅 → 判读（列表+播放都好→并入出v12；列表好但播不了→脚本对只是CDN问题，用360zy兜底出v12；对照也播不了→本地网络/导入问题）→ 出 v12 后全套文档回写并推仓库 → 主动输出新地址。
- 经验：LRN-20251201-004；commit：`df48847`→`c64b0a7`→`2d3b154`→`957c9b2`。

### 2.6 平台点播源 v2 修复 + Cookie 配置中心 + 五源合并测试订阅（2026-12-02 早，云端）——**待推送 + 真机实测**

用户 4 点反馈（点播源真机空白/搜不到、要登录界面、虎牙原画、合并直播源推送测试版）全部落实，本地工作区 `/workspace/平台点播源/` 已就绪：

- **根因（点播源真机空白/搜不到）**：①B站 `x/web-interface/search/type` 必须带 `buvid3` Cookie，否则返回 HTML 风控页而非 JSON——v1 搜索勾子未带 Cookie，解析器拿到 HTML→0 条；②v1 缺 `class_name/class_url/homeUrl/url/searchUrl` 模板，引擎不知分组、勾子 input 不按模板注入（对比红果/金牌真机写法）。实测证据：不带 Cookie=HTML、带 buvid3=`code:0` 20 条。
- **v2 修复**：两个脚本补齐模板驱动 + 分组板块（B站8组热门词、虎牙20组游戏/短剧分类），所有请求统一经 `blRequest()/hyRequest()` 带 Referer+Cookie；B站列表图 http→https、虎牙图 `&amp;` 修复。Node harness 端到端实测：B站推荐/一级/搜索各20条、二级取720P直链、lazy返回对象；虎牙推荐/一级20条、搜索6条、二级取 `definition=yuanhua` 的1080×1920原画并标注「原画/超清/高清」、原画排首位。
- **登录界面（Cookie 配置中心）**：调研确认 TVBox/FongMi/影视仓无网页弹窗登录框，drpy2 唯一输入口是搜索框。新增 `drpy/cookie_config.js`：用户搜索框粘贴 B站完整 Cookie（含 SESSDATA）→ `setItem('mao_bili_cookie')` → B站源 `blCookie()` 读取切登录态；`__clear__` 清除。网盘（夸克/UC/阿里）Cookie 属 App 原生「设置→网盘配置/扫码登录」，非 drpy 源范围，仅做说明。实测保存/读取/打码显示/清除全通过。
- **清晰度上限定论**：B站免登录 mp4(fnval=0) 最高 qn=64=720P，1080P+ DASH 需 SESSDATA（音画分离，TVBox 兼容差），故免登录锁定720P、登录态可解锁更高；虎牙直播 `rateArray` 有蓝光4M/超清，v5 已输出全部 flv 线路 failover，即最高可达。虎牙点播原画档已实现。
- **新增王者荣耀 KPL 赛事点播源**（用户追加）：腾讯视频搜索 API 需 ckey 签名（返回 `ret:10401`）且网页 JS 渲染、王者营地 SPA+接口签名，均无免签接口 → 按项目「可移植性分辨」原则不硬啃；改用虎牙（真原画 `definition=yuanhua` 1080×1920）+ B站（2026 年度总决赛/2016 冠军杯等历史回放最全，免登录 720P）双平台聚合做 `drpy/kpl_vod.js`，6 个分组、搜索同时搜虎牙+B站合并、原画优先排首位。实测推荐6/B站2026总决赛20/双平台搜索26/虎牙二级原画1920/B站二级720P，全通过。
- **六源合并测试订阅**：`output/vod_platform_all_test.json`，含 6 站（🔐Cookie配置中心 + B站/虎牙点播v2 + KPL赛事 + B站/虎牙直播v5），ext 用 `@main` 固定版本地址。**本地工作区已就绪，待用户提供 PAT 推送仓库（MCP 写入仍 403）→ CDN+raw 验证 → 主动输出新地址；线上正式配置仍未动，仍 v19/v11**。
- 相关文件：`/workspace/平台点播源/{bilibili_vod.js,huya_vod.js,cookie_config.js,kpl_vod.js,vod_platform_all_test.json}`；任务 T-20251202-01；报告 `修复报告_2026-12-02.md`。

### 2.7 六站真机全空的根因：jsDelivr `@main` 下发 v1 旧文件（2026-12-02 上午，本地端）

真机反馈：6 站全部无分组、无法搜索；昨天的 B站/虎牙直播源也变成「看不到任何分组和视频」。

**根因（sha1 比对实证）**：订阅里 6 个 `ext` 全部指向 `@main`，而 jsDelivr 对这批文件一直下发**首版 v1**。`drpy/bilibili_vod.js` 的 `@main` 是 6218 字节的 v1（注释「哔哩哔哩点播源」），**没有 class_name/class_url/homeUrl/url/searchUrl**；`@f437b8170794` 才是 8599 字节的 v2。v1 缺分组模板 → 引擎不知道分类、input 不按模板注入 → 界面就是「无分组、搜不到」。其余 5 个文件 hash 同样不一致。脚本本身在真引擎测试台里分组/推荐/分类/搜索/详情全部正常。

**处置**：purge 7 条路径（6 个 ext + 订阅 JSON），全部 `finished`；复验 6 个文件 `@main` 与 `@f437b8170794` hash 完全一致，即 @main 已下发正确内容。

**已推送（2026-12-02 09:2x，网络恢复后）**：
- `drpy/bilibili_live_v6.js`（HLS 优先 `playUrl?platform=h5` + 原画 FLV 回退，9 分类 15 条）commit `0cee1c25`；
- `drpy/huya_live_v6.js`（flv 全量 http→https 多线去重，4 分类 20 条）同 commit；
- `drpy/bilibili_vod.js` 修播放 403：`playurl` 改用 `platform=html5&high_quality=1`，返回 `upos-sz-mirror*.bilivideo.com`，**无 Referer 直接 200/206 可下载**（原 pc 平台返回 `*.edge.mountaintoys.cn`，不带 Referer 必 403）commit `660a862e`；
- 新测试订阅 `output/vod_platform_all_test_v2.json`：6 站 ext 全部钉 `@660a862e8ba3`，永不落 @main 缓存，commit `686cf49f`。

**新地址（平台源测试用，非正式配置；线上正式仍 v19/v11）**：
```
https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@686cf49fe1cb26c783d69a85a4454d07b8317b3d/output/vod_platform_all_test_v2.json
https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/vod_platform_all_test_v2.json
```

**新增铁律（并入第 10 节陷阱）**：ext 不要长期挂 `@main`；新文件改内容后 jsDelivr 会继续下发首版。要么换文件名、要么钉 `@<commit>`、要么每次 purge。判断「脚本问题 vs 分发问题」的最快办法：比对 `@main` 与 `@<commit>` 同文件 sha1，不一致就是分发问题，别再改脚本。

### 2.8 第五轮真机反馈处理（2026-12-02 上午，本地端）

| 反馈 | 结论 | 处置 |
|---|---|---|
| KPL 点开「没有找到数据」 | 引擎会把 id 拼进 `detailUrl` 再交给二级，`/^bili_/` 判断永远失败 → 走虎牙分支 → 播放地址为空 | 二级/lazy 改正则 `/bili_([0-9A-Za-z]+)/`、`/huya_(\d+)/`，commit `e1ebc9e9` |
| B站点播只有 720P | 免登录 `accept_quality=[64,16]`，**720P 是硬上限**；真机 B站 App 能 1080P 是因为带登录态 | 配 `bili_cookie`(含 SESSDATA) 时先试 qn=80/74；线路名按实际 quality 标 1080P/720P/360P |
| 虎牙 KPL 要 4K | 站内视频 `definition` 只有 yuanhua(1080×1920)/1300(720×1280)/350(360×640)，**无 2160 档** | 站内视频做不到 4K；4K 仅直播可能有，取决于推流 |
| 虎牙直播 4 秒转圈黑屏 | `*.hls.huya.com` m3u8 一律 403（任何参数/Referer 都无效）；flv 服务端稳定（https 8 秒 1.08MB）。B站直播 https 正常 → 疑在 flv 302 跳 IP-CDN | 新增 `huya_live_v7.js`：同房间 `TX-HTTP/TX-SSL/HS-HTTP/HS-SSL` 多线、http 在前，真机切线路定位 |

测试订阅 v2 已改为 6 站全钉 `@e1ebc9e9`，commit `759e9a47`。

### 2.9 Cookie 设置源重做（2026-12-02 上午，本地端）

旧 `drpy/cookie_config.js` 没有 `class_name/class_url`、`searchable:0` → 真机进去就是空白，等于无法登录。
已重做为 4 个分类（使用说明 / 粘贴Cookie / 当前Cookie / 清除Cookie），搜索框粘贴整串 Cookie 即保存，
保存后立即读回校验。同时把 `cookie_config`、`bilibili_vod`、`kpl_vod` 的 `title` 统一为 `maoTV平台源`——
引擎 `RKEY = key || "drpy_" + rule.title`，title 不同则 `getItem` 命名空间不同，Cookie 无法跨源共享。
并在 B站点播源的搜索钩子里加了同样的 Cookie 拦截作为兜底。commit `59a85bc2`，订阅 `de8106c9`。
**遗留待真机确认**：html5 平台在登录态下是否真的下发 1080P mp4。
电视端逐步操作手册见仓库根目录 `B站Cookie配置步骤.md`（含取 SESSDATA、三种粘贴形式、成功/失败判读、撤销与安全提示）。

## 3. 订阅地址（唯一有效 · 电视端填这些）

> **任务完成后必须主动给用户输出新版地址**，输出规范（何时输出 / 输出哪几个 / 回复模板 / 验证 / 常见错误）见仓库根目录 `ADDRESS_OUTPUT.md`。点播出新 vN 必须报新地址；直播地址不变但汇报时列出 4 个供确认。

```
【FongMi 影视（推荐）】
直播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/fongmi_live_v11.json
点播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_fongmi_v19.json

【TVBox / TVBoxOSC 老盒子】
直播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/tvbox_live_v11.json
点播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_tvbox_v19.json
```

- **红果改造测试订阅（非正式、仅本地实测用，勿当成日常地址）**：`https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_test_hongguo.json`（只含红果改造源 + 360zy 对照源）。实测完按第 2.5 节判读决定是否出 v12；出 v12 后此测试订阅作废。
- **直播/点播必须分开填，不可混填**。FongMi 与 TVBox 的直播格式不同（前者 http m3u 直链、后者 proxy 经典格式），不可互换。
- 直播 v11 底层文件：`output/iptv2_v11.m3u`（主，335 频道 / 1682 线路）+ fastly/raw 备用线路；跳转文件 `fongmi_live_v11.json`/`tvbox_live_v11.json` 指向它。旧 v10 及更早均已作废。
- **地址格式铁律（用户明确要求）**：点播用文件名末尾版本号 `vod_fongmi_vN.json` / `vod_tvbox_vN.json`，**只递增末尾 N**，不加 `@SHA`、不加 `@tag`。直播同样遵循 vN 递增（`fongmi_live_v11.json` → `iptv2_v11.m3u`），用 `@main` 引用。换新文件名=新路径，可绕开 jsDelivr 顽固缓存。
- 旧地址全部作废：点播 `_v18.json` 及更早、`@73be4835`、`@125bdf7`、`@8cf880a`、`@b82a225`、`*_vod.json` 等；直播 `fongmi_live_v10.json`/`tvbox_live_v10.json`/`iptv2_v10.m3u` 及更早。
- **永久回滚基准**（仅回滚时用，含长 SHA）：`.../maoTV@9a576f92569ffa4ba109d0f3a63a310e971133c0/...`

---

## 4. 仓库结构与自动更新机制

```
maoTV/  (root)
├── README.md                  面向用户的部署/订阅说明
├── merge_iptv.py              【直播主脚本】拉取/去重/测活/画质+时延排序/全分组一频道多线路输出 ★已被我们改造并固化
├── build_final.py             生成 TVBox/FongMi 四套分离配置
├── make_htv_m3u.py            生成 htv 纯净版
├── sources.json / vod/        源清单（自动维护）
├── .github/workflows/
│   ├── update.yml             直播：每小时第 5 分钟跑 merge_iptv.py 重生成 iptv2.m3u
│   └── update_vod.yml         点播：每 4 小时聚合
└── output/
    ├── iptv2_v11.m3u   直播 m3u（v11，335频道/1682线路）
    ├── fongmi_live_v11.json / tvbox_live_v11.json   直播配置（v11 当前有效）
    ├── vod_fongmi_v19.json / vod_tvbox_v19.json   点播配置（v19 当前有效，744源/72解析，豆瓣第一+实测重排）
    └── logo_workbuddy.png
```

**最关键的机制认知**：仓库有自动更新工作流，**每小时会用 `merge_iptv.py` 重新生成 `output/iptv2.m3u`**。所以：
- 直播源的任何改动，**必须同时改静态产物（iptv2.m3u）+ 生成脚本（merge_iptv.py）**，否则下个小时被打回原形。
- 同理，HEAD 会因工作流的 chore 提交而漂移，**推送前必须实时取 HEAD**（见第 8 节模板）。
- 只推静态文件是不够的——务必改脚本。

---

## 5. 规则体系（既定规则，改动前必读）

### 5.1 直播 / 点播分离
- 两份配置严格分离，不做合集。直播只有 `lives`，点播只有 `sites`。
- 直播 9 个分组顺序（固定）：`央视 → 卫视 → 地方 → 港澳台 → 新闻 → 少儿 → 游戏 → 影视 → 国际`（**国际永远后置**）。「游戏」为独立分组；少儿与动画合并为一组。
- **一频道一条目**：任何频道名在全部分组只出现一次，其下挂多条线路，禁止同名频道并存。
- **影视组只收网上轮播影视**（院线/剧场/电影轮播/综艺轮播等），地方台影视频道不进影视组；点播话术（`电影_XX`、`XX说电影`、方括号标题）全部排除。
- **地方台精简**：只保留热门城市与主流类型台，冷门偏僻地市台整体剔除；湖北地市台全部保留并在地方组内优先排序。
- **国际台按本机实测筛选**：只保留本机探测可打开的热门国际台。
- 组内频道顺序：央视 CCTV-1 第一（数字台按号升序）、卫视按人气榜、地方**十堰/湖北最优先**再热门城市、其余按热度关键词。

### 5.2 命名与图标梯队（一梯队一图标，用户高度重视）
| 图标 | 梯队 | 说明 |
|---|---|---|
| 🔍 | T0 | 搜索源 / 豆瓣 jar（**豆瓣 jar 永久第一且唯一**，删掉豆瓣 js） |
| 🌀 | T1 | 第一梯队采集站（主力），名称格式 `🌀 [实测ms] 名称` |
| ⚡ | T2 | 脚本源（drpy/js/py） |
| ♻️ | T3 | 兜底/备份源 |
| 📦 | T4 | csp 通用 |
| 🔧 | T5 | csp 专用 |
- 用户要求"混元标识"放第一梯队考虑；T1 用 `🌀`。
- 源名称统一：去杂乱 emoji，按梯队加统一图标。

### 5.3 点播排序（多榜综合 + 本地实测浮动）
1. **榜单骨架**：参考活跃热门仓库前置源作主干：mylazily/ziyuanzhan（带 ok/down 实时监控）、libretv-source-list、lubin776 FongMI 线路、qist/tvbox、Lightconer、cluntop 等。综合分 = 平均榜名次 − 上榜数×8 + down 惩罚 + 本地失败惩罚。
2. **本地实测浮动**：后台 ≥5 轮采样取中位数，区分"真失效(0/5)"与"偶发波动"。
   - 秒显大厂图床：delta −17；偏慢：+2；转圈小众图床：+8（后置）。
   - 失效源（榜+本地互证）保持 ♻️ 兜底，不硬塞前排。
3. **首屏判据 = 海报图床质量**（不是播放首包！）：
   - 大厂 CDN 图床（秒显）：`iqiyipic / ykimg / hdslb / qpic / gtimg / qq.com / doubanio / qhimg / baidu / 360 / sinaimg / sohu / 163.com / byteimg / ixigua`。
   - 小众转圈图床（后置）：`hhmage.com / hongniuzyimage.com / image.huyajs.com`。
   - 沙机房几百 ms 的源，手机运营商网络可能 20 秒+转圈——沙箱测速不可直接当手机体验。
4. **毫秒标记 = 真实首屏耗时**（API 中位 + 海报加载），不是播放首包。

### 5.4 直播排序（画质 + 大厂 CDN + 首包时延，全分组一频道多线路）
- **一台一频道多线路**：全部分组同名频道归并为一台，多条线路挂同一 `#EXTINF`（App 端一台、可切源）。唯一线路零丢失。
- **同名彻底消除**：归并键优先用规范化显示名，输出前再用 `dedupe_same_display()` 兜底合并一次；并用 `sanitize_name()` 清洗上游把浏览器 UA 注入 `tvg-name` 造成的残串与假频道。
- **高清起步仅作用于新增垂类**（影视 / 游戏）：这些组的标清线路降权后置；央视、卫视、地方、港澳台、新闻、少儿等基础频道不做任何线路剔除。
- **源多地址回退**：`fetch_source()` 支持 `urls` 数组，主地址失败自动切备用地址（2026-11-30 为 CDN 抖动新增）。
- **不误并**：CCTV-4 亚洲/欧洲/美洲、CCTV-4K/8K、CCTV-5+ 各自独立；十堰/湖北、卫视人气、CCTV-1 第一的组内顺序不变；国际后置。
- **线路感知排序**（`quality_score` + `source_rank`，已在 `merge_iptv.py` 固化）：
  - 画质：4K/8K/UHD +100、1080P/HD +60、720P +40、SD +10；备用线 −3。
  - 大厂 CDN 加权 +70：`kwimgs / mgtv / bestv / qpic / iqiyipic / ykimg / cctvplus / cctv.com / youku / sohu / ifeng / qq.com / gtimg / byteimg / ixigua / hdslb / sinaimg / 163.com / douyin / cztv / cztvcloud`。
  - 慢源降权 −25：`slowlive / freetv.fun / vzan.com`；测试签名 `auth=testpub` −12。
  - 首包时延：24 并发实测 `probe_stream` 取 `latency`；`source_rank = quality*4 + lat_bonus*5`，`lat_bonus = max(0, 30 − latency*10)`。**画质与时延权重必须同量级**（否则低时延大厂源被画质压制沉底）。
  - 死链 −100000 沉底但**保留**（零丢失）。

### 5.5 版本管理（基准永久保留 + 滚动保留 3 版）
- 工具：`/workspace/maoTV版本管理/versions.py`（list / add / check / sweep / rollback 基准），台账 `versions.json`。
- 规则：基准 `9a576f9256` 永久锁定；优化迭代滚动保留最近 3 个，超出移入 archived 并清本地快照；每次迭代 `add` 后自动滚动。
- 命令：`python3 versions.py add <40位SHA> "描述" <源数>` → `sweep` → 更新报告。

---

## 6. 方法论（各类优化怎么做）

### 6.1 首屏感知判据（点播）
模拟 App 首屏 = 分类 + 视频列表 + 海报图。判据是**整页海报图床质量**，不是播放首包。按 5.3 的大厂/小众图床白名单分档。用户实测过建安秒显、火狐/虎牙/豪华转圈——就是图床差异。

### 6.2 源补全（从热门仓库扩源）
1. 用 GitHub API 搜活跃热门仓库（`tvbox stars:>300 pushed:>近3月` 等），抓其配置的全部 `sites`。
2. 按 api URL / **host 归一化**与当前源去重（同 host 不同 path 视为已覆盖）。
3. 过滤成人/擦边/本地代理/127.0.0.1。
4. 多仓共识（≥2 仓上榜）+ 5 轮实测双门槛。
5. 新源排序遵守"榜单骨架 + 实测浮动"，**不动原有源顺序**。
6. 直播补全只补**开放可播**频道；地理锁（cmvideo.cn 实测 403）、付费、auth 签名流（源站 `38.75.136.137:98` 需签名，构造 URL 返回 `sign error`）一律不补。

### 6.3 成人源防护（血泪教训）
- **必须内容级审计**（实测每个采集站返回的视频标题 + 分类），**绝不能只按名称/host 关键词过滤**——乐播/奥斯卡/CK/玉兔/森林/滴滴名称普通但内容是纯成人站，v7 就是这么漏进来的。
- 审计输出**只给源名 + 命中数 + 比例，绝不展示成人内容明细**（否则触发对话中断 "Sorry..."）。
- 带"伦理片"分类但首页内容正常的行业采集站：保留，用 `categories` 白名单屏蔽成人分类（伦理片/伦理/港台三级/韩国伦理/西方伦理/日本伦理/里番动漫/两性课堂），App 端不可见但首页不受影响。
- 脚本用 Write 工具写，不用 heredoc（中文+特殊字符解析错误）；大文件分步写。

### 6.4 解析源（parses 字段）
- 从热门影视仓 `output/*.json` 的 **parses 字段**抓（采集源配置里没有 parses）。
- 沙箱无法可靠实测解析源（App 需特定 UA/referer/JS/JSON 二次解析，沙箱 GET 拿不到 ≠ 不可用）→ **不要追求沙箱实测精简**，应全量收录热门源（当前 72 个：内置 5 + 热门分级 67）+ 按可信度分级排序，让 App 自己试。
- 播放链接约 90% 是自带 m3u8/直链，无需解析；真正需解析的是爱奇艺/优酷/B站/芒果/腾讯。

---

## 7. 标准操作流程 SOP

### SOP-A：点播迭代（加源 / 排序 / 过滤）
1. 读本文件 → 抓当前线上 vN 配置 → 按 5.2/5.3 规则改 `sites`（新增/排序/过滤）。
2. 成人源按 6.3 内容级审计；新源按 6.2 补全。
3. 生成 `vod_fongmi_v(N+1).json` 与 `vod_tvbox_v(N+1).json`（内容相同，文件名版本号递增）。
4. 用第 8 节 Git Data API 模板推送（实时取 HEAD）。
5. purge CDN → 验证 HTTP 200 + 源数/解析数。
6. `versions.py add <新SHA> ...` → 更新 HTML/MD 报告 → 回写本文件状态快照 → 推仓库。

### SOP-B：直播改动（合并 / 排序 / 加频道）
1. 读本文件 → 抓线上 `iptv2.m3u`。
2. **同时**改静态产物和 `merge_iptv.py`：静态用探测+感知排序生成（见 5.4）；脚本改 `write_m3u` 输出逻辑 + `quality_score`/`source_rank`。
3. 端到端验证：`python3 merge_iptv.py --no-probe` 确认下次自动更新仍产出合并排序版（零丢失、分组顺序不变）。
4. 推 `iptv2.m3u` + `iptv.m3u` + `htv.m3u` + `merge_iptv.py`。
5. `purge.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/iptv2.m3u`（**正确格式，不带 cdn.jsdelivr.net 前缀**）→ 验证 CDN + raw。
6. 直播地址不变（v3），报告加说明 → 回写本文件 → 推仓库。

### SOP-C：回滚
- `python3 versions.py rollback 基准` → 取基准 SHA 的完整地址（`@.../output/...`）→ 临时替换订阅地址。基准永远可用。

---

## 8. 工具与脚本（凭证脱敏）

### 8.1 Git Data API 推送模板（**所有线上推送都用它，不用 git commit**）
```python
# PAT 从环境变量读，绝不硬编码！本地/云端各自配置 GITHUB_TOKEN
import os, requests, base64, time
TOKEN = os.environ["GITHUB_TOKEN"]          # ★ 必须由使用者本地提供，不入库
H = {"Authorization": f"Bearer {TOKEN}",
     "Accept": "application/vnd.github+json",
     "X-GitHub-Api-Version": "2022-11-28"}
API = "https://api.github.com/repos/guaishouaotuman/maoTV"

def api(method, path, **kw):
    for att in range(6):
        r = requests.request(method, API + path, headers=H, timeout=60, verify=False, **kw)
        if r.status_code < 300:
            return r.json() if r.text.strip() else {}
        if r.status_code in (502, 503, 504): time.sleep(2 * (att + 1)); continue
        raise RuntimeError(f"{method} {path} {r.status_code} {r.text[:200]}")
    raise RuntimeError("retry exhausted")

head = api("GET", "/git/ref/heads/main")["object"]["sha"]   # ★ 实时取，防工作流漂移
tree = api("GET", "/git/commits/" + head)["tree"]["sha"]
def blob(p):
    return api("POST", "/git/blobs", json={
        "content": base64.b64encode(open(p, "rb").read()).decode(),
        "encoding": "base64"})["sha"]
entries = [
    {"path": "output/vod_fongmi_vN.json", "mode": "100644", "type": "blob", "sha": blob("本地文件")},
    {"path": "output/vod_tvbox_vN.json", "mode": "100644", "type": "blob", "sha": blob("本地文件")},
]
nt = api("POST", "/git/trees", json={"base_tree": tree, "tree": entries})["sha"]
c = api("POST", "/git/commits", json={"message": "说明", "tree": nt, "parents": [head]})
api("PATCH", "/git/refs/heads/main", json={"sha": c["sha"], "force": False})
print("commit", c["sha"])
```

### 8.2 CDN 缓存刷新
```
https://purge.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/<file>
```
- 格式必须直接是 `/gh/...`，**不要带 `cdn.jsdelivr.net` 前缀**（否则 purge 失效）。
- `cdn.jsdelivr.net` 可刷新；`fastly.jsdelivr.net` 对 `@main` 的 purge 无效会滞后（备用线路，主线路正确即可）。
- 验证时 URL 加 `?t=<时间戳>` 绕过本地缓存。

### 8.3 关键脚本清单（云电脑 /tmp 为临时产物，本地端需按方法重建）
| 用途 | 脚本 | 状态 |
|---|---|---|
| 直播生成（合并+感知排序） | `merge_iptv.py` | ★已固化进仓库，持久化生效 |
| 版本管理 | `versions.py` / `versions.json` | ★在 `/workspace/maoTV版本管理/` |
| 直播静态合并+探测 | `build_full_merge.py` / `reorder_full.py` | 云电脑 /tmp 临时，方法见 5.4 |
| 直播持久补丁 | `patch_merge_all.py` / `patch_quality.py` | 云电脑 /tmp 临时，逻辑已并入 merge_iptv.py |
| 推送 | `push_full_merge.py` / `push_v8.py` | 云电脑 /tmp 临时，模板见 8.1 |
| 点播探测/构建 | `probe_firstscreen.py` / `probe_deep.py` / `build_vN.py` | 云电脑 /tmp 临时，方法见 6.1/6.2 |
| 内容级成人审计 | `audit_adult.py` | 云电脑 /tmp 临时，方法见 6.3 |

> **给本地端的提示**：`/tmp` 脚本是云电脑沙箱临时产物，重启可能丢失。真正需要长期保留的是**方法**（本文档 5/6 节）+ **已固化脚本**（`merge_iptv.py`、`versions.py`）+ **推送模板**（8.1）。据此可在本地端重建任意脚本。

---

## 9. 凭证与安全（重要）

- **本仓库是 Public**：任何 Token/PAT 严禁入库、严禁写进本文件或脚本、严禁进提交历史。
- PAT 由使用者在**各端本地安全配置**：推荐环境变量 `GITHUB_TOKEN`（见 8.1 模板），或本机 WorkBuddy 的 GitHub connector / CLI 凭据。
- 若某历史提交曾意外包含敏感串，需立即用 `git filter-repo` / GitHub 后台撤销对应 token，并视仓库为已泄露。
- 云端与本地端各自保管自己的凭证，**不互相传递明文**。

---

## 10. 已知陷阱（踩过的坑，务必避开）

1. **只推静态文件**：直播每小时被 `update.yml` 用 `merge_iptv.py` 覆盖 → 必须改脚本。
2. **HEAD 漂移**：工作流产生 chore 提交 → 推送前实时取 HEAD，用旧 SHA 会冲突。
3. **只按名称过滤成人源**：6 个伪装名称站漏进 v7 → 必须内容级审计（6.3）。
4. **内容审计展示明细触发中断**：只输出源名+判定+比例。
5. **heredoc 写中文脚本解析错误 / 大文件写入截断**：用 Write 工具，分步写。
6. **用播放首包当首屏判据**：错，必须看海报图床（5.3）。
7. **`@main` jsDelivr 缓存顽固**：点播换文件名 `_vN.json` 绕过；直播用正确格式 purge（8.2）。
8. **画质权重碾压时延**：低时延大厂 CDN 源沉底 → 画质*4 与 时延*5 同量级（5.4）。
9. **直播合并 key 误并**：CCTV-5+/4K/8K 要优先于数字台判断；CCTV-4 地区版独立。
10. **未验证就宣称"已处理"**：必须实际执行 + 线上验证 + 回写文档，才能回复完成。
11. **源站签名机制**：`38.75.136.137:98` 需 auth 签名，不能盲造频道 URL。

---

## 11. 双端协同约定与共同执行机制（云电脑 ↔ 本地电脑）

> **用户 2026-11-30 诉求**：本地端已接手；上班本地做、下班云端做；希望有机制让两端"共同执行同一任务"，且**具体在哪一端运行由用户自己定**。以下即落地方案。

### 11.1 协同总线 = GitHub 仓库（唯一协调层）
两端没有共享内存、不能互相发消息，但有同一个仓库。因此**仓库是唯一的协调层/事实源**：
- 所有任务、状态、指派、结论都写入仓库内的 `TASK_BOARD.md`（任务看板，见 11.2）与本文件第 2 节快照。
- 任一端每次接手先读这两个文件 + 最新 commit，再动手；写完立即推回仓库。
- 版本号（vN）全局递增、两端共用序列，避免撞号。

### 11.2 任务看板（TASK_BOARD.md）双端共执行机制
在仓库根目录维护 `TASK_BOARD.md`，每个任务一条记录，核心字段：

| 字段 | 取值 | 作用 |
|---|---|---|
| `id` | T-YYYYMMDD-NN | 任务唯一编号 |
| `任务` | 一句话描述 | 做什么（点播排序/直播合并/加源/审计…） |
| `runner` | `cloud` / `local` / `auto` | **用户指定的执行端**——用户改这个字段即决定在哪端跑 |
| `status` | `待办` / `进行中` / `已完成` / `阻塞` | 任务状态 |
| `claimed_by` + `lease_until` | 端标识 + 时间戳 | **租约锁**：认领端 + 过期时间，防两端抢同一任务 |
| `updated` + `note` | 时间戳 + 结论 | 每次进展留痕，供另一端接续 |

**认领协议（防冲突）**：任一端要执行某任务前，先用 Git Data API 原子地把该任务 `status` 改为 `进行中`、`claimed_by` 写自己、`lease_until` 写当前时间 + N 小时，再推仓库；只有把更新推成功才算抢到锁。`auto` 任务则由先认领的一端执行。租约过期（如 2 小时）未被更新，另一端可强制接管（视为上次执行中断，见 11.4）。

### 11.3 "在哪端运行由用户定"的三种方式
1. **看板指派（推荐，可远程）**：用户直接编辑仓库 `TASK_BOARD.md` 的 `runner` 字段（`cloud`/`local`/`auto`）；对应端下次读看板即领取指派给自己的任务。
2. **对话指派**：用户对某一端说"这个任务你来做"，该端按 11.2 认领协议抢锁并写入 `runner`/`claimed_by`。
3. **定时触发**：云端可由 WorkBuddy 定时任务在下班时段自动读看板、认领 `runner=cloud` 或 `auto` 的待办并执行；本地端上班时段同理领取 `runner=local`/`auto`。（定时任务需在对应端配置，云端已具备该能力。）

> 说明：仓库自带的 GitHub Actions（`update.yml`/`update_vod.yml`）**只能跑确定性脚本**（`merge_iptv.py` 等），不能做需要判断的优化（内容审计、排序决策）。需要智能判断的任务必须走上面的"端 + 看板"机制；脚本类的定时重生成继续交给 Actions。

### 11.4 排班接力与异常恢复
- **默认排班**：上班 → 本地端；下班 → 云端。一端接手时先看 `TASK_BOARD.md`：若有 `claimed_by`=自己且 `进行中` 的任务，接着做；若有租约已过期的 `进行中` 任务，判定为中断，重新认领后从 `note` 记录的进度继续。
- **同步时机**：任一端完成优化后，先推仓库（本文件第 2 节 + 看板 + 状态 + 报告数据），再在本地工作区留副本。
- **冲突处理**：以仓库为准；本地与仓库不一致时，重新拉取仓库版本覆盖本地，再叠加新改动。实时取 HEAD（第 8 节）防漂移。
- **任务交接**：若发现"上次优化未完成/状态不一致"，以第 2 节快照 + 仓库最新 commit 为准重新核对线上，不要假设。
- **经验沉淀**：每次新发现/新教训追加到 `HANDOFF_LEARNINGS.md`（= `/workspace/.learnings/LEARNINGS.md` 的仓库副本）并同步本地。

### 11.5 当前分工状态（2026-11-30）
- 本地电脑端：**已正式接手**（用户确认，已在本地通过 WorkBuddy 接手本项目）。
- 云电脑端：**不设定时任务**；仅在用户需要或本地关机时按需接手。当前已完成整体交接文档与机制固化。
- 双方均按第 1 定律"先读后动、写完即回写"执行。

### 11.6 用户调用提示词（见仓库 `PROMPTS.md`）
- 用户已明确**不启用定时触发**，改为按需调用：平时本地端调测，用户需要或本地关机时喊云端接手。
- 用户后续派活会说"接手 maoTV…"并附具体任务；完整提示词模板（首次接手/派活指定 runner/本地调测/云端接手/查状态/常见任务）见仓库根目录 `PROMPTS.md`。
- 任何端收到"接手 maoTV"类指令，先按提示词要求读本文件 + `TASK_BOARD.md` + 最新 commit，再按第 11.2 认领协议执行。

---

## 12. 接手检查清单（每次接手照做）

> **任务完成后该产出哪些文件，逐项对照仓库根目录 `OUTPUT_CHECKLIST.md`（必产出文件总表 + 分类型差异 + DoD 勾选清单 + 验证方法）。任一必填项缺失不得回复"完成"。**

- [ ] 读完本文件，尤其第 1 定律、第 3 地址、第 5 规则、第 10 陷阱
- [ ] 确认当前线上 commit / 版本 / 源数与本文件第 2 节一致（不一致以线上为准并回写）
- [ ] 配置好本地凭证（环境变量 `GITHUB_TOKEN`），确认可访问仓库
- [ ] 明确本次任务类型（点播 / 直播 / 版本 / 回滚）→ 走对应 SOP
- [ ] 直播改动：改静态 + 改脚本 + 端到端验证 + purge
- [ ] 点播改动：内容级审计成人源 + 榜单骨架 + 实测浮动 + 文件名版本号
- [ ] 推送后 CDNs 验证 HTTP 200 + 内容正确
- [ ] 更新 versions.py 台账、HTML/MD 报告（工作区只留这两份最新版）
- [ ] **回写本文件状态快照 + 经验库 → 推仓库**（双端协同定律守则 2）
- [ ] 回复用户时明确：当前唯一有效地址、作废地址、验证结果

---

## 附录 A：经验库索引（HANDOFF_LEARNINGS.md）

| 编号 | 主题 |
|---|---|
| LRN-20251129-001 | HTML+MD 每次同步、工作区只留最新版 |
| LRN-20251129-002 | 版本管理：基准锁定 + 滚动保留 3 版 |
| LRN-20251129-003 | 首屏转圈根因=海报图床，非播放首包 |
| LRN-20251129-004 | 榜单优先 + 后台多轮实测，不逐个手机测试 |
| LRN-20251129-005 | 多榜交叉加权 + 本地实测，建安不必第一 |
| LRN-20251129-006 | 榜单骨架 + 实测浮动，短版本号 `@vN` |
| LRN-20251129-007 | 去掉 `@` 段，仅文件名末尾 `_vN.json` |
| LRN-20251129-008 | 解析源抓取/多平台实测/去重精简 |
| LRN-20251129-009 | 解析源全量 72 + 分级，沙箱不可靠 |
| LRN-20251129-010 | 源补全方法：host 去重 + 多仓共识 + 5 轮实测 |
| LRN-20251129-011 | 成人源漏判教训：必须内容级审计 |
| LRN-20251129-012 | 直播央视重名合并 + 持久化到生成脚本 |
| LRN-20251130-001 | 直播全量合并 + 画质/CDN/时延感知排序 |
| LRN-20251130-002 | 双端协同定律：仓库为唯一事实源 |
| LRN-20251130-003 | 本地端已接手 + 上班本地/下班云端排班约定 |
| LRN-20251130-004 | 双端共同执行机制：TASK_BOARD 看板 + 租约认领 + 用户指定 runner |

## 附录 B：版本沿革（简述）

- 基准 1096 源 → 精简/复核多轮 → v4 榜单骨架首屏优化 → v5 多榜综合 → v6 解析扩充 72 → v7 热门仓库补全 783（含 6 个成人源漏判）→ v8 成人源清除 + 分类白名单，777 源 → v9 金牌 drpy 源并入 778 源 → v10 恢复豆瓣第一 → v11 全量实测+慢源降权 → v12~v15 迭代 → v16 精简 15 源无内容板块 → v17 🏆腾讯视频提第一梯队 → v18 空源移末尾当搜索源 → **v19 清理 14 个死源（744 源，当前唯一有效）**。
- 直播：v3 → v4 换名绕缓存 → v5 全量合并+感知排序(691→713频道) → v6 实测精品化(456频道/2145线路) → v7 影视综艺组推倒重建(372频道/1890线路) → v8 补21传统文化轮播(393频道) → v9 清502失效线路 → v10 清67死频道 → **v11 清假流+补12验证源(335频道/1682线路，当前)**。
- 直播：v3 配置 → 央视重名合并 → 全 8 组重名合并 + 感知排序（691 台）→ 9 组全量重构（汉字化/影视归位/真解码排序/713 台 2749 线路）→ **v4 换名绕缓存（当前唯一有效，v3 固定名作废）**。

---

**文档维护者**：云电脑与本地电脑的 WorkBuddy 共同维护（见第 1 定律）。
**下次优化请从更新第 2 节状态快照开始。**
