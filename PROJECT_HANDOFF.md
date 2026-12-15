# maoTV 项目交接 · 综合报告与优化指导（2026-12-04 收口版）

> **🚨 新启对话框 / 首次接手：请先读 `项目全景交接档案_MASTER_HANDOFF.md`**（自包含全景，覆盖版本链/铁律全集/36条经验索引/三端踩坑/当前状态/下一步方向/接手清单）。本文是综合指导，MASTER 是索引与去重收敛，两者冲突以 MASTER 的「当前状态」为准。
> **云端 WorkBuddy 接手请以本文为唯一入口。** 历史细节全部在 `archive/docs-history/` 与 `reports/`，正文不再重复。
> 本报告合并了三方工作：**本地端**（上午，平台源修复与巡检）、**家庭端**（晚间，小区宽带实测与 v21/v13 发布）、**云端**（清晨点播源修复 + 深夜 v22 发布）。
> 当前正式版本：**点播 v41（57 站）/ 直播 v32（FongMi+TVBox）/ 合并层 v27（258 频道·1137 线路）**。仓库 HEAD 以 GitHub 为准，基线 `69bacf7`（2026-12-11）；v41 = 在 v40（158 站）基础上巨量 type=1→type=3、修复 30 个缺依赖引擎、剔除 101 个 TVBox 实机无内容源（57 站），逐源依据见 `reports/v41_drop_list.json`。地址前缀统一 gh-proxy，以 `config/current.json.addresses` 为准。

---

## 0. TL;DR（2026-12-03 19:45 收口，接手先读这段）

- **任务目标**：维护电视盒子订阅源仓库 `guaishouaotuman/maoTV`；云端/本地/家庭三端 WorkBuddy 接力，执行端由用户对话指令，动手前读本文 + `TASK_BOARD.md`，完成后回写推仓库。
- **实机测试必读**：`reports/实机测试方法与总结_20261203.md`——adb daemon 子进程保活、截图 CRLF 坑、三帧差判据、熄屏防护、遥控 9978 接口、UI 自动化、直播 txt 格式、ext 必须 raw<5s 等全套可复现方法，接手实机工作前必读。
- **当前正式**：点播 v41（57 站；豆瓣[0]+360[1]固定，门户区不动；巨量 type=3 JS 源，剔除 101 个 TVBox 实机无内容源，7 个待复核源保留观察）· 直播 v32（FongMi+TVBox），基于合并层 v27=258 频道/1137 线路。
- **作废**：点播 v19~v40（含 v28、v30 候选、所有 _test 测试版；v39/v40 仅回滚锚点）、直播 v11~v30（tvbox/fongmi，v30 仅回滚锚点）、合并层 iptv_merged_v17~v25，仅回滚锚点。当前唯一正式：v41 / v32 / v27。
- **12-03 完成**：假搜索剔除(v23)→猫眼P0发现与降权回归(v24/v25)→门户源加权(v26/v27)→emoji分区统一(v28)；直播结构性bug修复(v14/v16 txt化)→三级线路合并(v17/v18,837线路)；红果真机全链路可用、MG/AQY引擎本地化、全站icon统一、实机测试方法论沉淀。
- **待办 P0**：网飞猫搜索0结果排查（家庭网络优先）；实机复测常态化（多关键词×多轮2/3判据）。
- **待办 P1**：合并层1137线路逐条探活（v27；837 为 v17 历史值）；直播ext多CDN容错；猫眼内容污染监控；搜索聚合去重。
- **待办 P2**：EPG备源；CCTV-5组播；版本快照回滚；真机矩阵剩余项（清晰度/台标/登录态）；Guovin每周同步自动化；FongMi端v23+兼容。
- **技术红线**：HTTP 200≠可播≠内容合规；TVBox直播多线路必须txt格式；直播ext必须raw源<5s；drpy钩子四禁；推送后必须purge；发布后必须主动输出地址块；高并发≤8。

