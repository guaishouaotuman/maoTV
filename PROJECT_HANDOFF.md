# maoTV 项目交接手册（PROJECT HANDOFF · 唯一事实源）

> **本文件是 maoTV 项目的唯一事实源（Single Source of Truth）**，优先级高于任何一端 WorkBuddy 的本地记忆、历史会话或口头约定。
> 任何智能体（云电脑 / 本地电脑 / 其他）在接手本项目任何优化前，**必须先完整读完本文件**；完成优化后，**必须把关键信息回写到本文件并推送到仓库**。
> 最近更新：2026-11-30 09:35（本地端：协同机制简化为按对话指令执行，并补入直播快照漂移核对结果，见第 1/2.1/11 节）· 线上手工配置最新 commit：`e46059d2`；直播文件已被自动提交改写，详见第 2.1 节
> 元信息说明：提交 SHA 由内容决定，文件无法写入自身 SHA；本文件不再记录“当前内容 commit”，只记录线上配置 commit 与本次接手核对时间。

---

## 0. 给接手智能体的第一句话

这是一个**电视盒子/影视 App 的订阅源配置维护项目**。用户在电视端（FongMi 影视 / TVBox）用订阅地址加载直播和点播源。你的任务是持续优化这两份配置（去重、排序、过滤、补全），并保证线上地址始终可用。
**动手前先读第 1 节定律、第 3 节地址、第 5 节规则、第 10 节陷阱——这几节踩坑最多。**

---

## 1. 第一定律：双端协同定律（项目最高约定）

> **定律内容**：maoTV 项目由**云电脑 WorkBuddy** 与**本地电脑 WorkBuddy** 共同、平等地维护与优化。任一端产出的任何优化，都必须把"结论 + 方法 + 线上状态"回写到仓库内的本文件（`PROJECT_HANDOFF.md`）及经验库；另一端每次接手，必须先完整读取本文件再动手。本文件是唯一事实源，高于任何一端的本地记忆、缓存或历史会话。

**协同方式的最终约定（用户 2026-11-30 09:31 明确）**：协同机制不采用固定排班、不依赖看板 `runner` 字段或租约认领流程。**用户在对话中直接下达指令，收到指令的一端立即执行**。本地端与云端端平等，均可随时接手；执行端完全由用户按实际情况临时决定。

由此派生的**五条守则**（违反任一即为不合格）：

1. **先读后动**：任何优化开始前，先读本文件全文（尤其第 3/5/10 节），确认当前 commit、当前版本、既定规则，不凭记忆。
2. **写完即回写**：优化完成后，依次更新 ①线上配置 ②本文件状态快照与规则变更 ③版本台账 ④HTML/MD 报告 ⑤经验库，缺一不可。
3. **双端可接续**：所有记录必须写到"另一端拿到就能独立继续"的粒度——写清做了什么、为什么、用什么方法、文件放哪、下一步是什么。禁止只写"已处理"。
4. **仓库为准**：本地工作区的副本可能与仓库不同步；以 GitHub 仓库 `guaishouaotuman/maoTV` 上的本文件为准，本地改动完成后必须推回仓库。
5. **凭证不入库**：本仓库是 **Public**，任何 PAT / Token / 密钥严禁写进本文件、脚本或提交。凭证由各端使用者本地安全配置（见第 9 节）。

---

## 2. 项目现状快照（截至 2026-11-30）

| 项目 | 当前值 |
|---|---|
| 仓库 | `guaishouaotuman/maoTV`（**Public**，default branch `main`） |
| 线上最新手工配置 commit | `e46059d2b71eed788147fb26e2dfe3559c010f50` |
| 直播文件最近自动更新 commit | `ffcbaf63d7a3f4d4f7d6fc6169793d6a69f13a92`（2026-11-29T19:24Z，iptv-bot） |
| 点播版本 | **v8**（777 点播源 / 72 解析源 / T1 梯队 31 个），raw 与 CDN 均已核实未变 |
| 直播版本 | m3u 全量合并版；手工配置 `e46059d2` 为 **691 频道 / 998 唯一线路 / 1812 行**（`wc -l` 口径），当前 raw 与 CDN 为 **689 频道 / 995 唯一线路 / 1808 行**；直播配置 JSON 仍为 v3 |
| 版本基准 | `9a576f92569ffa4ba109d0f3a63a310e971133c0`（1096 源，永久锁定，用于回滚） |
| 当前保留版本 | v8 / v7 / v6（`f48258f0` / `4f485f3e` / `7639a33d`） |
| 订阅头像 | WorkBuddy 绿色机器人 logo，SHA 锁定 `47eed314b7a7d40267d6d5813e81748beb25f92f` |
| 自动更新 | 直播 `update.yml` 每小时（北京时间每小时第 5 分钟）；点播 `update_vod.yml` 每 4 小时 |
| 协同状态 | 两端平等，无固定排班；用户在对话中指定执行端，收到指令的一端直接执行（见第 11 节） |
| 仓库写入凭证 | 用户已提供具备写入权限的 PAT，由各端在对话中安全传入，仅用于 Git Data API；严禁写入文件或提交 |

