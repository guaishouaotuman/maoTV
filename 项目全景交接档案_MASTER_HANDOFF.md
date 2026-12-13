# maoTV 项目全景交接档案（MASTER HANDOFF）

> **这是本项目的最高优先级交接文档。** 目标：新启一个对话框的 AI / 新接手端，只要完整读这一份，就能全面了解项目全貌、不丢失任何经验教训、并能立即继续后续调优。
> **生成时间**：2026-12-04 08:30（北京）
> **当前正式版本**（2026-12-13 更新）：点播 **v41**（57 站 / 72 解析）/ 直播 **v32（TVBox+FongMi）**，基于合并层 v27（258 频道 / 1137 线路）。仓库 HEAD 以 GitHub 为准（`69bacf7`，2026-12-11）；v41 = v40（158 站）剔 101 个 TVBox 实机无内容源 + 巨量改 type=3 + 修 30 个缺依赖引擎，逐源依据见 `reports/v41_drop_list.json`。本档案生成于 2026-12-04，版本链历史保留，当前状态以本节与 `config/current.json` 为准。
> **配套文档**：`PROJECT_HANDOFF.md`（综合报告与优化指导）、`TASK_BOARD.md`（任务流水账）、`HANDOFF_LEARNINGS.md`（36 条经验库）、`交接报告_12月2日三端总结.md`、`交接报告_12月4日_v32收口总结.md`、`交接流程改进_多端踩坑与检查清单_20261204.md`、`仓库资源与自动化深度分析_20261204.md`。本档案是这些文档的**索引 + 去重收敛**，细节按需回原文查。

---

## 0. 30 秒速览（新对话框先读这段）

**项目是什么**：私人家庭电视盒子订阅源仓库 `guaishouaotuman/maoTV`，给 TVBox / FongMi 两种 App 提供「点播配置 JSON + 直播配置 JSON + 直播源 txt/m3u」。点播=聚合 57 个影视采集站（v41），直播=聚合公网可播的电视频道线路（v32/v27）。目标是**长期稳定 + 高质量内容**。

**谁在维护**：云端 WorkBuddy（云电脑）、本地端 WorkBuddy（小区宽带电脑）、家庭端/电视实测，三端接力。**执行端由用户对话指令指定，不设固定排班、不设定时任务**。仓库 `PROJECT_HANDOFF.md` 是唯一事实源。

**最重要的 5 条铁律**（违反即返工）：
1. 豆瓣永远 `sites[0]`、360 永远 `sites[1]`；门户型源优先置 sites[2..6]；其余按权重排序。
2. 地址以 `config/current.json.addresses` 为准：当前点播/直播均走 gh-proxy raw、**不带** `@main`（历史规则点播不带、直播带 `@main`，v40 起统一）；只发正式版号，不发 `_test` 候选。
3. HTTP 200 ≠ 可播 ≠ 内容合规；type3(drpy) 源必须真机验证搜索/播放。
4. 推送后必须 **purge CDN + 复测 HTTP 200 + 内容体检**，绝不"发版即收工"。
5. 多端交接先校验基线（读最新实测端文档 + md5 校验本地线上一致）；地址只从文件出（MD+HTML，HTML 带一键复制）；真机结论优先于无头。

**当前唯一有效订阅地址**（v41/v32，前缀 gh-proxy，以 `config/current.json.addresses` 为准；v40 及更早全部作废）：
```
点播 FongMi: https://gh-proxy.org/https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/output/vod_fongmi_v41.json
点播 TVBox : https://gh-proxy.org/https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/output/vod_tvbox_v41.json
直播 FongMi: https://gh-proxy.org/https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/output/fongmi_live_v32.json
直播 TVBox : https://gh-proxy.org/https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/output/tvbox_live_v32.json
```

**接手第一步**：核对线上 HEAD → 读本档案 §1/§4/§6 → 按 §8 检查清单打勾 → 再动手。

---