---

## 1. 当前正式版本与订阅地址

| 端 | 版本 | 正式地址 |
|---|---|---|
| FongMi 点播 | v41（57 站） | `https://gh-proxy.org/https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/output/vod_fongmi_v41.json` |
| FongMi 直播 | v32（合并层 v27） | `https://gh-proxy.org/https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/output/fongmi_live_v32.json` |
| TVBox 点播 | v41（57 站） | `https://gh-proxy.org/https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/output/vod_tvbox_v41.json` |
| TVBox 直播 | **v32（合并层 v27 txt 版）** | `https://gh-proxy.org/https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/output/tvbox_live_v32.json` |

- 地址一律以 `config/current.json.addresses` 为准：当前点播与直播均走 gh-proxy raw 前缀、不带 `@main`（历史 jsdelivr 时代点播不带、直播带 `@main`，v40 起统一）；只递增文件名末尾版本号绕旧缓存。
- 回滚锚点保留在 `output/`：`vod_*_v28.json`（v31 上一版）、`vod_*_v22.json`、`vod_*_v21.json`、`fongmi_live_v15.json`、`tvbox_live_v18.json`、`iptv2_v11.m3u`。**v19~v30（含 v28/v30/_test）/fongmi_live_v13~v15/tvbox_live_v13~v18 地址全部作废、禁止再发布，仅作回滚。**
- 订阅地址报告按「版本号+时间戳」命名：当前唯一有效为资料库 `maoTV_发版文件_V41_20261211.md`（MD，含正式地址/作废清单/换源说明）；`maoTV订阅地址_V32_20261204.md/.html` 及更早全部作废，"最新版"命名已废弃。

## 2. 项目构成速览

| 内容 | 说明 |
|---|---|
| 点播 v28 | 489 站：同 v27 排序+全站 icon 统一（icons/ 18 枚 PNG） `sites[0]`；7 个平台自建源置顶；其余按三轮实测综合分排序；242 个确认坏源（258 站点）已隔离、可回滚；v23 再剔除 4 个假搜索/禁搜源 |
| 平台自建源（drpy，ext 钉版） | 🌀360资源(筛选)、🌀CNFLIX(全集+三线兜底)、🌀B站点播、🌀虎牙点播、🌀快车资源、🌀KPL、🌀B站直播 |
| 直播 v13 | 5 层订阅：实测精选(钉版 `live/iptv_cctv_ws_v13.m3u`，77 线路) → 原精选(回滚) → jsDelivr → Fastly → Raw；后备 m3u 335 频道/1682 线路 |
| 壁纸库 | `wallpapers_new/` 9 张 1920×1080 科幻纯色渐变（共约 364KB），默认 `01-nebula-blue.jpg`；旧 `wallpapers/` 实景照弃用 |
| 工具 | 实测/巡检：`tools/home_test.py`、`tools/check_live.py`、`tools/check_live_content.py`；门禁：`tools/check_csp_classes.py`、`tools/smoke_drpy.mjs`、`tools/check_blocklist.py`；发布/健康：`tools/guard_publish.py`、`tools/gen_health_report.py`、`tools/vod_health_patrol.py`；引擎台：`tools/engine/engine_harness.mjs` |

## 3. 今日完成工作（三方合并时间线）

| 时段 | 端 | 内容 |
|---|---|---|
| 清晨 | 云端 | 六源平台订阅发布；v19 真机修复（红果/黑莓等） |
| 上午 | 本地端 | 六站"全空"根因定位（jsDelivr @main 缓存旧文件）；真引擎测试台建立；B站/虎牙/KPL/CNFLIX/360/快车 平台源从零到可用；扫描 744 站 + 搜索瘦身 362→130；发现 97 个外链规则搜索钩子必炸、300+ csp 指向 jar 中不存在的类；360 筛选（年份/更新时间）；多线路兜底；直播 v12 精选源 + EPG；排序规则与假搜索剔除 |
| 晚间 | 家庭端 | 小区宽带三轮实测（判据：3 中 2 败才沉底）；**点播 v21 / 直播 v13 发布**；名称/图标统一清理（642 条）；壁纸库；旧产物归档 `archive/`；订阅报告改版本号+时间戳命名 |
| 深夜 | 云端 | 274 坏源复核（17 误杀救回、242 唯一 api/258 站点隔离、可回滚）；P0/P1/P2 全量工程化（并发≤8、门禁五件套、健康产物化）；科幻渐变壁纸；**点播 v22 发布**（751→493 站，commit `5e583900`） |