### 2.1 本地端接手核对记录（2026-11-30 09:35）

可验证事实（均以 raw.githubusercontent.com 与 cdn.jsdelivr.net 实时读取为准）：

- 点播 `vod_fongmi_v8.json` 与 `vod_tvbox_v8.json`：raw 与 CDN 均为 777 个 `sites`、72 个 `parses`，地址与版本号未变。
- 直播 `iptv2.m3u`：`e46059d2` 版本为 1812 行 / 691 个 `#EXTINF` / 998 条唯一线路；当前 `main` 与 CDN 均为 1808 行 / 689 个 `#EXTINF` / 995 条唯一线路。`iptv.m3u` 镜像同步为 689 频道，`htv.m3u` 为 1379 行 / 689 频道。行数按 `wc -l` 口径统计；旧快照的 1813 行来自把末尾换行后的空串也计入的切分方式。
- 差异出现在自动提交 `ffcbaf63`（2026-11-29T19:24Z）之后。当前文件中有两条上游 EXTINF 的 `tvg-name` 被畸形属性污染（形如 `like Gecko) Chrome/... group-title=General,Lotus TV (720p)`），导致频道名与分组解析异常；这与 `merge_iptv.py` 的 `parse_m3u()` 取第一个逗号作显示名、`clean_display()` 未清洗残留属性有关。
- 本次接手只改文档，未改动任何线上配置与脚本，未产生新版本，版本台账和 HTML/MD 地址报告无需变更。

待确认事项（建议，非已执行）：若用户要求恢复 `e46059d2` 的 691 频道质量，应按 SOP-B 同时硬化 `parse_m3u()` / `clean_display()` 并重生成静态产物，再 purge CDN 验证。该动作会改变线上配置，须由用户明确下达指令后执行。

---

## 3. 订阅地址（唯一有效 · 电视端填这些）

```
【FongMi 影视（推荐）】
直播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/fongmi_live_v3.json
点播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_fongmi_v8.json

【TVBox / TVBoxOSC 老盒子】
直播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/tvbox_live_v3.json
点播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_tvbox_v8.json
```

- **直播/点播必须分开填，不可混填**。FongMi 与 TVBox 的直播格式不同（前者 http m3u 直链、后者 proxy 经典格式），不可互换。
- 直播 m3u 底层文件：`output/iptv2.m3u`（主）+ `iptv.m3u`（镜像）+ `htv.m3u`（纯净版，每频道首线路）。直播 JSON 只引用这几条 m3u 线路。
- **地址格式铁律（用户明确要求）**：点播用文件名末尾版本号 `vod_fongmi_vN.json` / `vod_tvbox_vN.json`，**只递增末尾 N**，不加 `@SHA`、不加 `@tag`（`@v4` 段已废弃）。直播仍用 `@main`。换新文件名=新路径，可绕开 jsDelivr 顽固缓存。
- 旧地址全部作废：`_v7.json` 及更早、`@73be4835`、`@125bdf7`、`@8cf880a`、`@b82a225`、`*_vod.json` 等。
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
    ├── iptv2.m3u / iptv.m3u / htv.m3u   直播 m3u（我们推送的合并排序版）
    ├── fongmi_live_v3.json / tvbox_live_v3.json   直播配置
    ├── vod_fongmi_v8.json / vod_tvbox_v8.json     点播配置（当前有效）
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
- 直播 8 个分组顺序（固定）：`央视 → 卫视 → 地方 → 港澳台 → 新闻 → 少儿 → 影视 → 国际`（**国际永远后置**）。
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
- **一台一频道多线路**：全 8 组同名频道归并为一台，多条线路挂同一 `#EXTINF`（App 端一台、可切源）。998 唯一线路零丢失。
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

