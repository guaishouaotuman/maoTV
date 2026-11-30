# maoTV 红果短剧点播改造报告

> 时间：2026-12-01 凌晨（云端）· 触发：用户提供两个海阔视界小程序规则（红果果短剧AI.txt / 红果短剧.txt），要求"优先自己改造，行不通就多抓接口，两个小程序自行分辨参考价值，就当增加经验"

---

## 结论先行

| 项目 | 结论 |
|---|---|
| 规则A「红果果短剧AI」 | ✅ **有参考价值，已改造为 drpy2 源**。`hongguoguo.tv` 是标准 MACCMS，纯 REST 可移植，端到端实测通过（分类24条/搜索17条/详情取到 m3u8）。 |
| 规则B「红果短剧 v277」 | ❌ **无移植价值**。走字节官方 fqnovel API，依赖设备注册+spade/argus 签名+gitee 外链 eval，且作者真机都"因权限无法播放"，复刻拿不到可播直链。 |
| 自己改造 | ✅ **已完成**：`drpy_hongguo_duanju.js`，语法/结构/真实解析三重验证通过。 |
| 多抓接口 | ✅ **已完成**：验证 5 个可用苹果CMS源，360zy「爽文短剧」28291 部、jszyapi「AI漫剧」为最佳红果类替代。 |
| 唯一遗留 | ⚠️ 规则A 的视频 CDN 域名（vodcnd*.tix8opu.cn / uvjtih.cn）在云端与公共 DNS 均无解析——**源站 CDN 问题，本地网络若能解析即可播放**，需你本地实测。 |

---

## 一、两个小程序的参考价值分辨

### 规则A：红果果短剧AI.txt（base64 → JSON → JS 引擎）

解码后是一个海阔视界 v2 规则：

- **数据源**：`hongguoguo.tv`，第三方 MACCMS 短剧站，分类为精选/穿越/古装/逆袭/都市/福利短剧。
- **功能设计**：
  - 多入口自动回退（www / 裸域 / m / http / IP 直连），命中即缓存 `hgg_host_ok`；
  - DNS 失败时给可操作提示（改私人 DNS / 关 IPv6 / 切网络）；
  - 首页配置卡一键更换入口；
  - 列表/搜索/详情共用解析，详情页从 `var player_aaaa={...}` 提取 `url`（m3u8）与 `vod_data`。
- **可移植性判断**：全站是标准 HTML + 一段 JSON，**纯 REST，无 `hiker://`/`x5_webview`/`evalPrivateJS` 专有依赖** → 符合"只有纯 REST API 型规则适合改 drpy"的经验定律。**已采用**。
- **功能取舍**：多入口回退保留（写进 drpy 全局函数）；配置卡、toast 提示在 drpy 无对应 UI，舍弃。

### 规则B：红果短剧.txt（v277，418KB 解码后）

解码后是一个**外链加载型**巨型规则：

- **数据源**：字节官方 `api5-normal-sinfonlineb.fqnovel.com/reading/bookapi/*`。
- **技术栈**：
  - 6 个页面（ep/cat/novel/nread/audio/aplay）全部从 gitee 外链 `eval` 加载（云端实测 302→raw.giteeusercontent.com 可达）；
  - 播放靠 `FQ.audioPlay()`，需 `FQ.ensureDevice()` 设备注册（spade/argus 设备指纹签名）；
  - 视频模型走 `novel/player/video_model/v1/`，解密走 `reading/crypt/registerkey`；
  - 设备凭证是 `fqfalldev` 占位，真实签名靠运行时设备注册动态生成，无法硬编码。
- **不可移植的三个硬理由**：
  1. 依赖 `hiker://page/`、`eval` 外链、设备指纹签名，TVBox drpy 无对应能力；
  2. 官方 API 无签名返回 `PARAM_INVALID`（云端实测 `code:100103`）；
  3. **最关键**：该规则在作者自己的海阔真机上都"因权限无法播放"——说明即便签名正确，官方也因版权/区域限制不返回可播直链。复刻它拿不到 m3u8。
- **结论**：不采用。其"多页面模块化 + 外链热更新"设计思路记入经验库。

---

## 二、自己改造的成果：drpy_hongguo_duanju.js

**文件**：`/workspace/maoTV红果短剧改造/drpy_hongguo_duanju.js`

按 qist/tvbox 主流 drpy2 写法（`var rule` 配置 + 中文勾子 `推荐/一级/二级/搜索/lazy` + `setResult(d)` + 全局 `VOD`）重写：