实测基线（小区宽带，3 轮中位）：直播精选 75/77；EPG 波动大仅判可达；CMS 真搜索 14；CMS 可达 30/39；外链 ext 可达 269/350。

## 4. 必须遵守的铁律（违反即返工）

1. **豆瓣永远 `sites[0]`、360 永远 `sites[1]` 不动**（12-03 铁律调整：平台源不再固定顺序）；**其余按权重排序——门户型源（板块分类齐全+板块有内容+响应快，如芒果TV/爱奇艺/腾讯视频/北漂/云朵）优先置前（当前 sites[2..6]）**。
2. **地址以 `config/current.json.addresses` 为准**：当前点播/直播均 gh-proxy raw、不带 `@main`（历史规则点播不带、直播带 `@main`，v40 起统一）；只递增末尾版本号；`tpl_*`/平台 ext 钉版不得改回 `@main`。
3. **HTTP 200 ≠ 可播**；type3（drpy）源的搜索与播放必须真机验证，HTTP 层结果一律标注"仅可达"。
4. **drpy 钩子四禁**（历史 4 个致命 bug）：注释里出现 `var rule`；钩子内 `var d` 与引擎 `let d` 撞名；缺 `detailUrl`；常量未挂 `globalThis`。**模板字符串里正则必须双写反斜杠**（`\/` 会被转义成 `/` 导致钩子静默失效）。推 drpy 前必须过 `tools/smoke_drpy.mjs`（原 check_hooks.js 已并入，接入推送门禁）。
5. **升版流程**：改动先出测试订阅/候选 → 实测确认 → 才发布 v(N+1) 两端文件 → 全套文档回写 → 主动输出新地址 → 旧地址作废。
6. **归档区文件不得作为正式地址发布**；`archive/` 只进不出（回滚锚点除外）。
7. **PAT/凭证不入库**。
8. 列表项字段必须是 `url/title/img/desc`（`setResult` 只认这几个）；`vod_*` 只用于二级 `VOD={...}`。
9. **点播源调整后必须同步检查/补齐站点小图标（icon 字段），保持图标一致性**（12-03 新增）。
10. **TVBox 直播多线路必须用 txt 格式**（`分组,#genre#` + 同名频道多行 url）——m3u 同名频道 TVBox 不合并线路；m3u 仅 FongMi 端使用（12-03 教训）。
11. **推送后必须 purge + 复测**（12-04 教训）：v31 于 23:59 推送、用户 00:07 测试报 HTTP 404（jsDelivr 边缘节点未同步新文件名）。发版收尾固定为：推送 → purge（`purge.jsdelivr.net/gh/...` 确认 CF+FY finished）→ 复测 4 地址 HTTP 200 + 内容体检 → 才报完成。绝不再"发版即收工"。
12. **CMS 源分类名必须与源站一致**（12-04 教训）：type=1 源的 `categories` 名必须与源站 `ac=list` 的 `type_name` 完全一致，否则板块全空（优酷门户即因此删除）。改动前过 `tools/check_cms_categories.py`。
13. **多端交接先校验基线**（12-04）：接手先读最新实测端交接文档（当前小区宽带端 `CLOUD_HANDOFF_2026-12-03_本机实测收口.md`），md5 校验本地与线上一致再动手；实测数据必须落地本地（非 LFS 指针）；真机 GUI 报告优先于无头报告。完整清单见 `交接流程改进_多端踩坑与检查清单_20261204.md`。
14. **直播"可达"分层验证（新增铁律14）**（12-14 实测）：列表 HTTP 200 ≠ TS 分片可取 ≠ 真机出画。门禁 `check_live_content.py` 只判列表层，结论必须标注层级；只有列表层证据一律写"仅列表可达"。深圳卫视线路1 列表 OK（880B）但分片 HTTP 502，真机切"线路1/15"后 27 秒黑屏；20 条判 OK 线路抽分片仅 13 条 PLAYABLE（65%）。
15. **真机出画双证据（新增铁律15）**（12-14 实测）：帧差>2.0 只是必要非充分条件。加载转圈会造成亮度 0↔7、帧差 6.9~7.5 的周期跳变，8 个频道初判 playing=True 全是误判。判出画须同时满足视频区（排除顶部标签与底部 EPG 栏）亮度>15、方差>25，并抽验台标/EPG 与频道名一致；单帧差达标而视频区黑屏判"转圈未出画"。
16. **死链率报告四要素（新增铁律16）**（12-14 实测）：分母口径（线路/频道）、判据层级（列表/分片/真机）、网络环境（境外/国内）、采样时刻，缺一不可。跨环境数据冲突时并列列出标为人工复核，不择一采信。门禁 47.2%（境外列表层）、本机国内网络 56.64%（644/1137 列表层）、分片层可播率 65%（样本 20），三者不可互相替代。
17. **死链是线路级指标，不得解读为频道不可看率（新增铁律17）**（12-14 实测）：多线路频道采用"死线沉底、首切命中"设计。报告须同时给线路级 DEAD 占比、首线路可达频道数、真机首切命中。CCTV-1 综合 11 线中 8 线 DEAD 但第 1/2/11 线 OK，真机首切命中；四川卫视 OSD"线路3/9"，前 2 线失败后自动切第 3 线，机制生效。