## 1. 项目定位与架构

### 1.1 仓库构成（线上 1348 文件，关键目录）

| 目录 | 作用 |
|---|---|
| `output/` | 正式配置：点播 `vod_{fongmi,tvbox}_vN.json`、直播 `fongmi_live_vN.json`/`tvbox_live_vN.json`、历史回滚锚点、订阅地址报告 |
| `live/` | 直播合并层：`iptv_merged_vN.txt`（TVBox 用）/`.m3u`（FongMi 用）、精选源、备用层 |
| `drpy/` | drpy2 自建源脚本（B站/虎牙/KPL/红果/网飞猫等）+ 引擎 `drpy2.min.js` |
| `vodlib/` | csp 蜘蛛 jar 库（含 1.98MB vox.jar 等），`libs/` 归位了 104 个 csp 站点依赖 |
| `tools/` | 19 个工具：巡检、门禁、发布、测试、生成脚本 |
| `config/` | 7 份配置：`current.json`（版本单一事实源）、`probe.json`（测活参数）、`blocklist.json`、`pic_hosts.json`、`jar_classes.json`、`alias.json`、`requirements.lock.txt` |
| `reports/` | 84 份报告 + 实测数据（`local_test/live_probe_v17.json` 837 线路逐条探测） |
| `archive/docs-history/` | 历史交接/研究/报告文档（**只进不出**，不作正式地址） |
| `.github/workflows/` | 3 个 GitHub Actions（quality-gate / update / update_vod） |
| `wallpapers_new/` | 9 张 1920×1080 科幻渐变壁纸（配置引用，勿删） |
| `HANDOFF_LEARNINGS.md` | 36 条经验教训库（`correction`/`insight`/`best_practice`/`convention`/`reference`） |

### 1.2 双端配置差异（关键）

| 维度 | FongMi | TVBox |
|---|---|---|
| 点播配置 | `vod_fongmi_vN.json` | `vod_tvbox_vN.json` |
| 直播配置 | `fongmi_live_vN.json` → m3u | `tvbox_live_vN.json` → txt |
| 直播多线路 | m3u 同名频道多行 url | **必须 txt**（`分组,#genre#` + 同名频道多行 url）——m3u 同名频道 TVBox 不合并线路 |
| 订阅地址前缀 | gh-proxy raw（不带 `@main`） | gh-proxy raw（不带 `@main`） |
| 版本序列 | 与 TVBox 共用同一递增序列，但直播版本号独立（点播 v32 / 直播 FongMi v17 / TVBox v20） |

### 1.3 版本链（完整演进，理解"为什么"）

```
点播：v19(假搜索剔除前) → v21(751站,家庭端) → v22(493站,274坏源隔离,云端)
     → v23(剔4假搜索,489站) → v24(剔猫眼P0+排位) → v25(猫眼降权回归尾部,虎牙关搜)
     → v26(门户源提权sites[2..6]) → v27(引擎本地化+icon) → v28(emoji分区统一,489站)
     → v29(门户排序误判作废) → v30(门户最终排序,小区宽带实测) → v31(优酷官→m3u8采集源)
     → v32(删优酷门户源,488站) ← 当前
直播：v11 → v12 → v13(5层容灾) → v14(结构性bug修复,48频道全测) → v16(txt化)
     → v17(三级线路合并,837线路) → v18(mp4广告清理,752线路) → v19(合并层,65死源清理,644线路)
     → v20(TVBox,txt)/v17(FongMi,m3u) ← 当前
```

**关键节点原因**：v22 隔离 274 坏源（后复核 17 误杀救回、242 确认）；v23 剔 4 个假搜索源（建安/最大资源站/最大资源/茅台资源，茅台实为接口禁搜 code 1002，AI漫剧属误判保留）；v24 猫眼资源真机实锤涉黄 P0 剔除；v25 用户多轮未复现决定降权保留尾部；v28 emoji 分区统一；v31 优酷官标题党+跳789广告页→换 m3u8 采集源；v32 优酷门户分类名不匹配致板块全空→删除。

