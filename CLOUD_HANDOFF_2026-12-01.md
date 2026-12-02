# 云端 → 本地端 工作交接（2026-12-01 早）

> **用途**：云端下班前把 maoTV 项目当前状态 + 本轮红果短剧改造全部结论交接给本地端。
> **本地端接手第一件事**：完整读 `PROJECT_HANDOFF.md`（唯一事实源）+ 本文件 + `TASK_BOARD.md`。
> **一句话现状（2026-12-02 版本对齐）**：线上真实配置为**直播 v11 / 点播 v19**（此前本文写 v7/v11 系快照滞后，已纠正）；本文件记录的红果改造/测试订阅均未改动正式配置。

---

## 1. 当前线上状态（本地端直接可用）

| 项目 | 版本 | 内容 |
|---|---|---|
| 点播 | **v19** | 744 源 / 72 解析；豆瓣 jar `sites[0]` 永久第一，金牌 drpy 后移属实测重排（用户 12-02 确认不回退） |
| 直播 | **v11** | 335 频道 / 1682 线路，9 组；v7 影视综艺重构 → v8~v11 补源清死链 |
| 订阅配置基线 commit | 点播 `610dd4be` / 直播 `2f883c62` | v19/v11 的实际配置内容（本轮**没有**改它） |
| 仓库 HEAD（当前） | `6f7bdc0b8acf` | 含平台源 v3 真机修复 + 6 站合并测试订阅 |

**当前唯一有效地址（照常给用户，未变）**：

```
FongMi 直播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/fongmi_live_v11.json
FongMi 点播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_fongmi_v19.json
TVBox  直播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/tvbox_live_v11.json
TVBox  点播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_tvbox_v19.json
```

---

## 2. 本轮完成的工作：红果短剧点播改造

用户给了两个海阔视界 v2 口令规则，要求「**优先自己改造，行不通多抓接口；两个小程序自行分辨参考价值**」。

### 2.1 两个规则的参考价值分辨（已下结论）

| 规则 | 数据源 | 结论 |
|---|---|---|
| **A「红果果短剧AI」** | `hongguoguo.tv`（第三方 MACCMS 短剧站） | ✅ **有参考价值，已改造**。首页/分类/搜索/详情全是标准 HTML + `var player_aaaa` JSON，纯 REST、无 hiker 专有依赖 |
| **B「红果短剧 v277」**（418KB） | 字节官方 `fqnovel` API | ❌ **无移植价值，未采用**。`FQ.audioPlay()` + 设备注册 + spade/argus 指纹签名 + gitee 外链 eval + registerkey 解密；且**作者真机都因版权/区域权限无法播放**，复刻拿不到可播直链 |

规则 B 的「多页面模块化 + 外链热更新」设计思路已记入经验库 LRN-004，但代码层不移植。

### 2.2 改造脚本（已推送仓库）

- 脚本：`drpy/hongguo_duanju.js`（本地 `/workspace/maoTV红果短剧改造/drpy_hongguo_duanju.js`）
- 报告：`drpy/HONGGUO_README.md`（本地同名目录 `红果短剧点播改造报告.md`）
- 按**金牌真机验证写法**二次修正后定稿，四个关键点：
  1. rule 加 `homeUrl/url/searchUrl` 模板，由引擎替换 `fypage/fyclass/**` 驱动翻页
  2. 列表 url 转**绝对 URL**
  3. `lazy` 返回**对象** `{jx:0, url:m3u8, parse:0}`（非字符串）——真机可播关键
  4. 修复模板字符串区内正则单反斜杠转义 bug（`\/` 会被吃掉一层 → 用 `\\/`）
- 端到端实测（Node 模拟 drpy 引擎 + 真实 curl，非纸面检查）：推荐 24 / 一级 24 / 搜索 17 / 二级取到 m3u8 / lazy 返回对象 ✅

### 2.3 多抓的接口（备选）

5 个苹果CMS源云端验证有效：360zy、hongniuzy2、maotaizy、zuidapi、jszyapi。后 4 个已在线上 v11；**真正新增候选只有 360zy**：

- `https://www.360zy.com/api.php/provide/vod/` — 7.6 万部，「爽文短剧」（id=46）**28291 部**
- jszyapi 有「AI漫剧」（id=54），也已在线上

### 2.4 测试订阅（已推送，给用户实测中）

- 仓库：`output/vod_test_hongguo.json`（本地同名目录副本）
- 地址：`https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_test_hongguo.json`（CDN + raw 均 HTTP 200 验证通过）
- 内容：基于 v11 完整骨架，**sites 只放 2 条**：
  - `drpy_js_hongguo_test` 🎬 红果短剧[改造测试]（drpy2，主角）
  - `test_360zy_duanju` 📺 360爽文短剧[对照]（诊断用）

---

## 3. 待本地端处理（按优先级）

| # | 事项 | 说明 |
|---|---|---|
| **P0** | **本地实测测试订阅** | 用户导入上面地址，测红果源能否列出首页/搜索/详情、能否播放 m3u8 |
| **P1** | **判读结果，决定 v12** | ①红果列表+播放都正常 → 直接并入出 v12；②列表正常但播不了 → 脚本对、只是 CDN 问题，用 360zy 兜底出 v12；③360zy 对照也播不了 → 用户本地网络/导入环境问题，先排查 |
| **P1** | **出 v12 后更新全套文档** | 按守则第 2 条：配置 → PROJECT_HANDOFF 第 2 节 → 版本台账 → HTML/MD 报告 → 经验库 → 推仓库 |
| **P2** | 网飞猫二次改造 `T-20251130-06` | 仍标「进行中」，测试配置 `drpy/test_wfm2.json` 待真机验证，本地端可一并确认 |

**关键判据**：视频 CDN 域名 `vodcnd*.tix8opu.cn` / `uvjtih.cn` 在 8.8.8.8 / 223.5.5.5 / 114 **全部无 A 记录**（源站 CDN 问题，非云端境外问题）。云端无法判定，必须本地网络实测。

---

## 4. 本轮仓库 commit 清单

| commit | 内容 |
|---|---|
| `94101d27e359` | 增量源调研（版权综艺直播抓不到 / ottiptv 作者源 / 360zy 点播接口）+ LRN-003 |
| `df48847bb242` | 红果自改造首提：脚本 + 报告 + 经验 LRN-004 + 看板 |
| `c64b0a731e9e` | 脚本按金牌真机写法二次修正 + 正则转义修复 |
| `2d3b1541e262` | 看板补记修正 |
| `957c9b257780` | 红果测试订阅 `output/vod_test_hongguo.json` |

> PAT 由用户提供，全程仅经环境变量使用，未写入任何文件/提交。

---

## 5. 交接确认清单（本地端逐项打勾）

- [ ] 已读 `PROJECT_HANDOFF.md` 全文 + 本文件 + `TASK_BOARD.md`
- [x] 已确认线上配置是 v19/v11（2026-12-02 对齐），未被本轮改动
- [ ] 已拿到红果测试订阅地址并导入真机
- [ ] 已按 2.4 判据得出实测结论
- [ ] 已决定 v12 方案（并入 / 360zy 兜底 / 暂缓）并完成回写与推送
- [ ] 完成后已主动给用户输出新版地址
