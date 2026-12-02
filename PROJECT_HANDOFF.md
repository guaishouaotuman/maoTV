# maoTV 项目交接 · 综合报告与优化指导（2026-12-02 收口版）

> **云端 WorkBuddy 接手请以本文为唯一入口。** 历史细节全部在 `archive/docs-history/` 与 `reports/`，正文不再重复。
> 本报告合并了三方工作：**本地端**（上午，平台源修复与巡检）、**家庭端**（晚间，小区宽带实测与 v21/v13 发布）、**云端**（清晨，点播源修复与 v19）。
> 当前正式版本：**点播 v21 / 直播 v13**。仓库 HEAD 以 GitHub 为准，发布主体 `4348581c`，钉版 `733e95ca`。

---

## 0. 快速上下文（TL;DR · 2026-12-02 21:50 收口，后续接手先读这段）

- **任务目标**：维护电视盒子订阅源仓库 `guaishouaotuman/maoTV`；云端/本地/家庭三端按用户对话指令接力，动手前读本文 + `TASK_BOARD.md`，完成后回写推仓库。
- **当前正式**：点播 v21（751 站 / searchable 133）· 直播 v13（精选 77 线路 + 后备 335 频道）。**v19/v20/v11/v12 已作废**，仅作回滚锚点。
- **地址铁律**：点播 `vod_fongmi_vN.json`/`vod_tvbox_vN.json` **不带 @main** 只递增 N；直播 `fongmi_live_vN.json` 用 @main；新文件名=新路径绕缓存；发布后 purge。
- **排序铁律**：豆瓣 `sites[0]`；7 个平台源置顶（360/CNFLIX 用户点名加权）；其余按三轮实测综合分。
- **今日完成**：六站平台源从零可用、744 站巡检、搜索瘦身 362→133、360/CNFLIX 加权排序、直播精选源+EPG、三轮宽带实测、v21/v13 发布、壁纸库、归档、三方综合报告（本文）。
- **待办 P0**：csp 缺类隔离（324 个）、type3 三层烟测、合规 blocklist、平台源真机矩阵验收。
- **待办 P1**：测活参数化 probe.json、发布兜底 latest.json、点播定时巡检、status.json。
- **待办 P2**：EPG 主备、图床配置化、CMS drpy 化、搜索聚合、引擎台入库、CCTV-5 组播调研、版本快照回滚。
- **技术红线**：HTTP 200 ≠ 可播；drpy 钩子四禁 + 模板正则双反斜杠；列表字段 url/title/img/desc；高并发测活会假死（≤8 并发）；归档区不作正式地址；PAT 不入库。

---

## 1. 当前正式版本与订阅地址

| 端 | 版本 | 正式地址 |
|---|---|---|
| FongMi 点播 | v21（751 站 / searchable 133） | `https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_fongmi_v21.json` |
| FongMi 直播 | v13 | `https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/fongmi_live_v13.json` |
| TVBox 点播 | v21 | `https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_tvbox_v21.json` |
| TVBox 直播 | v13 | `https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/tvbox_live_v13.json` |

- 点播地址**不带 `@main`**，只递增文件名末尾版本号（新文件名=新路径，绕开 jsDelivr 旧缓存）；直播用 `@main`。
- 回滚锚点保留在 `output/`：`vod_*_v20.json`、`fongmi_live_v12.json`、`tvbox_live_v12.json`、`iptv2_v11.m3u`。**v19/v20/v11/v12 地址全部作废，禁止再发布。**
- 订阅地址报告按「版本号+时间戳」命名：`maoTV订阅地址_V21_12022048.md/.html`；"最新版"命名已废弃。

## 2. 项目构成速览

| 内容 | 说明 |
|---|---|
| 点播 v21 | 751 站：豆瓣搜索源固定 `sites[0]`；7 个平台自建源置顶；其余按三轮实测综合分排序；csp 缺类沉底（未隔离） |
| 平台自建源（drpy，ext 钉版） | 🌀360资源(筛选)、🌀CNFLIX(全集+三线兜底)、🌀B站点播、🌀虎牙点播、🌀快车资源、🌀KPL、🌀B站直播 |
| 直播 v13 | 5 层订阅：实测精选(钉版 `live/iptv_cctv_ws_v13.m3u`，77 线路) → 原精选(回滚) → jsDelivr → Fastly → Raw；后备 m3u 335 频道/1682 线路 |
| 壁纸库 | `wallpapers/` 9 张 1080p，默认 `05-dark-sea.jpg` |
| 工具 | `tools/home_test.py`(家庭一键实测)、`tools/check_live.py`(直播巡检)、`tools/check_hooks.js`(drpy 钩子编译门禁)、`tools/home_vod_fulltest.py` 等 |