---

## 2. 三端协同规则（当前有效版本）

> ⚠️ **注意**：`PROMPTS.md` 和 `PROJECT_HANDOFF.md` 里仍有「第 11 节认领协议抢锁」「runner 字段决定执行端」「按第 5.3/5.4/6.x 节」等**已作废的旧表述**（用户 2026-11-30 09:31 明确取消固定排班和认领协议）。以本节为准。

1. **执行端由用户在对话里直接指定**（"本地做"/"云端做"）；用户没指定时，收到任务的一端先向用户确认，不默认抢做。
2. **不设固定排班、不设定时触发**。GitHub Actions 只跑确定性脚本（门禁/巡检），不自动改正式配置。
3. **动手前**：读 `PROJECT_HANDOFF.md`（唯一事实源）+ `TASK_BOARD.md` + 线上最新 commit；md5 校验本地与线上一致；确认读到的是**最新实测端**的交接文档（多份并存时按时间排序，以实测收口为准）。
4. **完成后**：把结论/commit/线上验证写回 `TASK_BOARD.md` note → 回写 `PROJECT_HANDOFF.md` 与 `HANDOFF_LEARNINGS.md` → 推仓库 → purge → 复测 → 主动输出新版订阅地址文件。
5. **凭证**：PAT/token 严禁入库；用完即删（临时存 `/tmp`）。GitHub 连接器授权卡片若超时，从会话记录里找回用户提供的 PAT 是正当途径。
6. **回答基于可验证事实**，区分事实与推测；"推测"必须标注。

---

## 3. 铁律全集（13 条，违反即返工）

| # | 铁律 | 来源教训 |
|---|---|---|
| 1 | 豆瓣永远 `sites[0]`、360 永远 `sites[1]` 不动；其余按权重排序，门户型源（板块齐全+有内容+响应快）优先 sites[2..6] | 豆瓣第一定律被改过；门户源排序反复调 |
| 2 | 地址以 `config/current.json.addresses` 为准：当前点播/直播均 gh-proxy raw、不带 `@main`（历史规则点播不带、直播带 `@main`，v40 起统一）；只递增末尾版本号；平台 ext 钉版不得改回 `@main` | `@main` 缓存旧文件致"六站全空" |
| 3 | HTTP 200 ≠ 可播 ≠ 内容合规；type3 必须真机验证 | 猫眼 HTTP PASS 却涉黄；广东卫视 mp4 广告 HTTP 206 判可达 |
| 4 | drpy 钩子四禁：注释里 `var rule`、钩子内 `var d` 撞引擎 `let d`、缺 `detailUrl`、常量未挂 `globalThis`；模板正则双写反斜杠；推前过 `smoke_drpy.mjs` | LRN-20251202-003 真机全崩 |
| 5 | 升版流程：候选→实测→发布→文档回写→主动输出新地址→旧地址作废 | 多次地址格式违规 |
| 6 | `archive/` 只进不出，归档文件不作正式地址；PAT 不入库；测活并发 ≤8 | 32 并发曾现 0.4% 可用率假象 |
| 7 | 列表项字段必须 `url/title/img/desc`（setResult 只认这几个）；`vod_*` 只用于二级 `VOD={...}` | drpy 引擎契约 |
| 8 | 点播源调整后必须同步检查/补齐 icon 字段，保持图标一致性 | 12-03 图标遗漏 |
| 9 | TVBox 直播多线路必须 txt 格式，m3u 仅 FongMi 用 | m3u 同名频道 TVBox 不合并线路 |
| 10 | 推送后必须 purge + 复测 200 + 内容体检，绝不"发版即收工" | v31 发版 8 分钟后用户 404 |
| 11 | CMS 源（type=1）`categories` 名必须与源站 `ac=list` 的 `type_name` 完全一致，过 `check_cms_categories.py` | 优酷门户板块全空即因此 |
| 12 | 多端交接先校验基线：读最新实测端文档、md5 校验、实测数据落地本地（非 LFS 指针）、真机报告优先于无头 | 排产依据搞错、LFS 空指针反复踩 |
| 13 | 高并发测活一律 ≤8 或按 `config/probe.json`；真机 GUI 报告优先于无头 HTTP 报告 | 猫眼无头判 PASS、真机发现涉黄 |

