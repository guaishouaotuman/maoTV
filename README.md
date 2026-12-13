# maoTV · 电视盒子订阅源项目说明书



> **一句话**：给 TVBox 与 FongMi 提供长期可用的点播/直播订阅配置，聚合 57 个影视采集站与 258 个直播频道，并持续实测淘汰坏源。

>

> **当前正式版**：点播 **v41**（57 站 / 72 解析）｜直播 **v32**，合并层 v27（258 频道 / 1137 线路）

> **基线日期**：2026-12-11　**文档基线 HEAD**：`69bacf7`（以仓库最新提交为准）

> **接手先读**：本文件 → [`docs/迭代升级要求.md`](docs/迭代升级要求.md)（强制交付契约） → [`项目全景交接档案_MASTER_HANDOFF.md`](项目全景交接档案_MASTER_HANDOFF.md)



---



## 0. 三分钟上手（电视端）



### 0.1 四个正式地址



| App | 点播（填「点播/配置地址」） | 直播（填「直播/直播源地址」） |

|---|---|---|

| **FongMi 影视** | `https://gh-proxy.org/https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/output/vod_fongmi_v41.json` | `https://gh-proxy.org/https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/output/fongmi_live_v32.json` |

| **TVBox / TVBoxOSC** | `https://gh-proxy.org/https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/output/vod_tvbox_v41.json` | `https://gh-proxy.org/https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/output/tvbox_live_v32.json` |



**规则**：当前所有正式地址统一走 `gh-proxy.org/https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/` 前缀（既不带 `@main`，也不经 jsDelivr），一律以 `config/current.json` 的 `addresses` 为准。直播与点播是两个独立入口，分开填，不能互串。



### 0.2 FongMi 设置



1. 设置 → 点播 → 配置地址 → 填 FongMi 点播地址。

2. 设置 → 直播 → 直播源地址 → 填 FongMi 直播地址。

3. 返回首页，等待配置加载；若首页为空，先检查网络与地址是否完整。



### 0.3 TVBox 设置



1. 设置 → 配置地址 → 点播输入框 → 填 TVBox 点播地址 → 确定。

2. 设置 → 直播 → 配置地址 → 填 TVBox 直播地址 → 确定。

3. 重启 App。版本是否生效，可看搜索页的「搜源 N/M」计数是否与当前版本一致。



### 0.4 常见使用问题



- **首页空白 / 一直转圈**：先换网络重试；仍失败时用 raw 地址交叉验证，确认不是 CDN 缓存问题。

- **直播只有 1 条线路**：TVBox 必须使用 txt 合并层；m3u 同名频道在 TVBox 端不会合并线路。

- **频道显示「CCTV 高清 源 1/1」**：这不是频道，是直播 ext 加载失败后的内置占位名，通常由 CDN 超时引起。

- **点播搜不到**：先确认搜索页「搜源 N/M」是否在跑；部分源本身关闭了搜索（如虎牙系）。

- **旧版 FongMi 加载失败**：`MalformedJson column 11 = spider` 属旧版兼容问题，升级 FongMi 或改用 TVBox。

- **内容风险**：第三方采集源可能插广告、标题与内容不符，遇异常立即换源（见 §13）。



---



## 1. 项目是什么



### 1.1 定位



私人家庭电视盒子订阅源仓库。它不生产内容，只做四件事：



1. **聚合**：收集可用的影视采集站与公网直播线路。

2. **排序**：按实测可用性、板块完整度、响应速度排位，头部稳定、尾部兜底。

3. **验证**：HTTP 可达 → 真实播放 → 内容相符，三层分开验。

4. **交付**：生成 TVBox / FongMi 两套分离配置，提供可复制的固定地址。



### 1.2 目标与非目标



**目标**：电视端能加载、能搜索、能出画面；地址长期稳定；坏源可回滚；任何一端接手都能复现判断。



**刻意不做**：



- 不做定时自动巡检（用户明确要求按需手动）。