## 11. 双端协同约定（云电脑 ↔ 本地电脑）

> **最终约定（用户 2026-11-30 09:31）**：协同机制保持简单。用户按实际情况在对话中给某一端下达指令，收到指令的一端直接执行。固定排班、`runner` 字段和租约认领协议全部取消。

### 11.1 唯一事实源仍是仓库
两端没有共享内存，仓库文档与线上文件是唯一的协同依据。
- 任一端动手前先读本文件第 2 节快照、`TASK_BOARD.md` 与仓库最新 commit。
- 任一端完成修改后必须回写文档与经验库并推仓库，另一端下次接手才能无缝继续。
- 版本号（vN）全局递增、两端共用序列，避免撞号。

### 11.2 执行端由对话指令决定
- 用户在对话中直接说“本地做”或“云端做”，收到指令的一端立即执行，不需要先改看板抢锁。
- `TASK_BOARD.md` 仅作进度与结论的记录表，不再承担派活或防冲突功能。
- 用户没有指定执行端时，收到任务的一端先确认，不要默认抢做。

### 11.3 同步与冲突处理
- **同步时机**：完成优化后先推仓库（本文件第 2 节 + 看板 + 状态 + 报告数据），再在本地工作区留副本。
- **冲突处理**：以仓库为准；本地与仓库不一致时，重新拉取仓库版本覆盖本地，再叠加新改动；推送前实时取 HEAD（第 8 节）防漂移。
- **任务交接**：若发现“上次优化未完成/状态不一致”，以第 2 节快照 + 仓库最新 commit 为准重新核对线上，不要假设。
- **经验沉淀**：每次新发现或新教训追加到 `HANDOFF_LEARNINGS.md` 并同步本地。

### 11.4 不启用定时触发
- 用户已明确不设定时任务。平时由本地端调测；用户需要或本地关机时，用户在对话中喊云端接手。
- 仓库自带的 GitHub Actions（`update.yml` / `update_vod.yml`）只跑确定性脚本（`merge_iptv.py` 等），不做需要智能判断的优化。
- 完整调用提示词见仓库根目录 `PROMPTS.md`。

### 11.5 仓库写入凭证
- 用户已在对话中提供具备写入权限的 PAT；各端仅在本次推送时通过环境变量传入 Git Data API。
- 凭证严禁写入任何文件、脚本、提交或本文档；不落在本地磁盘的明文配置项里。
- 若某端写入仍被连接器权限拦截，应告知用户由该端改用用户传入的凭证推送，不反复重试同一失败操作。

---

## 12. 接手检查清单（每次接手照做）

- [ ] 读完本文件，尤其第 1 定律、第 3 地址、第 5 规则、第 10 陷阱
- [ ] 确认当前线上 commit / 版本 / 源数与本文件第 2 节一致（不一致以线上为准并回写）
- [ ] 确认用户已在对话中下达指令，且明确是哪一端执行；未指定时先问用户
- [ ] 确认可访问仓库并具备写入权限（凭证仅在推送时使用，严禁入库）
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
| LRN-20251130-003 | 本地端已接手 + 上班本地/下班云端排班约定（已被 LRN-006 覆盖） |
| LRN-20251130-004 | 看板 + 租约认领 + runner 指派机制（已被 LRN-006 覆盖） |
| LRN-20251130-005 | 不启用定时触发，用户按需在对话中调用 |
| LRN-20251130-006 | 协同机制最终简化：执行端由对话指令决定，取消固定流程 |
| LRN-20251130-007 | 直播快照漂移核对：691→689 频道与畸形 EXTINF 定位 |

## 附录 B：版本沿革（简述）

- 基准 1096 源 → 精简/复核多轮 → v4 榜单骨架首屏优化 → v5 多榜综合 → v6 解析扩充 72 → v7 热门仓库补全 783（含 6 个成人源漏判）→ **v8 成人源清除 + 分类白名单，777 源（当前）**。
- 直播：v3 配置 → 央视重名合并（129→37 台）→ 全 8 组重名合并 + 感知排序（1048→691 台，当前）。

---

**文档维护者**：云电脑与本地电脑的 WorkBuddy 共同维护（见第 1 定律）。
**下次优化请从更新第 2 节状态快照开始。**
