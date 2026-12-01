# maoTV 平台源 v3 真机修复报告（2026-12-02）

## 一、本轮你反馈的问题

> 测试失败：点播源没有分组界面，且把原来的点播/直播源分组也搞没了，无法搜索任何内容；登录界面用搜索栏附 Cookie 在电视上很不方便。

这些现象我全部复现并定位到了**真正的根因**——不是模板/Cookie/接口的问题，而是三个 drpy2 真机加载级 bug。上一轮我用自己写的假测试环境（Node 直接执行脚本）验证"全通过"，但它绕过了真实引擎的加载逻辑，所以掩盖了这些 bug。本轮我改用**仓库里的真实 drpy2.min.js 引擎**跑测试，一次性定位并修复。

## 二、三个致命 bug 与修复（核心）

| # | 真机 bug | 后果 | 修复 |
|---|---|---|---|
| 1 | 文件头**注释里写了「var rule」**，出现在真正的 `var rule = {` 之前。引擎 `init` 用 `js.replace("var rule","rule")` 只替换第一处，命中注释 → 真规则保持 `var` 成为局部变量 → 引擎全局 `rule` 始终为空 | **所有源完全加载失败**：分组全没、推荐空、搜索空、直播分组也没——与你描述完全一致 | 注释改为「规则对象」，全 6 个源 |
| 2 | 勾子里用 `var d = []`，但引擎把勾子 `eval` 进含 `let d` 的函数体 → `Identifier 'd' has already been declared` | 推荐/一级/搜索全部 SyntaxError → **搜不到任何内容** | 勾子局部变量统一加 `v_` 前缀（`vd/vjo/vplay/...`） |
| 3 | 源缺 `detailUrl` 字段，点详情时引擎执行 `rule.detailUrl.replaceAll(...)` → `undefined.replaceAll` | **无法进入详情/播放** | 补齐 `detailUrl`（含 `fyid` 占位） |
| 4（附） | 二级勾子的 `input` 被引擎设成拼接后的 detailURL（含 bvid），不是纯 bvid；且勾子直接引用的顶层 `var` 常量（BL_API/HY_HOST 等）在 eval 作用域不可见 | 二级取不到播放地址 / 推荐报 `BL_API is not defined` | 从 URL 提取 bvid；所有顶层常量挂 `globalThis` |

**为什么上一轮"实测通过"却真机全崩**：假 harness 在干净作用域直接执行脚本，不走引擎的 `replace("var rule","rule")`、不会与引擎内部 `let d` 冲突、也不检查 `detailUrl`。本轮真实引擎测试环境已建好（`engine_harness.js`），所有结论均来自引擎自身的 `init/home/category/search/detail/play`。

## 三、登录界面改造（按你的意见）

你说得对——电视搜索栏粘贴一长串 Cookie 极不方便。已改为**参考热门 TVBox 源的标准做法**：

- **不再有"输入 Cookie"的交互**。原「Cookie配置中心」改成「🔐B站登录说明」——只是说明页，列出配置步骤。
- **主推：手机 App 环境变量**。在 FongMi/影视仓/TVBox 的变量配置里加 `bili_cookie = 你的完整Cookie`，源自动读取。B站点播源的 `blCookie()` 优先读 `getItem('bili_cookie')` → 兼容旧键 → 内置 buvid3 免登录兜底。**电视端零操作**。
- **网盘登录**：夸克/UC/阿里在 App「设置→网盘配置/扫码登录」完成（App 原生功能，非 drpy 源范围）。
- **不配置也能用**：免登录可搜索 + 720P 播放，Cookie 只用于解锁 1080P+/收藏。

## 四、修复后 6 站真机引擎实测结果

| 站点 | 分组 | 推荐 | 一级 | 搜索 | 播放 |
|---|---|---|---|---|---|
| 🔐B站登录说明 | — | 5 ✓ | 2 ✓ | — | 说明页 |
| 🎬B站视频·站内点播 | 8 ✓ | 20 ✓ | 20 ✓ | 20 ✓ | 720P 直链 ✓ |
| 🎬虎牙视频·站内点播 | 20 ✓ | 20 ✓ | 20 ✓ | 6 ✓ | 原画 1080×1920 ✓ |
| 🏆王者荣耀 KPL 赛事 | 6 ✓ | 20 ✓ | 6 ✓ | 26 ✓ | 虎牙原画+B站720P ✓ |
| 📺B站直播 v5 | 9 ✓ | — | 15 ✓（真实房间） | — | 直链编码 ✓ |
| 📺虎牙直播 v5 | 4 ✓ | — | 20 ✓（真实房间） | — | HTTPS 多线 ✓ |

## 五、测试地址（已推送并验证）

commit：`f437b8170794`

**推荐用 commit 锁定地址（无 CDN 缓存延迟，立即生效）：**
```
https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@f437b8170794/output/vod_platform_all_test.json
```

**raw 源站（永远指向最新）：**
```
https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/output/vod_platform_all_test.json
```

**@main 地址（jsdelivr 缓存可能延迟几分钟刷新到 v3）：**
```
https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/vod_platform_all_test.json
```

## 六、状态

- 线上正式配置**未动**（仍直播 v7 / 点播 v11），这是独立测试订阅。
- 6 个源脚本已覆盖推送到仓库 `drpy/` 目录，测试订阅已更新。
- 请重点验证：①点播源分组是否出现、②能否搜到内容、③能否进详情播放、④直播分组是否恢复。确认正常后再决定是否并入正式配置出新版。