- 不自动无人审核地改正式配置（历史上自动聚合产生过假搜索、标题党）。

- 不给公网物理无源的频道强行补线（会造成「频道名与内容不符」）。

- 不追求源数量最多，追求头部可靠 + 尾部可兜底。



### 1.3 维护方式



云端 WorkBuddy（云电脑）、本地端 WorkBuddy（小区宽带电脑）、家庭端/电视实测，三端接力。**执行端由用户在对话中直接指定**；不设固定排班、不设认领协议、不设定时任务。`PROJECT_HANDOFF.md` 是综合事实源，`config/current.json` 是版本唯一事实源。



---



## 2. 当前正式版本



### 2.1 版本与规模



| 项 | 当前值 | 说明 |

|---|---|---|

| 点播 | **v41** | 57 站 / 72 解析（巨量改 type=3、剔 101 源） |

| 直播 TVBox | **v32** | 指向合并层 v27 txt |

| 直播 FongMi | **v32** | 指向合并层 v27 m3u |

| 合并层 | **v27** | 258 频道 / 1137 线路 |

| 仓库 HEAD | `69bacf7` | 2026-12-11 |



**v40 及更早全部作废**，仅 `vod_*_v40.json`（158 站）、`vod_*_v39.json`、`*_live_v30.json` 保留为回滚锚点，禁止再作为正式地址发布。当前唯一正式版本为点播 v41 / 直播 v32 / 合并层 v27。



### 2.2 版本链（理解为什么改）



**点播**：



```text

v19(744) → v21(751) → v22(493,隔离242坏源) → v23(489,剔假搜索)

→ v24(488,剔猫眼P0) → v25(猫眼降权回归) → v26(门户源提权)

→ v27(优酷补位+引擎本地化+icon) → v28(emoji分区统一)

→ v29(排序误判,作废) → v30(门户最终排序) → v31(优酷换m3u8源)

→ v32(删优酷门户源,488) → v33…v39 → v40(158站) → v41(57站,巨量type3+剔101源) ← 当前

```



**直播**：



```text

v11 → v12 → v13(五层容灾) → v14(修复裸m3u/超时)

→ v16(txt化) → v17(三级合并,837线路) → v18(清广告/重复,752)

→ v19(删65死频道,306频道/644线路) → v20(TVBox)/v17(FongMi) → … → v27(258频道/1137线路) → v32(TVBox+FongMi) ← 当前

```



### 2.3 关键变更原因



- **v22**：初判 324/362 个 csp 源缺类，用完整 `vox.jar`（1.9MB/312 类）校正后，17 个误杀救回，最终确认 242 个唯一 api / 258 个站点为坏源，隔离而非硬删。

- **v23**：建安、最大资源站、最大资源确认「wd 被忽略、返回全站」；茅台资源为接口禁搜（code 1002）；AI 漫剧搜索正常，属误判保留。

- **v24 / v25**：猫眼资源真机播放涉黄，P0 剔除；用户多轮未复现后，降权到尾部保留，记录不删。

- **v31 / v32**：优酷官源标题党、跳广告页，换 m3u8 直链源；随后发现其分类名与源站 `type_name` 不一致、板块全空，v32 删除。

- **v40 / v41**：v40 剔实证死源至 158 站、修单文件内嵌直播为 v27；v41 把巨量从 type=1 改为 type=3 JS 源（五项 TVBox 实机通过）、修复 30 个缺依赖引擎、剔除 101 个 TVBox 实机无内容源，158→57 站。逐源依据见 `reports/v41_drop_list.json`、`reports/maoTV_v41源清单_20261211.md`。

- **v19 直播**：65 个频道全部无可达线路（付费境外台、CCTV 付费数字、单源失败地方台），无优质可顶，全删；死线沉底保留备用。



---



## 3. 仓库结构



| 目录/文件 | 作用 |

|---|---|

| `output/` | 正式配置与回滚锚点：`vod_{fongmi,tvbox}_vN.json`、`fongmi_live_vN.json`、`tvbox_live_vN.json` |