> 注：`PROJECT_HANDOFF.md` §4 里铁律 9/10 有重复段落（72-73 行），是文档瑕疵，以本表 13 条为准。

---

## 4. 当前状态（2026-12-04 08:30）

### 4.1 配置与地址

| 项 | 状态 |
|---|---|
| 点播 v41 | 57 站 / 72 解析；sites[0]=豆瓣、sites[1]=360 不动；巨量 type=3 JS 源（五项 TVBox 实机通过）；剔除 101 个 TVBox 实机无内容源；7 个待复核源保留观察 |
| 直播 v32 | 合并层 v27：258 频道 / 1137 线路；首切命中 100%；CCTV-1 源12 提档、凤凰电影移除、3 条 mp4/flv 伪装直播删除 |
| 仓库 HEAD | `69bacf7`（2026-12-11 chore: current.json 指向 v41） |
| CDN 状态 | 4 个正式地址 purge 后 HTTP 200；注意 jsDelivr 对大仓库偶发 "Package size exceeded 50MB" 403（见 §6） |
| 凭证 | PAT 用完即删，未入仓 |

### 4.2 已完成（P0/P1/P2 工程化，历史累积）

- **门禁五件套**：`check_csp_classes.py`（csp 类名）、`smoke_drpy.mjs`（3 层烟测）、`check_blocklist.py`（合规）、`check_live_content.py`（直播内容级）、`normalize_channel.py`（频道归一）。
- **P1 四项**：`guard_publish.py`（幂等发布兜底）、`demote_pool.py`（降权池）、`rank_tiers.py`（分档）、`freeze_source.py`（冻结状态机）。
- **P2 四项**：`gen_health_report.py`（健康 6 件套）、`epg_enhance.py`（EPG 提取）、`acceptance_matrix.md`（真机矩阵）、依赖哈希锁+SECURITY.md。
- **版本解耦**（12-04）：`config/current.json` 单一事实源、`guard_publish.py` 按内容特征识别、`check_cms_categories.py` 新增。
- **实测数据产物化**：4 份真机报告 + 837 条逐线路探测已落地 `reports/`。

### 4.3 已知问题（按危害排序）

| 问题 | 现状/处置 |
|---|---|
| 猫眼资源内容污染 | 12-03 真机实锤涉黄 P0，用户多轮未复现，v25 降权尾部保留；遇内容不符换源 |
| 魔都等源赌博广告水印 | P1，盗版采集源通病，配置层无法根除，订阅页有合规提示 |
| 242 坏源 | v22 已隔离 `reports/quarantine_20261202.json`，可回滚；17 误杀已救回 |
| 65 死频道 | v19 已删（公网无源：CCTV 付费组播/境外付费 HBO 东森中天/关停地方台） |
| 9 组跨频道共用 URL | 列 `reports/复核清单_同类型可疑源_20261203_2311.md`，用户手机端复核，未擅自删 |
| jsDelivr 50MB 限制 | 大仓库偶发 403，订阅 JSON 路径正常；长期建议清理大文件或迁轻量仓 |
| FongMi 老版本加载 v23 失败 | MalformedJson column 11=spider 字段，需升级 FongMi；TVBox 正常 |
| GitHub Actions 失效 | 3 个 workflow 引用旧版本/LFS 空指针/缺失脚本，观察模式，见 §6 |

---

## 5. 下一步调整方向（按优先级，供继续调优）