## 5. 已知问题（合并清单，按危害排序）

| # | 问题 | 现状 |
|---|---|---|
| 0 | 猫眼资源：12-03 12:00 真机实测到涉黄片源；**用户多轮实测未复现，决定恢复使用并降权至尾部（v25）**——该源部分片源可能被污染，遇内容不符请换源 | 涉黄实测记录保留于 `reports/真机验收报告_20261203.md`；魔都资源赌博广告水印 P1 仍存在 |
| 1 | **csp 缺类源**：初判 324/362 个指向 jar 中不存在的类；完整 vox.jar（1.9MB/312 类）校正后 17 个误杀救回，242 唯一 api（258 站点）确认坏源 | v22 已隔离（`reports/quarantine_20261202.json` 可回滚），主配置只保留类存在者 |
| 2 | **type3 平台源搜索与播放未真机验证**（HTTP 层只能证明"可达"） | 12-03 雷电模拟器 adb 通道已打通（daemon 子进程保活），TVBox 搜索/详情/播放真机通过并发现 P0 涉黄源；FongMi 该版本加载 v23 失败待新版复验。详见 `reports/真机验收报告_20261203.md` |
| 3 | 4 个假搜索稳定存在：`最大资源`、`茅台资源`、`AI漫剧[豪华·1098部]`、`建安`（wd 被忽略，返回全站列表）。**12-03 本地端实测修正**：最大资源站/最大资源/建安确认假搜索（总数=全站）；茅台资源为接口禁搜（code 1002）；AI漫剧搜索正常（搜「凡尘」→1 条、《逆袭》→4 条），属误判 | 4 源已在 v23 剔除（searchable=0，列表清理）；AI漫剧保留 |
| 4 | 稳定失败直播线路：`CCTV5+`、`CCTV-3 (720p)`、`天津卫视`；`CCTV-5` 为运营商组播，公网拿不到 | 精选源已沉底 |
| 5 | EPG 体积 128KB/0/9.7MB 剧烈波动（限速/超时），单点无备源 | 仅判可达 |
| 6 | 文档版本快照漂移 | 本文已收口至 v23/v13；`TASK_BOARD.md`、`acceptance_matrix.md` 同步对齐 |
| 7 | 9 个卫视 + 江苏等缺口频道 HTTP 直链全死 | 需组播/UDPROXY 方向 |