| `live/` | 直播合并层：`iptv_merged_vN.txt`（TVBox）、`.m3u`（FongMi） |

| `drpy/` | drpy2 自建源（B站/虎牙/KPL/红果/网飞猫等）与引擎 |

| `vodlib/` | csp 蜘蛛 jar 库与站点依赖；`external/` 为本地化脚本 |

| `tools/` | 巡检、门禁、发布、实机测试、生成脚本 |

| `config/` | `current.json`（版本源）、`probe.json`（测活参数）、`blocklist.json`、`pic_hosts.json` 等 |

| `reports/` | 实测报告、逐线路探测、隔离清单、真机验收 |

| `archive/docs-history/` | 历史文档，只进不出，不得作正式地址 |

| `wallpapers_new/` | 9 张 1080p 渐变壁纸，配置引用，勿删 |

| `HANDOFF_LEARNINGS.md` | 36 条经验库（LRN 编号） |



---



## 4. 核心规则（维护者必读）



### 4.1 十三条铁律



| # | 规则 |

|---|---|

| 1 | 豆瓣永远 `sites[0]`、360 永远 `sites[1]`；其余按权重排序，门户型源优先 `sites[2..6]` |

| 2 | 地址一律以 `config/current.json.addresses` 为准。历史规则是点播不带 `@main`、直播带 `@main`；自 v40 起正式地址统一走 gh-proxy raw 前缀（直播也不再带 `@main`、不经 jsDelivr）；文件名末尾 N 递增；平台 ext 钉版不得改回 `@main` |

| 3 | HTTP 200 ≠ 可播 ≠ 内容合规；type3（drpy）必须真机验证 |

| 4 | drpy 钩子四禁：注释 `var rule`、钩子 `var d` 撞引擎 `let d`、缺 `detailUrl`、常量未挂 `globalThis`；模板正则双写反斜杠；推前过 `smoke_drpy.mjs` |

| 5 | 升版流程：候选 → 实测 → 发布 → 文档回写 → 主动输出新地址 → 旧地址作废 |

| 6 | `archive/` 只进不出；PAT 不入库；测活并发 ≤8 |

| 7 | 列表字段必须 `url/title/img/desc`；`vod_*` 只用于二级 `VOD={...}` |

| 8 | 点播源调整后同步检查/补齐 icon，保持图标一致性 |

| 9 | TVBox 直播多线路必须 txt；m3u 仅 FongMi 用 |

| 10 | 推送后必须 purge + 复测 200 + 内容体检，绝不「发版即收工」 |

| 11 | CMS 源 `categories` 必须与源站 `ac=list` 的 `type_name` 完全一致 |

| 12 | 多端交接先校验基线：最新实测端文档 + md5 + 数据落地本地 + 真机优先 |

| 13 | 高并发一律 ≤8；真机 GUI 报告优先于无头 HTTP 报告 |



### 4.2 点播排序



- 固定头：豆瓣 `[0]`、360 `[1]`。

- 门户区 `[2..6]`：北漂、腾讯视频、芒果TV、爱奇艺、云朵。判据是板块分类齐全、板块有内容、响应快。

- 平台自建源紧随其后：CNFLIX、B站点播、虎牙点播、KPL、快车、B站直播，按实测响应排。

- 采集源按多轮实测综合分排序；单次失败只做保守微降，不因一次采样判死。

- 尾部：猫眼降权保留、虎牙系关搜索；有声小说置底。

- emoji 分区：🔍豆瓣 / 🏆360 与平台 / 🌀门户与 drpy / ⚡采集 / 📦jar；同区不夹杂。



### 4.3 地址与版本命名



- 点播：`vod_fongmi_vN.json` / `vod_tvbox_vN.json`，只递增 N；当前正式地址走 gh-proxy 前缀、无 `@main`。

