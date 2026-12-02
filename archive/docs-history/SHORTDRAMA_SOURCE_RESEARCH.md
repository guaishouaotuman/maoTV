# maoTV 高质量短剧/AI漫剧点播源调研报告

> 调研时间：2026-12-01（云端实测）
> 任务：为 maoTV 寻找比 360zy「爽文短剧」质量更高的短剧点播源，并判断能否看到红果站内视频。
> **方法论约定**：所有 URL、HTTP 状态、总数、播放地址均来自本次实际 `curl` 请求；无法验证的一律标注"未验证/不确定"，不把推测写成结论。

---

## 0. 结论先行（TL;DR）

1. **内容质量更高的可行方案已找到**：四个苹果CMS源的「AI漫剧」分类（约 1098 部）内容取向明显不同于 360zy 的无脑爽文流水线——有完整剧情简介、多季连载、题材覆盖仙侠/宫廷/科幻/公路，播放链路（m3u8 + AES-128 key + TS 分片）**全部实测可达**。这是本次最值得推荐的"比 360zy 好"的方案。
2. **但这些源多数已在线上配置里**：jszyapi（极速）、光速、豪华、金鹰均已在 757 源配置中，真正的新增价值在于**把这些源里的「AI漫剧」分类单独做成一个短剧源/频道**，而不是再加一条通用源。
3. **新发现但云端不可达**：量子资源、非凡资源、旺旺短剧（wwzy.tv）、香雅情短剧——接口/站点在本次云端网络下 502 或超时，**按既定"不因云端不可达删源"原则保留为候选，交本地实测**。
4. **红果站内视频**：基于现有证据与本次复核，**没有找到任何公开、免签名、可直接塞进 TVBox 的红果站内视频接口**。第三方"无水印解析/云搬"类站点均为付费工具站或需官方链接+签名，不能满足 maoTV 订阅模式。
5. **360zy 本身**：云端 `ac=list`/`ac=detail` 正常（2.8 万部），但其播放域名 `vod1.maowushi.com` 本次云端 18 秒超时（用户本地实测能用，故判定为云端网络问题，不断言死链）。内容确为流水线爽文（详见第 3 节对照）。

---

## 1. 验证环境与方法