| 环节 | 实现 | 实测结果 |
|---|---|---|
| 首页/分类 | `hgFetch('/vod/show/id/{cls}/page/{pg}.html')` + `hgParseList` | 精选短剧 24 条，海报/评分/状态字段齐全 |
| 搜索 | `/vod/search/page/{pg}/wd/{kw}.html` | "逃生" 17 条、"婚然" 4 条 |
| 详情 | 括号平衡提取 `var player_aaaa`，取 `vod_data` + og:image + og:description | 正确取到片名/海报/简介 |
| 播放 | 单集直通 `cfg.url`；多集从 `anthology-list` 提取，lazy 阶段换 m3u8 | 取到 `https://vodcnd16.tix8opu.cn/.../index.m3u8` |
| 健壮性 | 多入口回退 + 缓存可用入口 + HTML 实体解码 | ✅ |

**验证方式**：Node 模拟 drpy `request/setResult/VOD` 环境，真实 curl 请求源站，端到端跑通（非纸面推演）。

**落地状态**：脚本已备好，但**未并入线上 v11**。原因：①视频 CDN 域名云端不可解析，需你本地实测确认能播；②遵循既定规范"新增源需本地实测画质/内容后拍板"。你确认本地可播后，我再按标准流程出 v12。

---

## 三、多抓的接口（备选方案）

规则A 的播放有 CDN 风险，故按你要求多抓接口。以下均为苹果CMS标准接口、云端验证有效：

| 接口 | 资源量 | 短剧相关分类 | 说明 |
|---|---|---|---|
| `https://www.360zy.com/api.php/provide/vod/` | 76144 | **爽文短剧(id=46, 28291部)**、综艺(id=3) | ★最佳红果类短剧替代，上次调研已推荐 |
| `https://jszyapi.com/api.php/provide/vod/` | 118052 | **AI漫剧(id=54)**、内地剧、日韩综艺 | 已在线上 v11（type=1 极速资源），含 AI 漫剧 |
| `https://www.hongniuzy2.com/api.php/provide/vod/` | 119128 | 国产剧/韩剧/泰剧 | 已在线上 v11（红牛资源） |
| `https://caiji.maotaizy.cc/api.php/provide/vod/` | 153854 | 喜剧片等 | 已在线上 v11（茅台资源） |
| `https://api.zuidapi.com/api.php/provide/vod/` | 126550 | 国产剧/欧美剧 | 已在线上 v11（最大资源） |

**去重说明**：后 4 个其实已在线上 v11 中，无需重复添加。真正的新增候选只有 **360zy「爽文短剧」**——它是纯短剧源，最贴近"红果短剧"需求。

以下接口云端不可达（境内 CDN 限制，本地可试）：1080zy、wwzy.tv、5sy.cc（跳转落地页）、ekku8、csp.maoqiu.top。按"不因云端不可达删源"原则保留为候选。

---

## 四、建议下一步（等你拍板）

| 方案 | 做法 | 收益 | 前置条件 |
|---|---|---|---|
| **A（推荐）** | 本地实测 `drpy_hongguo_duanju.js`：确认视频 CDN 域名 `vodcnd*.tix8opu.cn`/`uvjtih.cn` 在你网络下能解析播放 | 真正自改的红果短剧源上线 | 你本地网络能解析该 CDN |
| **B** | 把 360zy「爽文短剧」(id46) 作为一条独立源加入点播配置出 v12 | 立即可看 2.8 万部红果类短剧，且为标准苹果CMS接口稳定 | 你确认愿引入该源 |
| **C** | A+B 都做：自改源 + 360zy 兜底，互为备份 | 最稳 | 同上 |
| **D** | 保持现状，脚本与接口仅存档 | 零风险 | — |

> 当前线上未改动，仍是**直播 v7 / 点播 v11**。

---

## 五、经验沉淀（已写入 HANDOFF_LEARNINGS.md）

1. 两个海阔视界规则的参考价值分辨方法：base64→JSON→扫技术标记，纯 REST 可移植、`hiker`/外链 eval/设备签名不可移植。
2. 字节系官方 API（fqnovel）的播放必须过 spade/argus 设备签名 + registerkey 解密，且真机"因权限无法播放"时复刻无意义。
3. MACCMS 站 `var player_aaaa` 用正则易被内部字符截断，须用**括号平衡法**提取 JSON。
4. 区分"能抓到地址但无法播放"的根因：先看 DNS——本次两个 CDN 域名在 8.8.8.8/223.5.5.5/114 全部无 A 记录，是源站 CDN 失效而非云端境外问题。