- 直播：`fongmi_live_vN.json` / `tvbox_live_vN.json`；历史用 `@main`，v40 起统一 gh-proxy raw 前缀、不带 `@main`，以 `config/current.json.addresses` 为准。

- 合并层：`live/iptv_merged_vN.txt` / `.m3u`，版本号可与直播配置不同。

- 订阅页：`maoTV订阅地址_V{N}_{时间戳}.md/.html`，HTML 带一键复制；「最新版」命名已废弃。

- 小调整（如 emoji）可同名覆盖 + purge，不升版；结构性变更必须升版。

- 升版第一个改 `config/current.json`，再改门禁、文档、订阅页。



---



## 5. 点播与直播的实现



### 5.1 点播



- `sites` 是站点数组，`type=1` 为 CMS 采集，`type=3` 为 drpy/js 源，`type=4` 为 csp/jar 源。

- `parses` 为解析源，当前 72 个。

- 列表返回字段固定 `url/title/img/desc`；二级播放用 `VOD={...}`。

- drpy 源必须用真实 `drpy2.min.js` 引擎测试，禁止假 harness。



### 5.2 直播



- 三级来源：精选实测线路 → Raw 源站 → Guovin 聚合源；同频道多行 URL 即多线路。

- TVBox 的 `lives` 必须 `proxy://do=live&type=txt&ext=<url>` 包装；裸 m3u 直链不解析。

- ext 文件响应必须 <5s；raw.githubusercontent 常见 0.9~2.4s，jsDelivr 会抖动到 4~19.9s。

- 超时后 TVBox 自动回退下一层，用户看到的「分组回退」即此。

- FongMi 可直接吃 m3u；TVBox 必须 txt。



### 5.3 双端差异



| 维度 | FongMi | TVBox |

|---|---|---|

| 点播 | `vod_fongmi_vN.json` | `vod_tvbox_vN.json` |

| 直播 | `fongmi_live_vN.json` → m3u | `tvbox_live_vN.json` → txt |

| 多线路 | m3u 同名多行可合并 | 必须 txt 同名多行 |

| 地址 | gh-proxy raw（不带 `@main`） | gh-proxy raw（不带 `@main`） |



---



## 6. 发版 SOP



1. **改配置**：先出候选，不动正式版。

2. **过门禁**：

   - drpy → `node tools/smoke_drpy.mjs`（真实引擎）

   - CMS 分类 → `python tools/check_cms_categories.py`

   - csp 类名 → `python tools/check_csp_classes.py`

   - 合规 → `python tools/check_blocklist.py`

3. **定版**：更新 `config/current.json`，生成 `v(N+1)` 双端文件。

4. **推送**：只推必要文件；PAT 不入库。

5. **purge**：对 4 个正式地址执行 jsDelivr purge，确认 CF + FY 均 finished。

6. **复测**：4 地址 HTTP 200；点播查站点数/解析数/豆瓣[0]/360[1]；直播查频道数/线路数。

7. **出地址文件**：MD + HTML 同步，HTML 带一键复制。

8. **回写文档**：`PROJECT_HANDOFF.md`、`TASK_BOARD.md`、`HANDOFF_LEARNINGS.md`、订阅页。

9. **主动报地址**：不等用户来问；点播报新 vN，直播列全 4 个。



**发版检查清单**：



- [ ] 豆瓣 `[0]` / 360 `[1]` 未动

- [ ] 地址以 `config/current.json.addresses` 为准（当前 gh-proxy 前缀，不带 `@main`）

- [ ] 只发正式版号，无 `_test`

- [ ] purge 完成，4 地址 200

- [ ] 内容体检通过

- [ ] `config/current.json` 已更新

- [ ] 三份文档已回写

- [ ] 地址文件 MD + HTML 已出

- [ ] PAT 未入库



---



## 7. 实机测试方法



### 7.1 环境



雷电模拟器 9（v9.0.24.2），路径 `D:\Program Files\LDPlayer9`，Android 9，1280×720，设备 `emulator-5554`。TVBox 包名 `com.github.tvbox.osc.jun`；FongMi 包名 `com.fongmi.android.tv`。