## 3. 今日完成工作（三方合并时间线）

| 时段 | 端 | 内容 |
|---|---|---|
| 清晨 | 云端 | 六源平台订阅发布；v19 真机修复（红果/黑莓等） |
| 上午 | 本地端 | 六站"全空"根因定位（jsDelivr @main 缓存旧文件）；真引擎测试台建立；B站/虎牙/KPL/CNFLIX/360/快车 平台源从零到可用；扫描 744 站 + 搜索瘦身 362→130；发现 97 个外链规则搜索钩子必炸、300+ csp 指向 jar 中不存在的类；360 筛选（年份/更新时间）；多线路兜底；直播 v12 精选源 + EPG；排序规则与假搜索剔除 |
| 晚间 | 家庭端 | 小区宽带三轮实测（判据：3 中 2 败才沉底）；**点播 v21 / 直播 v13 发布**；名称/图标统一清理（642 条）；壁纸库；旧产物归档 `archive/`；订阅报告改版本号+时间戳命名 |

实测基线（小区宽带，3 轮中位）：直播精选 75/77；EPG 波动大仅判可达；CMS 真搜索 14；CMS 可达 30/39；外链 ext 可达 269/350。

## 4. 必须遵守的铁律（违反即返工）

1. **豆瓣永远 `sites[0]`**；7 个平台源保持 `sites[1..7]` 相对顺序；360/CNFLIX 用户点名加权。
2. **点播地址不带 `@main`**，只递增末尾版本号；直播用 `@main`；`tpl_*`/平台 ext 钉版不得改回 `@main`。
3. **HTTP 200 ≠ 可播**；type3（drpy）源的搜索与播放必须真机验证，HTTP 层结果一律标注"仅可达"。
4. **drpy 钩子四禁**（历史 4 个致命 bug）：注释里出现 `var rule`；钩子内 `var d` 与引擎 `let d` 撞名；缺 `detailUrl`；常量未挂 `globalThis`。**模板字符串里正则必须双写反斜杠**（`\/` 会被转义成 `/` 导致钩子静默失效）。推 drpy 前必须过 `tools/check_hooks.js`（已接入推送门禁）。
5. **升版流程**：改动先出测试订阅/候选 → 实测确认 → 才发布 v(N+1) 两端文件 → 全套文档回写 → 主动输出新地址 → 旧地址作废。
6. **归档区文件不得作为正式地址发布**；`archive/` 只进不出（回滚锚点除外）。
7. **PAT/凭证不入库**。
8. 列表项字段必须是 `url/title/img/desc`（`setResult` 只认这几个）；`vod_*` 只用于二级 `VOD={...}`。

## 5. 已知问题（合并清单，按危害排序）

| # | 问题 | 现状 |
|---|---|---|
| 1 | **324/362 个 csp 源指向 jar 中不存在的类**（jar 仅 54 个 Java spider，无 JS），当前配置下无法工作 | 已沉底保留，未隔离 |
| 2 | **type3 平台源搜索与播放未真机验证**（HTTP 层只能证明"可达"） | 待真机矩阵验收 |
| 3 | 4 个假搜索稳定存在：`最大资源`、`茅台资源`、`AI漫剧[豪华·1098部]`、`建安`（wd 被忽略，返回全站列表） | v21 白名单复验仍出现，需确认剔除 |
| 4 | 稳定失败直播线路：`CCTV5+`、`CCTV-3 (720p)`、`天津卫视`；`CCTV-5` 为运营商组播，公网拿不到 | 精选源已沉底 |
| 5 | EPG 体积 128KB/0/9.7MB 剧烈波动（限速/超时），单点无备源 | 仅判可达 |
| 6 | `TASK_BOARD.md` 等文档版本快照停留在 v19/v11 | 本次报告已统一收口，后续以本文为准 |
| 7 | 9 个卫视 + 江苏等缺口频道 HTTP 直链全死 | 需组播/UDPROXY 方向 |

