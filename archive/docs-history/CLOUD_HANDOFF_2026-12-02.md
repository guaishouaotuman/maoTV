# 云端 → 本地端 工作交接（2026-12-02 早）

> **用途**：云端把今天（12-02）的全部调整交接给本地端，本地端接手后照此继续。
> **本地端接手第一件事**：完整读 `PROJECT_HANDOFF.md`（唯一事实源）+ 本文件 + `TASK_BOARD.md`。
> **一句话现状**：线上正式配置为**直播 v11 / 点播 v19**（今日已核对并纠正文档快照，均完好未被动）；今天做的是**平台点播/直播源真机修复 + KPL 赛事源 + 6 站合并测试订阅**，全部是**独立测试订阅**，未并入正式配置，等你真机实测后决定。

---

## 1. 当前线上真实状态（已核对，本地端可直接信）

| 项目 | 版本 | 内容 | 配置 commit |
|---|---|---|---|
| 点播 | **v19** | 744 点播源 / 72 解析；豆瓣 jar `sites[0]` 永久第一；金牌 drpy 后移属实测重排（用户 12-02 确认不回退、金牌不再固定第二） | `610dd4be`（12-01 20:46 北京） |
| 直播 | **v11** | 335 频道 / 1682 线路，9 组；v7影视综艺重构→v8补传统文化轮播→v9清失效线路→v10清67死频道→v11清假流+补12验证源 | `2f883c62`（12-01 11:46 北京） |
| 仓库 HEAD | `158e2adf1819` | 版本对齐文档（今日最后提交） | — |

**当前唯一有效地址（4 个，未变）**：
```
FongMi 直播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/fongmi_live_v11.json
FongMi 点播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_fongmi_v19.json
TVBox  直播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/tvbox_live_v11.json
TVBox  点播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_tvbox_v19.json
```
直播直连 m3u（备用）：`https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/iptv2_v11.m3u`

> ⚠️ 今晨你反映"版本被覆盖"。经 API 逐文件核对：**正式配置根本没被动**——今天所有推送只碰 drpy 脚本、测试订阅、文档，没碰 `vod_fongmi_v19.json`/`fongmi_live_v11.json`/`iptv2_v11.m3u`。真正根因是昨晚本地端迭代到 v19/v11 后**没回写进度文档**，云端今晨读到旧快照 v11/v7，看起来像被覆盖。已把 7 份文档全部对齐为 v19/v11 并推送（commit `158e2adf1819`）。

---

## 2. 今天做的三件事（按时间）

### 2.1 平台直播源 v5 优化（commit `8967afe6`）
- `drpy/bilibili_live_v5.js`：改用 `getRoomPlayInfo` 接口，优先原画 qn=10000 + 多 CDN 回退；标题标注在线人数/码率。
- `drpy/huya_live_v5.js`：`http→https`（解决 TVBox 混合内容"只播4秒"）+ 同房间所有 flv 线路 https 全量输出做 failover（解决"进画面无法播放"）。
- 测试订阅 `output/vod_platform_live_test_v5.json`（2 源）。

### 2.2 平台站内视频点播源 v1→v2→v3（commit `924fa342`→`ddcf233c`→`f437b817`）
新建 B站/虎牙**站内视频点播**源（不是直播），可搜索站内视频并高清播放：
- `drpy/bilibili_vod.js`：B站点播，免登录 720P，登录态可解锁更高；搜索带 buvid3 绕风控。
- `drpy/huya_vod.js`：虎牙点播，识别 `definition=yuanhua` 原画 1080×1920。
- `drpy/kpl_vod.js`：**王者荣耀 KPL 赛事**点播源，虎牙（真原画 1080×1920）+ B站（2026 总决赛/2016 冠军杯最全）双平台聚合，6 分组。腾讯视频 ckey 签名、王者营地 SPA 签名无免签接口，未硬啃。
- `drpy/cookie_config.js`：登录说明页（见 2.3）。

### 2.3 登录改造 + 6 站合并测试订阅（commit `ddcf233c`→`f437b817`）
- **登录方式按你的意见改**：放弃"电视搜索栏粘 Cookie"（电视端极不便），改参考热门 TVBox 源标准做法——在 **App 变量配置**里加 `bili_cookie = 完整Cookie`，`blCookie()` 用 `getItem('bili_cookie')` 读取，电视端零操作。`cookie_config.js` 变纯说明页。**不配置也能用**：免登录可搜索+720P，Cookie 只解锁 1080P+/收藏。
- 测试订阅 `output/vod_platform_all_test.json`（**6 站**）：🔐B站登录说明 + B站点播 + 虎牙点播 + KPL赛事 + B站直播v5 + 虎牙直播v5。

---

## 3. 关键技术教训（务必记住，写在经验库 LRN-20251202-003）