### 7.2 adb 保活



本环境会在工具调用间隙清理后台进程，`adb start-server` 起的 daemon 会被杀。必须用 Python 子进程保活：



```python

ADB = r"D:\Program Files\LDPlayer9\adb.exe"

srv = subprocess.Popen([ADB, 'server'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)

time.sleep(1.5)

def adb(args, t=30):

    p = subprocess.run([ADB, '-s', 'emulator-5554'] + args, capture_output=True, timeout=t)

    return p.stdout.decode('utf-8', 'replace').strip()

# 同一进程内跑完所有命令

srv.terminate()

```



工具：`tools/real_device_verify.py`。不要在 Git Bash 直接调 adb。



### 7.3 截图与出流判据



```text

adb shell screencap -p /sdcard/x.png

adb pull /sdcard/x.png ./x.png

```



连拍 3 张、间隔 3 秒，PIL/numpy 求帧差；`>2.0` 判画面在动。帧差只能证明在动，必须再抽验台标/内容。测试前先防熄屏：`screen_off_timeout=7200000` + `svc power stayon true`。



### 7.4 TVBox 配置切换



- `do=liveApi&url=<直播配置>` 可靠落盘。

- 点播用 UI 空框输入；`do=api` 常返 ok 但不落盘。

- 版本铁证：搜索页「搜源 N/M」计数。

- 配置混乱时 `pm clear` 恢复出厂，再重配。



### 7.5 直播验证



- 换台：DPAD_UP/DOWN；换线路：DPAD_LEFT/RIGHT；CHANNEL_UP/DOWN 无效。

- 多线路是否生效看 OSD「线路 1/N」。

- 出现「CCTV 高清 源 1/1」是 ext 解析失败占位，不是频道。



### 7.6 结论优先级



真机 GUI 报告 > 内容级探测 > 无头 HTTP 报告。冲突时以真机为准，并保留冲突记录。



---



## 8. 经验与坑（Top 摘要）



### 8.1 致命 12 坑



| 坑 | 后果 | 正解 |

|---|---|---|

| 读错交接依据 | 源头错，全白做 | 多份文档按时间排序，以最新实测收口为准 |

| 实测数据是 LFS 空指针 | 每次重拉、让用户重测 | 数据 json/md 入库并禁用 LFS |

| 发版即收工不 purge | 用户 8 分钟后 404 | 推送 → purge → 复测 200 → 体检 |

| 发 `_test` 或带 `@main` 的点播地址 | 用户拒绝 | 只发正式版号，地址只从文件出 |

| `@main` 缓存旧文件 | 六站「全空」假象 | 点播不带 `@main`，文件名递增 |

| 假 harness 测 drpy | 真机全部加载失败 | 真实 `drpy2.min.js` |

| 无头判 PASS、真机涉黄 | 合规事故 | 真机优先；HTTP 200 ≠ 内容合规 |

| csp 类名误判 | 好源被当坏源 | 完整 vox.jar 校正，隔离不硬删 |

| 高并发测活 | 0.4% 可用率假象 | 并发 ≤8 |

| CMS 分类名不匹配 | 板块全空 | 逐字对齐源站 `type_name` |

| 门禁版本停留在旧版 | 门禁形同虚设 | 从 `config/current.json` 读版本 |

| jsDelivr 50MB 限制 | 文档偶发 403 | 订阅 JSON 正常；大文件清仓 |



### 8.2 实机 10 坑



adb daemon 被杀 / screencap 直出被 CRLF 污染 / 熄屏致帧差全 0 / 只信帧差不验内容 / 遥控端口误用 9979 / `do=api` 不落盘 / 旧文本清不空 / 视觉坐标未 ×1.15 / 弹窗超时误触 / 用 CHANNEL 键换台。



### 8.3 36 条经验