## 6. 综合优化路线图（三方建议合并去重，按优先级）

### P0 · 立即做

1. **csp 类名门禁 + 隔离**（新增 `tools/check_csp_classes.py`）：从实际 jar 提取类名核对每个 `csp_*`；缺失类写入 `output/csp_quarantine.json`，主配置只保留类存在者（751 → ~430 站）；CI 严格模式发现新增坏类即失败。**先隔离不硬删**。
2. **type3 三层烟测**（新增 `tools/smoke_drpy.*`）：9 方法契约 → 真引擎加载 → 依赖探活；把铁律第 4 条的 4 个 bug 做成断言。报告标注"烟测通过 ≠ 真机可播"。
3. **合规拦截**（新增 `config/blocklist.json`，dmca/nsfw）：接入 CI；README/订阅页加第三方源风险提示与权利反馈入口。
4. **文档收口确认**：本报告生效后，确认各端均以本文为入口；`TASK_BOARD.md` 只做流水账，不再承载指导。

### P1 · 工程化

5. **测活参数化 + 历史快照**：三轮 2/3 判据、超时、并发、图床 BIG/BAD 名单抽到 `config/probe.json`；记录连续失败次数（参考 Guovin/iptv-api）。
6. **发布链路兜底**：raw 校验 → 产物校验（含 P0 门禁）→ `release/latest.json` + 内容指纹 → purge → 失败不覆盖 latest（参考 azhansy/ds-tvbox）。
7. **点播健康度定时巡检**：把 744 站扫描 + 严格搜索复验做成每日/每周任务，自动更新排序权重与 `reports/status.json`（让"综合评价"可持续，而非一次性）。
8. **健康状态产物化**：地址页展示最快/最稳 Top20 与状态徽章（参考 mylazily/ziyuanzhan）。

### P2 · 体验与补强

9. **EPG 主备 + 降级**：加备源（试 51zmt 系）、超时降级、体积波动排查；GeoIP 受限频道加标记。
10. **图床名单配置化**：`config/pic_hosts.json`，前 20 席位禁止转圈源。
11. **真机验收矩阵**：对 7 个平台源 + 直播精选源建立 分组/搜索/详情/播放/清晰度/登录态/台标抓帧 核对表。
12. **type1 CMS 主力源 drpy 化**（严格可搜索的 18 个里挑前 10）：拿到筛选能力与统一兜底，消除假搜索风险；模板可脚本生成。
13. **搜索聚合去重**：同名影片跨源去重取最优线路（沿用 v7~v9 榜单骨架思路）。
14. **引擎测试台入库**：把本地 `engine_harness.mjs + scan_shard.mjs + cheerio 桩` 放进 `tools/engine/`（附 `npm i cheerio` 说明），远端也能做引擎级回归。
15. **CCTV-5/缺口卫视**：调研组播/UDPROXY 方案（HTTP 直链已证死路）。
16. **版本快照与回滚**：每次升版打 git tag + sha 清单 + 一键回退脚本。

## 7. 关键文件索引

| 文件 | 说明 |
|---|---|
| `output/vod_fongmi_v21.json` / `vod_tvbox_v21.json` | 当前正式点播 |
| `output/fongmi_live_v13.json` / `tvbox_live_v13.json` | 当前正式直播 |
| `live/iptv_cctv_ws_v13.m3u` | 直播精选源（钉版） |
| `reports/三轮综合排序依据_20261202.md`、`reports/vod_rounds_aggregate_20261202.csv` | v21 排序依据 |
| `reports/发布说明_v21_v13_20261202.md` | 发布说明 |
| `tools/` | 全部工具（实测/巡检/门禁/发布） |
| `archive/` | 全部历史版本与本文之前的所有交接/报告/研究文档 |
| `wallpapers/` | 壁纸库 |

## 8. 工作方式约定

- 执行端由用户在对话中直接指令，不做固定排班；动手前先读本文与 `TASK_BOARD.md`，完成后回写并推仓库。
- 回答需基于可验证事实，区分事实与推测；"推测"必须标注。
- 高并发测活会制造大量假死链（32 并发曾出现 0.4% 可用率假象），一律 ≤8 并发或按 `config/probe.json`。