- 网络出口：云端境外节点（与仓库历史经验一致，境内源部分不可达属正常）。
- 工具：`curl -s -L -m 20~30`，`?ac=list` 取分类/总数，`?ac=search&wd=短剧` 取搜索，`?ac=detail&ids=<id>` 取播放地址，对 m3u8/key/TS 分片用 `curl -r 0-256` 实测首段。
- 判定：`HTTP 200 + 合法 JSON + content-type 正确 + 分片可取` 才算验证通过；单纯 HTTP 200 不等于可用。
- 原始数据：`/tmp/shortdrama_probe/`（list_*.json / drama2/*.json / detail/*.json / play_*.txt / deep_*.bin）。

---

## 2. 候选源实测总表

| 候选 | URL | 来源 | list 实测 | 短剧/漫剧分类 | 搜索 wd=短剧 | 播放可达 | 内容质量判断 | 推荐等级 |
|---|---|---|---|---|---|---|---|---|
| **AI漫剧组**（极速/光速/豪华/金鹰） | `https://jszyapi.com/api.php/provide/vod/`、`https://api.guangsuapi.com/api.php/provide/vod/`、`https://hhzyapi.com/api.php/provide/vod/`、`https://jyzyapi.com/api.php/provide/vod/` | mac-cms.com 资源站列表 + 仓库已知源 | HTTP 200，11.8~12万部，class 44~48 条 | AI漫剧 id=54/52/53/48，均 **1098 部** | 豪华 200(55条)；极速/光速/金鹰被 Cloudflare 403（list/detail 正常） | ✅ m3u8 200 + key 200(16B) + TS 206 | **明显优于 360zy**：有完整简介、多季连载、题材多样 | ★★★ 验证通过推荐 |
| 无尽资源 | `https://api.wujinapi.me/api.php/provide/vod/`（配置域名）/ `https://api.wujinapi.com/...`（本次测试） | 仓库已有源 | HTTP 200，total=126387，class 63 条 | 漫剧 id=63（6261部）、短剧 id=41（1348部） | 200，total=651 | ✅ 子 m3u8 206（720x1278 竖屏） | 漫剧分类内容是**爽文风**（"八零猎户：离婚后娶了京城千金"等），与 360zy 同质 | ★★ 可用但质量一般 |
| 360zy（对照） | `https://www.360zy.com/api.php/provide/vod/` | 用户实测/仓库 | HTTP 200，total=76207 | 爽文短剧 id=46（28344部） | 200，total=36 | ❌ 云端播放域名超时（用户本地可用） | 流水线爽文：简介为空、标题"桂芬的榴莲园""虾塘枯井通古代…" | ★ 已知低质量（对照） |
| 量子资源 | `http://cj.lziapi.com/api.php/provide/vod/` | mac-cms.com（称"短剧栏目收录较多"） | ❌ 502（upstream timeout） | 未取到 | 未取到 | 未验证 | 未验证 | ⏳ 云端不可达，本地待验 |
| 非凡资源 | `http://cj.ffzyapi.com/api.php/provide/vod/` | mac-cms.com | ❌ 502 | 未取到 | 未取到 | 未验证 | 未验证 | ⏳ 云端不可达，本地待验 |
| 旺旺短剧 | `https://api.wwzy.tv/api.php/provide/vod/` | 65gw.com（专做短剧） | ❌ 000（超时） | 未取到 | 未取到 | 未验证 | 未验证 | ⏳ 云端不可达，本地待验 |
| 电影天堂资源 | `http://caiji.dyttzyapi.com/api.php/provide/vod/` | mac-cms.com | ❌ 502 | 未取到 | 未取到 | 未验证 | 未验证 | ⏳ 云端不可达，本地待验 |
| 百度资源 | `https://api.apibdzy.com/api.php/provide/vod/` | 仓库已有 + mac-cms.com | 200 但响应 25s 截断，total=49884 | 无短剧分类命中 | 未验证 | 未验证 | 未验证 | ★ 已在配置，非新增 |
| 香雅情短剧 | `http://74.120.175.78/JK/XYQTVBox/dj.json` | pejdw.com 配置列表 | ❌ 502 | — | — | — | — | ❌ 验证失败 |
| 短剧频道配置 | `http://box.ufuzi.com/tv/qq/短剧频道/api.json` | pejdw.com 配置列表 | 200（26.9KB JSON，32 条站点，含"✨红果短剧✨"） | 全为 `csp_XBPQ` 自定义 spider | — | — | 需 spider.jar，非标准 API | ❌ 不可移植 |
| hongguoguo.tv | `https://hongguoguo.tv/`（加浏览器 UA 后 200，167KB HTML）；`/api.php/provide/vod/?ac=list` 返回 `closed` | 仓库已改造源 | 无标准 API | HTML 站 | — | 历史报告称 CDN DNS 失效 | 红果类短剧（非字节官方） | ⚠️ 已有 drpy 脚本，本地待验 |
| 黄果AI（huangguoai.fit） | `https://huangguoai.fit/api/videos/category/ai-duanju` | skydeadpeng 项目提交线索 | ❌ 403 Cloudflare 挑战页 | 未取到 | 未取到 | 未验证 | 项目文档称"加密协议直连+封面解密"，无公开 API | ❌ 有风险不推荐 |

---

## 3. 重点分析与质量对照

### 3.1 AI漫剧组 —— 本次核心发现

**实测数据（逐项）**

- `jszyapi.com`：list HTTP 200 / total=118065 / class 48；AI漫剧 `t=54` → total=1098，取回 20 条；detail `ids=159338` → `play_from=jsyun$$$jsm3u8`，m3u8=`https://vv.jisuzyv.com/play/eERKE84a/index.m3u8`。
- `api.guangsuapi.com`：list 200 / total=119734 / class 44；AI漫剧 `t=52` → total=1098；detail `ids=225536` → m3u8=`https://v.gsuus.com/play/azpqDvOd/index.m3u8`。
- `hhzyapi.com`：list 200 / total=118824 / class 48；AI漫剧 `t=53` → total=1098；detail `ids=185448` → m3u8=`https://play.hhuus.com/play/erkgr2Wa/index.m3u8`。
- `jyzyapi.com`：list 200 / total=119717 / class 44；AI漫剧 `t=48` → total=1097；detail 本次超时（列表与分类已验证）。

**播放链路验证（全部实测）**

| 项目 | 极速 jszy | 光速 gsuu | 豪华 hhu |
|---|---|---|---|
| m3u8 | 200, 236KB, `application/vnd.apple.mpegurl` | 200, 224KB, 同类型 | 200, 277KB, 同类型 |
| 加密方式 | AES-128，`URI="enc.key"` | 同 | 同 |
| enc.key | 200, 16 字节 | 200, 16 字节 | 200, 16 字节 |
| 首个 TS 分片 | 206, `video/mp2t` | 206, `video/mp2t` | 206, `video/mp2t` |

> AES-128 HLS 是 TVBox/FongMi 播放器标准支持能力，`enc.key` 与主 m3u8 同目录、可直接取到，链路完整。

**内容质量证据（抽样标题与简介）**

标题：风起照雪录 / 满级剧透：我靠改剧本拿捏全皇宫第二季 / 全员恶仙：我有一座种仙观第12季 / 超凡公路：我有头驴叫赤兔！第六季 / 嫡女谋财，太子谋心 / 画引春归第一季 / 恰似少年游：沧音篇 / 穿成炮灰女友，男主求我别走。

简介抽样（原文，非空）：
- 《风起照雪录》："三年前，白衣剑圣萧寒舟身怀'洗砚录'，遭百家围剿……从青州到皇城，两人并肩杀穿一千二百里血路，终在金銮殿上为八千忠魂昭雪。"
- 《画引春归第一季》："古灵精怪的医女温续春因诡异古画，意外开启时空穿梭……宿命牢牢将二人死死缠在一起。"
- 《嫡女谋财，太子谋心》："抓周宴上，一心扑向金元宝的镇国公嫡女沈昭昭……爱情钱财两手抓。"

**判断**：这些是**有剧本、有世界观、有连载规划**的 AI 漫剧，题材覆盖武侠/宫廷穿越/科幻/公路求生，与"无脑爽文流水线"取向明显不同。但必须诚实说明：**这是基于标题与文字简介的判断，本次云端环境无 ffmpeg，未实际抓帧看画面**，不能断言其画面制作水准高于 360zy；只能说内容策划质量明显更高。

### 3.2 与 360zy 的直接对照

| 维度 | 360zy 爽文短剧（id=46） | AI漫剧（id=54/52/53/48） |
|---|---|---|
| 数量 | 28344 部 | 1098 部 |
| 视频简介 | **空**（`vod_content=""`） | 完整剧情简介（100~200 字） |
| 标题特征 | "桂芬的榴莲园 AI""虾塘枯井通古代，我靠小龙虾救活一座边城""那夜全村无光，我看清了人心" | "风起照雪录""恰似少年游：沧音篇""满级剧透…第二季" |
| 连载结构 | 全 N 集（合全集），无季 | 多季（第二季/第六季/第12季） |
| 播放可达（云端） | ❌ `vod1.maowushi.com` 18s 超时（用户本地可用） | ✅ m3u8 + key + TS 全通 |
| 内容取向 | 农村逆袭/重生/暴富爽文流水线 | 仙侠/宫廷/科幻/言情，剧情向 |

**为什么"更好"**：数量少一个数量级，但每部有简介、有连载、题材多样，明显不是套模板批量生成。对用户"质量低、没价值"的痛点，这是最直接的改善方向。

### 3.3 已在线上、无需新增的判断

核对 `output/vod_fongmi_v12.json`（757 源）：
- 已存在：`jszyapi.com`、`api.guangsuapi.com`、`hhzyapi.com`、`jyzyapi.com`（金鹰）、`api.wujinapi.me`。
- **不存在**：`360zy.com`、`lziapi.com`（量子）、`ffzyapi.com`（非凡）、`wwzy.tv`（旺旺）、`hongguoguo.tv`。
- 结论：**AI漫剧方案不需要"加新源"，而是把已有源里的 AI漫剧分类单独拎出来做频道/独立源**；如果要加真正的新源，只有 360zy（已单独测试订阅）和几个云端不可达候选。

---

## 4. 红果站内视频：能否看到？（基于证据的判断）

### 4.1 已确认的事实

1. 字节官方红果接口（fqnovel）需要设备注册 + spade/argus 签名 + `registerkey` 解密；仓库已有报告（`drpy/HONGGUO_README.md`）与本次复核（`zfdang/hongguo-open-player` README）均确认：官方链路是 CENC-MP4 加密 + 匿名设备协议，**没有公开 m3u8/JSON 播放接口**。
2. 原海阔规则作者在真机上都"因版权/区域权限无法播放"——即便复刻签名也拿不到直链。
3. 本次实测：`huangguoai.fit`（黄果AI，字节系漫剧）所有路径返回 403 Cloudflare 挑战页；`huangguo.video` 超时。提交线索里的 `/api/videos/category/ai-duanju` 无法通过公开请求验证。
4. 第三方"红果云搬/无水印解析"（xinquji.com、parallelpan/hongguo-downloader、Apify actor、d.513344.xyz）均为**需红果分享链接/剧集 ID 的付费解析工具或付费 API**，输出加密 MP4 + 需密钥解密；不是公开片库，也不提供苹果CMS接口。
5. 找到的"✨红果短剧✨"TVBox 条目（`box.ufuzi.com/tv/qq/短剧频道/api.json`）用的是 `csp_XBPQ` 自定义 spider.jar，非标准 API，无法直接用于 maoTV。

### 4.2 判断

- **结论（基于证据）**：目前**没有**可验证的公开途径能让 maoTV 直接播放红果站内（字节官方）视频。
- **不确定/未验证**：云端网络下 Cloudflare 403 是否在国内网络可绕过——未验证；第三方工具站是否有隐藏的公开接口——未验证，且即使有也属高风险。
- **版权与可达性风险**：第三方"无水印解析/云搬"类服务明确依赖用户提供红果链接并付费按集取件，内容版权归平台所有；将其作为 maoTV 公开订阅源存在版权与合规风险，**不推荐**。

---

## 5. Top3 推荐（为什么比 360zy 好）

| 排名 | 推荐 | 实测核心数据 | 推荐理由 |
|---|---|---|---|
| **1** | **极速资源 AI漫剧（jszyapi id=54）** | list 200/118065部；漫剧 1098 部；m3u8 200 + key 200 + TS 206；详情有完整简介 | 已在配置中，零新增成本；播放链路全通；内容有剧情/多季，非爽文流水线。云端搜索被 Cloudflare 403，需本地确认搜索。 |
| **2** | **光速资源 AI漫剧（api.guangsuapi.com id=52）** | list 200/119734部；漫剧 1098 部；播放链路全通（gsuus） | 与极速同源但**独立播放域名/线路**，可作为极速 CDN 故障时的备份；同样有完整剧情简介。 |
| **3** | **豪华资源 AI漫剧（hhzyapi.com id=53）** | list 200/118824部；漫剧 1098 部；播放链路全通（hhuus）；搜索 wd=短剧 200(55条) | 三条中唯一搜索接口云端可用的；`hhmage.com` 图床属小众自建，首屏速度需本地实测。 |

> **共同说明**：这三条的 AI漫剧片库是同一份（标题/简介/数量完全一致），差别只在播放域名和图床。因此它们本质是"一个片库 + 三条线路"，不是三个独立内容源。作为 Top3 是因为它们互为线路备份、且均已验证可播。
>
> **若必须"新增一条独立源"**：360zy 是唯一 list/search/detail 云端全通且不在现有配置中的候选，但其内容质量正是用户不满意的对象，故**不作为质量推荐**，仅在用户想要更大片库时作为兜底。

---

## 6. 风险与限制（如实声明）

1. **云端 ≠ 本地**：本次在境外云端实测；境内源"云端不可达"不等于"本地不可达"（量子/非凡/旺旺/电影天堂待本地复测）。
2. **播放体验未实测**：云端无 ffmpeg，未能抓帧看画面、未测首屏秒显与广告；"质量更高"仅基于标题与简介的文本判断。
3. **AES-128 加密**：AI漫剧线路为加密 HLS，TVBox/FongMi 标准支持，但未在真机验证；需本地确认解码正常。
4. **Cloudflare 403**：极速/光速/金鹰的 `ac=search` 在云端被挑战页拦截，App 端（不同 UA/网络）可能正常，需本地验证。
5. **符合既定规范**：本次只做调研，未改动仓库任何配置；新增源仍需用户本地实测画质/内容后拍板。

---

## 7. 附：可复现命令摘录

```bash
# list
curl -s -L -m 25 "https://jszyapi.com/api.php/provide/vod/?ac=list"
# 分类
curl -s -L -m 30 "https://jszyapi.com/api.php/provide/vod/?ac=list&t=54"
# 详情取播放地址
curl -s -L -m 30 "https://jszyapi.com/api.php/provide/vod/?ac=detail&ids=159338"
# 播放链路
curl -s -m 20 -r 0-128 "https://vv.jisuzyv.com/play/eERKE84a/index.m3u8"
curl -s -m 15 -r 0-256 "https://vv.jisuzyv.com/play/eERKE84a/enc.key"
curl -s -m 15 -r 0-256 "https://p.jisuts.com:999/hls/1007/20261130/4652418/plist0.ts"
```

---

## 补充核查（2026-12-01 下午）：第三方点播站是否收录"红果 AI 短视频"

用户追问：有没有点播网站内抓取了红果 AI 短视频，如有就加入。本次补充核查的可验证事实如下。

### 已核查的渠道与结果

| 渠道 | 实测结果 | 判断 |
|---|---|---|
| `hongguo-drama` 桌面项目（GitHub jayeeliu/jackotom） | README 明确写"红果、西饭、河马"三来源，红果分类含真人剧/漫剧/AI 剧；但取流靠官网接口 + 设备标识 + CENC 解密，**未提供可填入 TVBox 的公开苹果CMS API 地址**；其"自定义播放源"功能只是让用户自己填苹果CMS接口 | ❌ 不能直接加入订阅 |
| 种子短剧 `zzdj.cc`（SteveWatch 配置列出，type=1 苹果CMS） | 本机 `?ac=list` 返回非 JSON（JSONDecodeError）；gh-proxy 代理该带参 URL 返回 HTTP 错误 | ❌ 本机无法验证，按项目规范不删源、也不加入 |
| 旺旺 `api.wwzy.tv`、量子 `cj.lziapi.com`、暴风 `bfzyapi.com`、樱花 `m3u8.apiyhzy.com` | 本机网络均 URLError | ❌ 本机无法验证 |
| `hongguoguo.tv/api.php/provide/vod/` | 返回非 JSON；该站首页是 HTML、无标准采集接口 | ❌ 只能走已改造的 drpy HTML 脚本 |
| Apify `socialdatax-hongguo-data-api` | 页面明确是付费 API，输出需解密的视频地址，非公开片库 | ❌ 有版权与付费风险，不推荐 |
| 仓库现有 757 源里名称含"红果"的 | 只有 `csp_ManJuAiHongGuoGuard`（漫短小红）、`csp_BookHongGuoGuard`（小红听书）两条内置源 | ⚠️ 名称带"红果"但为内置 spider，本机无法独立验证内容 |

### 结论（基于证据）

1. 没有发现任何**公开、可验证、带标准苹果CMS接口**且明确收录字节红果站内 AI 短视频的点播站。
2. 唯一与"红果 AI 短视频"直接相关的是 `hongguo-drama` 桌面应用，但它走官方接口 + 设备签名 + CENC 解密，不产出可填入 TVBox 的公开片库接口。
3. 名称含"红果"的第三方站（`hongguoguo.tv`）是蹭名的短剧 HTML 站，内容不等同字节红果官方视频；已改写为 drpy 脚本，走修复后的测试订阅验证。
4. 之前推荐的 AI 漫剧源（jszyapi 等）是**另一类内容**（有完整简介的漫剧），不是红果站内视频的镜像，不应混淆。

### 未验证与风险说明

本机网络对上述多数站点不可达，无法断言它们在用户电视网络下是否有效；按项目规范，未验证源不加入正式配置、也不删除已存在的源。任何声称"无水印搬运红果"的第三方服务都依赖用户提供的红果链接且按集付费，输出加密 MP4，作为公开订阅源存在版权合规风险，本报告不推荐。