> **drpy 源必须用仓库真实 `drpy2.min.js` 引擎测，不能用自写假 harness。**

上一轮我用 Node 直接执行脚本的假 harness 验证"全通过"，但它绕过了真实引擎加载逻辑，掩盖了 3 个致命 bug，导致真机"无分组/搜不到/直播分组也没了"：

| bug | 后果 | 修复 |
|---|---|---|
| 文件头注释里写了「var rule」，出现在真规则前，引擎 `replace("var rule","rule")` 只替换第一处 → 命中注释 → 真规则成局部变量 → 引擎全局 rule 全空 | **所有源完全加载失败**（分组全没） | 注释改「规则对象」 |
| 勾子 `var d` 与引擎函数体内 `let d` 冲突 → SyntaxError | **搜不到内容** | 勾子局部变量统一加 `v_` 前缀 |
| 缺 `detailUrl` → 点详情 `undefined.replaceAll` | **无法进详情/播放** | 补齐 `detailUrl` |
| 二级 input 是拼接 detailURL 非纯 bvid；顶层 `var` 常量在 eval 作用域不可见 | 二级取不到播放地址 | URL 提取 bvid；常量挂 `globalThis` |

真实引擎测试环境已建好：`/root/.codebuddy/artifact/2f8a7d30-9c21-4f0b-1d83-26f581774000/engine_harness.js`（本地端可按需重建）。修复后 6 站真机引擎实测全通过（分组/推荐/一级/搜索/播放）。

---

## 4. 测试地址（本地端真机实测用，非正式）

**推荐 commit 锁定地址（无 CDN 缓存延迟，立即生效）**：
```
https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@f437b8170794/output/vod_platform_all_test.json
```
**raw 源站（永远指向最新）**：
```
https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/output/vod_platform_all_test.json
```
**@main（jsdelivr 缓存可能延迟几分钟）**：
```
https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/vod_platform_all_test.json
```
历史测试订阅（直播流 v4 / 红果 v2）：`vod_platform_live_test_v5.json`、`vod_test_hongguo_v2.json`。

---

## 5. 待本地端处理（按优先级）

| # | 事项 | 说明 |
|---|---|---|
| **P0** | **真机实测 6 站测试订阅** | 重点验：①点播源分组是否出现、②能否搜到内容、③能否进详情播放、④直播分组是否恢复、⑤虎牙原画/B站清晰度实际观感 |
| **P0** | **验证登录方式** | 在 App 变量配置 `bili_cookie` 后，B站点播能否解锁 1080P+；不配置时免登录 720P 是否正常 |
| **P1** | **决定是否并入正式配置** | 全部正常 → 考虑出点播 v20 / 直播 v12（新增平台源）。**新增源需本地实测画质/广告/稳定性**；遵守豆瓣永久第一、金牌不固定第二 |
| **P1** | **红果短剧决策**（遗留） | `vod_test_hongguo_v2.json` 待真机判读，决定是否出 v12（360zy 兜底/并入/暂缓） |
| **P2** | 网飞猫二次改造 `T-20251130-06` | 仍标"进行中"，`drpy/test_wfm2.json` 待真机验证 |

---

## 6. 今日 commit 清单（仓库 `guaishouaotuman/maoTV`）

| commit | 内容 |
|---|---|
| `8967afe6d816` | 平台直播源 v5 优化（B站原画优先多CDN + 虎牙 http→https 多线 failover）+ 昨晚总结 |
| `924fa342fe7d` | B站/虎牙站内视频点播源 v1 + 测试订阅 |
| `ddcf233c4842` | 点播源 v2 修复（Cookie风控/分组模板）+ KPL赛事源 + Cookie配置中心 + 6站合并测试订阅 + 文档 |
| `cda5082cc2cb` | 文档补测试订阅 CDN/raw 地址 |
| `f437b8170794` | 真机引擎修复版（注释var rule+变量冲突+detailUrl+常量全局）—— 6 源全覆盖 |
| `6f7bdc0b8acf` | v3 真机修复报告 |
| `158e2adf1819` | 版本快照对齐线上真实状态（点播v19/直播v11）+ 本交接文档 |

> PAT 由用户提供，全程仅经环境变量/curl 使用，未写入任何文件/提交。

---

## 7. 本地端接手确认清单

- [ ] 已读 `PROJECT_HANDOFF.md` 全文 + 本文件 + `TASK_BOARD.md`
- [ ] 已确认线上配置是**直播 v11 / 点播 v19**，今日未被改动
- [ ] 已拿到 6 站测试订阅地址并导入真机
- [ ] 已按 P0 逐项实测（分组/搜索/详情播放/直播分组/清晰度/登录）
- [ ] 已按实测结果决定是否出正式新版（点播 v20 / 直播 v12）
- [ ] 决策后按守则第 2 条回写全套文档 + 推送 + 主动给用户输出新地址