完整清单见 [`HANDOFF_LEARNINGS.md`](HANDOFF_LEARNINGS.md)；按主题重排的版本见 [`项目全量总结与交接指南_20261204.md`](项目全量总结与交接指南_20261204.md) 第 8 节。



三条总规律：



1. 静态检查通过 ≠ 真机可用；HTTP 200 ≠ 可播 ≠ 内容合规。

2. 所有「看起来好了」的结论都要有可复现证据。

3. 文档漂移比代码 bug 更贵，版本单一事实源是治本手段。



---



## 9. 自动化现状（重要）



线上 3 个 GitHub Actions **当前全部失效**：



| 工作流 | 问题 |

|---|---|

| `quality-gate.yml` | 已改读 `config/current.json`（不再硬编码旧版本）；关键门禁已去 `continue-on-error` 转真拦截，仅 1 处纯报告步骤保留容错 |

| `update_vod.yml` | 引用 `auto_sync.py`、`vod/merge_vod.py`、`vod/vod_rank.py`，本地无这些脚本；每 4 小时自动 push 无人审核结果 |

| `update.yml` | 在 jsDelivr 上是 145B 的 Git LFS 指针，工作流本体未入库 |



已做补救：新增 `config/current.json` 作为版本唯一事实源；`guard_publish.py` 改按内容特征识别；新增 `check_cms_categories.py`；`quality-gate.yml` 已对齐版本引用与 CMS 检查。**update 系列是否停用，仍待用户决定。**



自动化原则：只做观察与告警，不自动改正式配置；所有脚本从 `config/current.json` 读版本；测活参数从 `config/probe.json` 读；并发 ≤8 写进代码。



---



## 10. 已知问题



| # | 问题 | 现状 |

|---|---|---|

| 1 | 猫眼资源内容污染 | 真机实锤涉黄 P0；v24 剔除、v25 降权尾部保留；遇不符立即换源 |

| 2 | 魔都等源赌博广告水印 | P1，采集源通病，配置层无法根除 |

| 3 | 242 个坏源（258 站点） | v22 隔离，`reports/quarantine_20261202.json` 可回滚 |

| 4 | 65 个死频道 | v19 已删，公网物理无源 |

| 5 | 9 组跨频道共用 URL | 待用户手机端复核，未擅自删 |

| 6 | jsDelivr 50MB 限制 | 大仓库偶发 403，订阅 JSON 正常 |

| 7 | 旧版 FongMi 加载 v23+ 失败 | `MalformedJson column 11 = spider`，需升级 |

| 8 | GitHub Actions 失效 | 见 §9；update 系列待定 |

| 9 | 网飞猫搜索 0 结果 | 当前 v41 已无此源；若重启，优先家庭网络复测 |

| 10 | 红果个别影片黑屏 | `vodcnd*.tix8opu.cn` 无 DNS，源站问题 |

| 11 | EPG 单点 | 仅判可达，无备源 |

| 12 | CCTV-5 / 缺口卫视 | HTTP 直链死路，需组播/UDPROXY |

| 13 | v41 尚待真机 GUI 验收 | 巨量 type=3 已五项 TVBox 实机通过；其余以 CDN 200 + 内容体检为主，接手按真机规范补验 |



---



## 11. 下一步路线



### P0



1. **v41 / v32 真机 GUI 验收**：57 站点播加载、搜索计数、门户板块、巨量 type=3 起播、直播 v27 多线路与首切；7 个保留观察源多轮真机确认。

2. **修复 GitHub Actions**：`quality-gate.yml` 读 `config/current.json` 并转真拦截；`update_*` 改手动触发或停用（待用户确认）。

3. **内容级门禁固化**：mp4 伪装直播、板块空、平台源跳广告页，写成断言。



### P1



4. 9 组跨频道 URL 复核。

5. 644 条线路逐条探活。

6. 多关键词 × 多轮复测（2/3 判据）。

7. FongMi 最低版本确认与兼容配置。

8. 猫眼内容污染监控。



### P2



9. EPG 主备与降级。