## 6. 综合优化路线图（三方建议合并去重，按优先级）

> **状态（2026-12-02 深夜收口）**：P0 五件套 + 并发收敛≤8 + P1 四项 + P2 四项均已落地并推送（详见 `reports/P0质量门禁完成报告_20261202.md`、`reports/P1_P2完成报告_20261202.md`、`reports/v22生成报告_20261202.md`）。P2-10 图床名单 `config/pic_hosts.json` 与 P2-14 引擎测试台 `tools/engine/engine_harness.mjs` 已补齐；P1-7 点播巡检按用户要求改为**按需手动**工具 `tools/vod_health_patrol.py`（不做定时）。下方条目保留为设计依据。

### P0 · 立即做

1. **csp 类名门禁 + 隔离**（`tools/check_csp_classes.py`）：从实际 jar 提取类名核对每个 `csp_*`；缺失类写入 `output/csp_quarantine.json`，主配置只保留类存在者。CI 严格模式发现新增坏类即失败。**先隔离不硬删**。✅
2. **type3 三层烟测**（`tools/smoke_drpy.mjs`）：9 方法契约 → 真引擎加载 → 依赖探活；把铁律第 4 条的 4 个 bug 做成断言。报告标注"烟测通过 ≠ 真机可播"。✅
3. **合规拦截**（`config/blocklist.json`）：接入 CI；README/订阅页加第三方源风险提示与权利反馈入口。✅
4. **文档收口确认**：本报告生效后，确认各端均以本文为入口；`TASK_BOARD.md` 只做流水账，不再承载指导。✅

### P1 · 工程化

5. **测活参数化 + 历史快照**：三轮 2/3 判据、超时、并发、图床 BIG/BAD 名单抽到 `config/probe.json` + `config/pic_hosts.json`；记录连续失败次数。✅
6. **发布链路兜底**：raw 校验 → 产物校验（含 P0 门禁）→ 失败不覆盖基线（`tools/guard_publish.py`）。✅
7. **点播健康度巡检**（按需手动，非定时）：`tools/vod_health_patrol.py` 做可达性探测 + 严格搜索复验 → 更新 `reports/health/` 与 `reports/status.json`；用户明确不设定时任务。✅
8. **健康状态产物化**：`tools/gen_health_report.py` 生成最快/最稳 Top 与状态徽章 6 件套。✅

### P2 · 体验与补强

9. **EPG 主备 + 降级**（`tools/epg_enhance.py`）：识别真实 x-tvg-url，排除 epg.pw/stream 假 EPG。✅
10. **图床名单配置化**：`config/pic_hosts.json`，前 20 席位禁止转圈源。✅
11. **真机验收矩阵**：`reports/acceptance_matrix.md`（点播 V1-V10 / 直播 L1-L8 / 工程 E1-E9）。12-03 雷电模拟器9（v9.0.24.2）真机 adb 通道已打通——关键是把 adb daemon 作为 Python 子进程保活（本环境工具间隙会杀后台 daemon），方法见 `tools/real_device_verify.py`。TVBox 完成搜索→详情→播放全链路真机验收，并发现 P0 涉黄源；剩余清晰度/台标/登录态等项未做。详见 `reports/真机验收报告_20261203.md`。🟡 部分完成
12. **type1 CMS 主力源 drpy 化**（严格可搜索的 18 个里挑前 10）：拿到筛选能力与统一兜底，消除假搜索风险。⬜ 未做（需真机验收后再定）
13. **搜索聚合去重**：同名影片跨源去重取最优线路。⬜ 未做
14. **引擎测试台入库**：`tools/engine/engine_harness.mjs`（真实 drpy2.min.js 加载 + cheerio 桩）。✅
15. **CCTV-5/缺口卫视**：调研组播/UDPROXY 方案（HTTP 直链已证死路）。⬜ 未做
16. **版本快照与回滚**：`reports/quarantine_20261202.json` 258 条完整信息可回滚 + v20/v21 锚点。✅