> 原则：**先验证、再优化、最后固化流程**；能静态判定的自己做，不把问题甩给用户真机测；不为"显得在优化"去动公网物理无源的频道。

### P0（先做）
1. **网飞猫搜索 0 结果排查**：真机加载通、分类被作者禁用（搜索驱动设计）、搜庆余年/狂飙 0 结果。初判其 API 经 DoH TXT 加密下发（`v.dsmovie2019.tv`），解密域名在模拟器网络不可达——与红果 tix8opu 同类网络层问题。当前 v32 配置里已无网飞猫源（历史遗留待办）。
2. **GitHub Actions 修复**：`quality-gate.yml` 版本引用改读 `config/current.json`、关键门禁（csp/blocklist nsfw/CMS 分类）转真拦截；`update_vod.yml`/`update.yml` 因引用缺失脚本且无人审核自动 push，建议改 `workflow_dispatch` 手动触发（**待用户确认**，保守未动）。

### P1
3. **内容级门禁固化**：把"mp4 伪装直播""板块空""平台源跳广告页"写成断言，改源触发即报错（已在 `check_live_content.py` 有雏形）。
4. **9 组跨频道共用 URL 复核**：用户手机端确认内容是否与频道名一致，再决定是否删。
5. **云朵动漫板块接口修复**（v29 误判已修正，板块部分可用）。

### P2（长期稳定）
6. **巡检趋势化**：连续失败→冻结→回归，复用 `freeze_source.py`，长期自动淘汰坏源。
7. **健康看板接 Pages**：`gen_health_report.py` 产物可视化。
8. **type1 CMS 主力源 drpy 化**（严格可搜索的 18 个里挑前 10），拿筛选能力+统一兜底，消除假搜索风险；需真机验收后定。
9. **搜索聚合去重**：同名影片跨源去重取最优线路。
10. **CCTV-5/缺口卫视**：调研组播/UDPROXY（HTTP 直链已证死路）。
11. **仓库瘦身**：清理大文件（旧 jar/截图），或迁轻量仓做 CDN 分发，规避 jsDelivr 50MB 限制。

### 刻意不做
- 定时巡检（用户明确不设定时，改按需手动）。
- 65 个全失败频道强行补线（公网物理无源，强补造成"频道名与内容不符"，正是越改越差的根源）。
- 自动无人审核 push 改正式配置（历史产生过假搜索/标题党）。

---

## 6. 技术陷阱库（踩过的坑，防重犯）

> 完整 36 条见 `HANDOFF_LEARNINGS.md`，此处收敛最容易致命的 12 个。

| 坑 | 后果 | 正解 |
|---|---|---|
| 读错交接依据（办公 v28 vs 小区宽带实测版） | 源头错，全白做 | 多份文档按时间排序，以最新实测收口为准；md5 校验基线 |
| 实测数据在云端、本地是 LFS 空指针 | 每次接手重拉、让用户重测 | 数据 json/md 必须入库禁用 LFS；截图不入仓 |
| 发版即收工不 purge | 用户 8 分钟后 404 | 推送→purge→复测 200→体检→才报完成 |
| `_test` 候选/带 `@main` 点播地址 | 用户明确拒绝，地址难复制 | 只发正式版号，地址只从 MD+HTML 文件出 |
| jsDelivr `@main` 缓存旧文件 | 六站"全空"假象 | 点播不带 `@main`、只递增文件名绕缓存；诊断先 raw 交叉验证 |
| drpy 假 harness 掩盖加载 bug | 真机全部加载失败 | 必须用真实 `drpy2.min.js` 引擎测全钩子 |
| 猫眼无头判 PASS 真机涉黄 | 合规事故 | 真机 GUI 优先；HTTP 200≠内容合规 |
| csp 类名误判（274→17 误杀） | 好源被当坏源 | 用完整 vox.jar（1.9MB/312 类）校正，隔离不硬删 |
| 高并发测活（32/40） | 0.4% 可用率假象 | 并发 ≤8 |
| 优酷门户分类名不匹配 | 板块全空 | categories 逐字对齐源站 type_name |
| 门禁 WATCH 停 v21/v13 | 门禁形同虚设 | 从 `config/current.json` 读版本，按内容特征识别 |
| jsDelivr 50MB 限制 | 文档 CDN 偶发 403 | 订阅 JSON 路径正常；大文件清仓或迁轻量仓 |