10. CCTV-5 / 缺口卫视组播调研。

11. 版本快照与一键回滚。

12. Guovin 源每周同步。

13. 仓库瘦身，规避 jsDelivr 50MB。

14. type1 CMS 主力源 drpy 化。

15. 搜索聚合去重。

16. 健康看板接 Pages。



**刻意不做**：定时巡检、给物理无源频道强行补线、无人审核自动改正式配置。



---



## 12. 文档索引



| 想了解什么 | 读哪个文件 |

|---|---|

| 项目全貌 / 铁律 / 路线图 | 本文件 + `项目全景交接档案_MASTER_HANDOFF.md` + `PROJECT_HANDOFF.md` |

| 当前版本路径 | `config/current.json` |

| 全量总结与接手 SOP | `项目全量总结与交接指南_20261204.md` |

| 版本流水账 | `TASK_BOARD.md` |

| 36 条经验原文 | `HANDOFF_LEARNINGS.md` |

| 12-04 v32 发版细节 | `交接报告_12月4日_v32收口总结.md` |

| 12-11 v41 变更与源清单 | `reports/maoTV_v41变更清单_20261211.md` + `reports/maoTV_v41源清单_20261211.md` |

| 多端交接踩坑清单 | `交接流程改进_多端踩坑与检查清单_20261204.md` |

| 工具链 / 自动化分析 | `仓库资源与自动化深度分析_20261204.md` |

| 实机测试方法 | `reports/实机测试方法与总结_20261203.md` |

| 真机 P0 事故 | `reports/真机验收报告_20261203.md` |

| TVBox 播放验收 | `reports/TVBox真机播放验收报告_v23v13_20261203.md` |

| 全量实测与排位 | `reports/全量实测与排位评估报告_20261203.md` |

| 直播逐线路探测 | `reports/local_test/live_probe_v17.json` |

| 坏源隔离清单 | `reports/quarantine_20261202.json` |

| 直播死源清单 | `reports/直播死源清理清单_v19_20261204.json` |

| 订阅地址页 | 资料库 `maoTV_发版文件_V41_20261211.md`（当前唯一有效）；`maoTV订阅地址_V32_20261204.md/.html` 已作废 |



---



## 13. 合规与免责声明



- 本项目仅做公开网络资源的聚合与格式转换，**不存储、不制作、不分发任何音视频内容**。

- 所有点播/直播源均由第三方提供，可用性、稳定性、合法性由源站负责；本项目不保证持续可用。

- 第三方采集源可能存在广告注入、标题与内容不符、版权争议等情况；请自行评估风险，发现异常立即换源。

- 请勿将本项目用于商业传播或任何违反当地法律法规的用途。

- 如权利人认为某源侵权，可通过仓库 Issue 反馈，核实后移除。



---



## 14. 更新记录



- **2026-12-13 23:22**：修复 P0/P1 文档滞后——四个正式地址由 v32 死链更新为 v41/v32 gh-proxy 地址；版本头对齐 v41/57 站；补全 §2 当前版本表、铁律 2 地址口径、v41 源清单与 TASK_BOARD 记录；PR #3 已于 2026-12-13 加说明评论后关闭（未合并，因基于过时 v39、与 main 冲突且含正式配置改动）；后续如需工具类修复，另开以 v41 为基线的新 PR。

- **2026-12-04 09:15**：README 重写为当前版本的项目说明书与操作指导。同步 v32 / v20 / v17 状态、13 条铁律、发版 SOP、实机方法、已知问题与路线图；修正旧 README 中「每小时自动更新」「地址不带版本号」等过期表述。

- **2026-12-04 08:30**：云端生成 `项目全景交接档案_MASTER_HANDOFF.md`。

- **2026-12-04 01:20**：v32 / v20 / v17 正式发布，删优酷门户源、清 65 死频道。



---



> 维护提醒：改版本先改 `config/current.json`；发版必须 purge + 复测；地址只从 MD/HTML 文件出；PAT 不入库。