## 7. 关键文件索引

| 文件 | 说明 |
|---|---|
| `output/vod_fongmi_v22.json` / `vod_tvbox_v22.json` | 当前正式点播（493 站） |
| `output/fongmi_live_v13.json` / `tvbox_live_v13.json` | 当前正式直播 |
| `live/iptv_cctv_ws_v13.m3u` | 直播精选源（钉版） |
| `reports/v22生成报告_20261202.md`、`reports/quarantine_20261202.json` | v22 生成依据 + 258 条隔离站点（可回滚） |
| `reports/三轮综合排序依据_20261202.md`、`reports/vod_rounds_aggregate_20261202.csv` | v21 排序依据（v22 沿用） |
| `reports/发布说明_v21_v13_20261202.md` | v21 发布说明（历史） |
| `reports/acceptance_matrix.md` | 真机验收矩阵（用户 12-03 决定推迟；本机有雷电9但窗口不在可交互会话，授权入口缺失，无法自动化） |
| `reports/无头链路验收报告_20261203.md` | 12-03 替代验证：点播 18 源搜索→详情→分片（4 PASS/8 需真机/6 失败），直播 73/77 出流；`tools/headless_verify.py` 可复现 |
| `reports/全量实测与排位评估报告_20261203.md` | 12-03 全量实测与排位评估（HTTP 17源+真机聚合搜索+真机播放抽查+红果真机全链路可用+网飞猫0结果待查+v24排位依据） |
| `reports/真机验收报告_20261203.md` | **12-03 真机 GUI 验收（优先于无头报告）**：雷电模拟器 adb 通道打通方法、TVBox 搜索59/687源195结果+详情+播放全通过；**P0 猫眼资源播放涉黄内容**、建安假搜索真机实锤、FongMi 加载 v23 失败；`tools/real_device_verify.py` 可复现 |
| `reports/TVBox真机播放验收报告_v23v13_20261203.md` | 12-03 12:55 TVBox 真机点播+直播实际播放验收**双双通过**（配置切换 9978 遥控+UI 空框输入法、"搜源 N/116"版本铁证、点播帧差 43.8、CCTV-1 1080p 帧差 55.6、EPG 正确）；新发现魔都资源片头赌博广告水印（P1）；遗留猫眼 P0 待 v24 |
| `drpy/hongguo_duanju_v2.js` / `drpy/wangfeimao.js` | 12-03 修复 bug2(var d撞名)+bug4(常量未挂 globalThis)，两独立工具 L1 全过；接口层实测红果带 UA 200、网飞猫 DoH TXT 200；**真机可播仍待电视前验证**（commit `72b01551`） |
| `config/pic_hosts.json`、`config/probe.json` | 图床 BIG/BAD 名单 + 统一测活参数 |
| `tools/` | 全部工具（实测/巡检/门禁/发布/引擎台） |
| `archive/` | 全部历史版本与本文之前的所有交接/报告/研究文档 |
| `wallpapers_new/` | 科幻渐变壁纸库（9 张 1080p） |

## 8. 工作方式约定

- 执行端由用户在对话中直接指令，不做固定排班；动手前先读本文与 `TASK_BOARD.md`，完成后回写并推仓库。
- 回答需基于可验证事实，区分事实与推测；"推测"必须标注。
- 高并发测活会制造大量假死链（32 并发曾出现 0.4% 可用率假象），一律 ≤8 并发或按 `config/probe.json`。