---

## 7. 关键文件索引（接手按需查原文）

| 想了解什么 | 读哪个文件 |
|---|---|
| 项目全貌/铁律/路线图 | 本文 + `PROJECT_HANDOFF.md` |
| 版本流水账/谁做了什么 | `TASK_BOARD.md`（按 T-YYYYMMDD-NN 倒序） |
| 所有经验教训（36 条） | `HANDOFF_LEARNINGS.md`（按 LRN- 编号） |
| 12-02 三端分工细节 | `交接报告_12月2日三端总结.md` |
| 12-04 v32 发版细节 | `交接报告_12月4日_v32收口总结.md` |
| 多端交接踩坑清单 | `交接流程改进_多端踩坑与检查清单_20261204.md` |
| 工具链/自动化分析 | `仓库资源与自动化深度分析_20261204.md` |
| 实机测试方法（adb/帧差/截图） | `reports/实机测试方法与总结_20261203.md` |
| 小区宽带全量实测结论 | `CLOUD_HANDOFF_2026-12-03_本机实测收口.md` + `reports/本机实测_新版TVBox_全量_20261203.md` |
| 真机验收 P0 事故 | `reports/真机验收报告_20261203.md` |
| 直播线路逐条探测 | `reports/local_test/live_probe_v17.json`（837 条） |
| 优酷替换/直播清理决策 | `reports/候选配置说明_优酷替换与直播清理_20261203.md` + `reports/复核清单_同类型可疑源_20261203_2311.md` |
| 调用提示词（旧版，参考用） | `PROMPTS.md`（注意含作废表述，以本文 §2 为准） |

---

## 8. 接手检查清单（逐条打勾再动手）

### A. 基线确认（防读错依据）
- [ ] 已核对线上最新 commit，本地与线上 md5 一致
- [ ] 已确认读到的是最新实测端交接文档（非办公电脑旧快照）
- [ ] 有真机 GUI 报告时以其结论优先于无头报告

### B. 数据完整（防 LFS 空指针）
- [ ] 实测数据落地本地 `reports/`，非 Git LFS 指针
- [ ] 逐线路探测 json 本地可读，不需重新拉或让用户重测

### C. 动手约束（防格式违规）
- [ ] 地址以 `config/current.json.addresses` 为准（当前 gh-proxy 前缀、不带 `@main`）；只发正式版号
- [ ] 改 type1 CMS 源前过 `check_cms_categories.py`（分类名对齐）
- [ ] 改 drpy 源前过 `smoke_drpy.mjs`（真实引擎）
- [ ] 豆瓣[0]/360[1] 不动；并发 ≤8

### D. 发版收尾（防 404/地址难复制）
- [ ] 推送 → purge（CF+FY finished）→ 复测 4 地址 200 + 内容体检
- [ ] 地址以 MD+HTML 文件输出，HTML 带一键复制
- [ ] 升版同步更新 `config/current.json`、`guard_publish.py` WATCH、三份交接文档、订阅地址报告
- [ ] PAT 用完即删，未入仓

---

## 9. 最后更新记录

- **2026-12-04 08:30**：创建本全景档案，整合 PROJECT_HANDOFF / 三端总结 / 踩坑清单 / 自动化分析 / v32 收口 / 36 条经验库 / 小区宽带收口 / 实机方法论 / 8 份实测报告，收敛为自包含交接文档。发现并记录 PROJECT_HANDOFF §4 铁律 9/10 重复、PROMPTS.md 含作废表述两处文档瑕疵。
