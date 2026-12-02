# maoTV 点播 15 个"有分类无内容"源调研报告

- 调研日期：2026-12-01
- 配置文件：`maotv_repo/output/vod_fongmi_v14.json`（758 源，按 key 精确匹配 15/15 命中）
- 验证环境：Windows 11 / Git Bash；curl 7.x；Node v22.22.2；本机出口 IP（非中国大陆家宽）
- 验证方法：
  1. 从 v14 配置读取 15 个源的 `api` / `ext` 完整字段；
  2. 用 curl 实际下载全部 15 个 ext 脚本（14 个一次成功，`dr_百忙无果` 首次超时后重试成功）；
  3. 解析每个脚本的 `class_name` / `class_url` / `url` / `filter_url` / `一级` 钩子，还原一级分类页真实请求；
  4. 对每个源的一级分类页发起 curl 实测，记录 HTTP 码、响应体、是否含视频；
  5. 对接口本身正常的源，用 Node 复刻 drpy2 钩子执行机制（注入真实响应）验证脚本逻辑是否报错；
  6. 对可修复源，实测修复后的请求能否返回视频列表。

> **事实 / 推测约定**：文中"【实测】"为 curl 或脚本执行的直接输出；"【推测】"为基于现象的推断，未获实机确认。本机无法访问 ≠ 源站在全球范围关站，报告对此作了区分。

---

## 一、总览

| # | key | 名称 | 根因（主） | 可修复 | 本机实测结论 |
|---|---|---|---|---|---|
| 1 | `js_B站精简` | ⚡ 哔哩 精简 | B站 412 安全风控 + 脚本内 Cookie 过期 | **部分可修** | 同一 URL 8 次请求 6 次返回 JSON(有视频)、2 次返回 412 HTML；脚本 Cookie 中 SESSDATA 有效期至 2023-09-29 |
| 2 | `csp_XYQBiu_斗鱼` | ⚡ 斗鱼 直播 | `class_url` 用一级短名，接口只认二级 cateId | **可修复（已验证）** | `type=yl` → `{"code":2,"data":"分类信息不存在"}`；`type=yqk` → 8 条直播间 |
| 3 | `酷奇js` | ⚡ 酷奇 MV | 源站关站，域名挂牌出售 | 不可修复 | `www.kuqimv.com` 返回 "[kuqimv.com] is for sale / 域名正在出售中" |
| 4 | `dr_百忙无果` | ⚡ 百忙 无果 | 接口与脚本均正常，本机未能复现 | 未复现（无需改） | 芒果TV API 7/7 分类均返回 80 条，`title/img/updateInfo/playPartId` 字段齐全 |
| 5 | `drpy_js_斗鱼直播` | ⚡ 斗鱼直播 | 同 #2（外加 voice 默认 cateId 失效） | **可修复（已验证）** | 同 #2；`type=yyzs` 失效，候选 `ylkh` 返回 8 条 |
| 6 | `爱看影视` | ⚡ 爱看 蓝光 | 站点不可达 / 拒绝访问 | 不可修复 | `aikanys.vip` HTTPS 超时(000)、HTTP 403；`/map/`、`/index.php/api/vod` 均 404 |
| 7 | `js_亲子` | ⚡ 亲子教育 | 站点不可达 | 不可修复 | `www.boosj.com` 分类页/首页均超时或 502 "upstream connect failed" |
| 8 | `dr_奇珍异兽` | ⚡ 奇珍 异兽 | 接口与脚本均正常，本机未能复现 | 未复现（无需改） | 爱奇艺 API 7/7 分类返回 48/6 条；执行脚本 `一级` 钩子得到 48 条 VOD |
| 9 | `稀饭动漫` | ⚡ 稀饭 动漫 | 站点改版，旧 CMS API 消失 | 不可修复 | `dm.xifanacg.com` 302 到 `next.xifanacg.com`（Next.js SPA）；POST 旧 API 返回 `Method Not Allowed` |
| 10 | `云播影视` | ⚡ 云播 影视 | 源站关站（DNS 无记录） | 不可修复 | `www.tvyb03.com` DNS 解析失败；HTTP 502 "请求的名称有效，但是找不到请求的类型的数据" |
| 11 | `js_czsapp` | ⚡ 厂长 Js | 发布页跳到新站，新站改版为 SPA，原选择器失效 | 不可修复 | hostJs 解析到 `www.4kcz.com`；页面 200 但 `.bt_img`/`.dytit` 选择器命中 0 |
| 12 | `dr_腾云驾雾` | ⚡ 腾云 驾雾 | 腾讯视频旧接口下线 | 不可修复 | `v.qq.com/x/bu/pagesheet/list` 跳转 404 页"那条视频不见了"；详情页选择器 `.list_item` 命中 0 |
| 13 | `js_骚火电影` | ⚡ 骚火 影视 | 站点不可达 + 分类 URL 配置缺失 | 不可修复 | `shapp.us` 超时/502、`saohuo.vip` 522；且 `class_name` 6 个但 `class_url` 仅 3 个 |
| 14 | `dr_荐片` | ⚡ 荐片 Js | 官方 API 端点下线（全 404） | 不可修复 | `api2.rinhome.com/api/crumb/list`、`/api/tag/hand`、`/api/node/detail` 全返回 nginx 404 |
| 15 | `js_555` | ⚡ 三五 影视 | hostJs 提取目标变为下载页，API 路径全 404 | 不可修复 | hostJs `.row:eq(2) a href` → `5kan1.com/d1/`；`555yy5.com/zj555.vip/ju555.org` 的 `/api.php/app/...` 全 404 |

**统计**：可修复 2 个（已实测验证）；部分可修复 1 个；未复现 2 个；不可修复 10 个。
**根因分布**：分类 ID/参数失效 2；风控/凭据 1；关站/域名出售 2；站点不可达/拒绝 3；站点改版 3；官方接口下线 2；接口正常未复现 2。

---

## 二、逐源详细分析

### 1. `js_B站精简` — ⚡ 哔哩 精简

**配置**
- `api`: `https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/vodlib/libs/js/drpy2.min.js`
- `ext`: `https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/vodlib/libs/js/B%E7%AB%99%E7%B2%BE%E7%AE%80.js`（脚本 64,628 B，本地已下载）
- 脚本 `title=我的哔哩`，`host=https://api.bilibili.com`

**接口实现**
- 分类：`class_name` 31 个（经典无损音乐合集/帕梅拉/…），`class_url` 31 个同名关键词；通过 `filter_url: &keyword={{fl.tid}}&page=fypage&duration={{fl.duration}}&order={{fl.order}}` 把分类名当搜索词。
- 列表：`一级:'js:...'`，请求 `https://api.bilibili.com/x/web-interface/search/type?search_type=video&keyword=…&page=1&duration=&order=0`，`JSON.parse(html).data.result` → `VODS`。
- 请求头写死：`Cookie: SESSDATA=7624af93%2C1696008331%2C…; bili_jct=…`；`预处理` 钩子支持 Cookie 为 URL 时动态 fetch。

**实测证据**
- 【实测】请求上述 URL：返回 HTML 错误页，正文含 `错误：412`、`由于触发哔哩哔哩安全风控策略，该次访问请求被拒绝`。（保存于 `probes/01_bili_search.txt`）
- 【实测】同一 URL 连续 8 次：6 次 JSON（含 `data.result` 视频）、2 次 412 HTML；去掉 Cookie 后 8 次中仅 2 次 JSON、6 次 412 —— 说明过期 Cookie 仍有一定权重，但主因是 IP 级风控。
- 【实测】改用 `keyword=小姐姐4K`（脚本 `homeUrl`）同样交替返回 JSON/412。
- 【实测】Node 复刻 `一级` 钩子：响应为 JSON 时正常产出视频（日志显示批量"名称替换"），响应为 412 HTML 时 `JSON.parse` 抛异常 → `VODS` 为空 → 表现为"有分类无内容"。

**根因判断**：接口路径仍有效，但 B站 412 风控间歇拒绝；脚本 Cookie 中 SESSDATA 时间戳 `1696008331` = 2023-09-29，已过期。两者叠加导致部分请求空列表。【推测】真机用户出口 IP 若被持续风控，会稳定表现为全部板块空。

**可修复性**：**部分可修复**。
**修复方案**：
1. 更新 `headers.Cookie` 中的 `SESSDATA`/`bili_jct` 为有效值；或利用脚本已有 `预处理` 钩子，把 Cookie 字段改成返回可用 Cookie 的 URL（形如 `startsWith("http")` 时自动 fetch）。
2. 在 `一级` 钩子加 412 重试与容错：捕获 `JSON.parse` 异常，休眠后重试 1–2 次；仍失败时返回提示条目而非空白。
3. 中长期：接入 WBI 签名（`/x/web-interface/wbi/search/type`），降低风控触发率。
> 本机无有效 SESSDATA，故"更新 Cookie 后 100% 稳定"未获验证；上述 1/2 是基于已验证现象的针对性方案。

---

### 2. `csp_XYQBiu_斗鱼` — ⚡ 斗鱼 直播

**配置**
- `api`: `https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/vodlib/libs/js/drpy2.min.js`
- `ext`: `https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/vodlib/libs/js/%E6%96%97%E9%B1%BC%E7%9B%B4%E6%92%AD.js`
- 注：key 带 `csp_` 前缀，但 `api` 是 drpy2.min.js、有独立 ext 脚本，**不是内置 csp 源，可独立分析**。

**接口实现**
- 分类：`class_name=娱乐天地&网游竞技&单机热游&手游休闲&颜值&科技文化&语音互动&语音直播&正能量`（9），`class_url=yl&PCgame&djry&syxx&yz&kjwh&yp&voice&znl`（9），这些是斗鱼**一级**分类短名。
- 列表：`url=/api/room/list?page=fypage&type=fyfilter`，`filter_url={{fl.cateId}}`，`filter_def` 把一级短名映射到**二级** cateId（如 yl→yqk、PCgame→LOL）。`一级` 钩子读 `data.list`。

**实测证据**
- 【实测】`https://m.douyu.com/api/room/list?page=1&type=yl` → `{"code":2,"data":"分类信息不存在"}`；Node 执行脚本 `一级` 钩子直接抛 `Cannot read properties of undefined (reading 'forEach')`，VODS 0 条。
- 【实测】逐一测试 9 个 `class_url` 原值：仅 `yz`、`znl` 有效（它们恰好也是二级短名），其余 7 个全部 `code:2`。
- 【实测】改用 `filter_def` 映射后的 cateId：8/9 有直播间（见下表），只有 `voice→yyzs` 失效。
- 【实测】`https://m.douyu.com/api/cate/list` 返回一级分类短名列表，确认 `yl/PCgame/djry/syxx/kjwh/yp/voice` 是一级分类短名；`/api/room/list?type=` 实际接受二级 cateId。

**根因判断**：分类名硬编码所以能显示；分类 URL 用的是一级短名，而列表接口 `/api/room/list?type=` 只接受二级 cateId，导致 7/9 板块请求返回业务错误、脚本 `data.list` 为 undefined 而空列表。另有 `voice→yyzs` 的二级 ID 也已失效。【推测】真机端若未应用 `filter_def`，全部 9 个板块都会空。

**可修复性**：**可修复，已实测验证**。
**修复方案（改 `ext` 脚本字段）**：
```js
// 方案 A：class_url 直接换成已验证的二级 cateId（最稳，无需依赖 filter_def）
class_url:'yqk&LOL&AC&wzry&yz&smkj&yiqiwan&ylkh&znl'
// 方案 B：保留现有 class_url，只修正失效的 filter_def
filter_def:{ ..., voice:{cateId:'ylkh'} /* 原 yyzs 已失效 */ }
```

**修复验证表**（`type=` 为修复后 ID，curl 实测直播间数）

| 板块 | 现 class_url（实测） | 修复后 cateId（实测） | 视频数 |
|---|---|---|---:|
| 娱乐天地 | yl（code:2） | yqk | 8 |
| 网游竞技 | PCgame（code:2） | LOL | 8 |
| 单机热游 | djry（code:2） | AC | 2 |
| 手游休闲 | syxx（code:2） | wzry | 8 |
| 颜值 | yz（8） | yz | 8 |
| 科技文化 | kjwh（code:2） | smkj | 8 |
| 语音互动 | yp（code:2） | yiqiwan | 8 |
| 语音直播 | voice（code:2） | ylkh | 8 |
| 正能量 | znl（6） | znl | 6 |

---

### 3. `酷奇js` — ⚡ 酷奇 MV

**配置**
- `api`: drpy2.min.js（CDN）；`ext`: `…/vodlib/libs/js/%E9%85%B7%E5%A5%87MV.js`（1,098 B）
- 脚本 `host=https://www.kuqimv.com`，`url=/play/fyclass_fypage.html`，`class_url=1..10`；`一级` 用 jsp 选择器 `.mv_list li`。

**实测证据**
- 【实测】`https://www.kuqimv.com/play/1_1.html` 与首页均超时（HTTP 000）；改用 HTTP：`http://www.kuqimv.com/` 返回 1,651 B HTML，正文为 `[kuqimv.com] is for sale`、`域名 [kuqimv.com] 正在出售中`、`The page will be generated soon`（4.cn 域名出售页）。
- DNS 正常（208.98.40.40），但站点内容已被域名交易页替代。

**根因判断**：源站关站 / 域名出售，分类页和列表页都不存在。【事实】DOM 中无 `.mv_list`。
**可修复性**：**不可修复**（无新域名线索；发布页只有域名交易信息）。
**修复方案**：无。建议**移除或替换该源**。

---

### 4. `dr_百忙无果` — ⚡ 百忙 无果

**配置**
- `api`: drpy2.min.js（CDN）；`ext`: `…/vodlib/libs/js/%E7%99%BE%E5%BF%99%E6%97%A0%E6%9E%9C.js`（10,471 B）
- 脚本 `host=https://pianku.api.%6d%67%74%76.com`（`%6d%67%74%76` = mgtv），`url=/rider/list/pcweb/v3?platform=pcweb&channelId=fyclass&pn=fypage&pc=80&hudong=1&_support=10000000&kind=a1&area=a1`，`filter_url=year={{fl.year or "all"}}&sort={{fl.sort or "all"}}&chargeInfo={{fl.chargeInfo or "all"}}`，`一级:'json:data.hitDocs;title;img;updateInfo||rightCorner.text;playPartId'`。

**实测证据**
- 【实测】7 个分类（channelId=2/3/1/50/51/115/10）全部 `code:200`、`hitDocs` 各 80 条，首条分别为"今天是太阳雨/八仙！/后会友期/开心锤锤/寻情记 2026/我是不白吃日常篇/宝宝巴士儿歌 3D版"。
- 【实测】逐字段检查 `hitDocs[0]`：`title='今天是太阳雨'`、`img=…jpg`、`updateInfo='全24集'`、`rightCorner.text='VIP'`、`playPartId='24796676'` —— 脚本 `json:` 路径所需字段全部存在。

**根因判断**：接口、字段路径、脚本逻辑在本机均正常，**未能复现空列表**。
- 【推测】若真机稳定为空，可能原因：① 端上 drpy2 引擎对 `updateInfo||rightCorner.text` 这种 `||` 回退语法支持不一致；② host 中的 `%6d%67%74%76` 百分号转义在端上未被解码，导致请求域名错误。
**可修复性**：**未复现，暂无修复必要**。
**建议（可选加固）**：
```js
// 去掉 || 回退，脚本里已有该注释掉的备选写法
一级:'json:data.hitDocs;title;img;updateInfo;playPartId'
// 并把 host 明文化，规避百分号解码差异
host:'https://pianku.api.mgtv.com'
```
> 此建议未在本机验证"修复效果"（因为本机本来就正常），属于加固而非已验证修复。

---

### 5. `drpy_js_斗鱼直播` — ⚡ 斗鱼直播

**配置**
- `api`: `http://xhztv.top/xhz/js/lib/drpy2.min.js`（第三方引擎，实测 HTTP 200 / 43,671 B，可用）
- `ext`: `http://xhztv.top/xhz/js/斗鱼直播.js`（40,246 B）
- 脚本结构与 #2 一致，但来自第三方站点；`filter_def` 中 `djry` 默认 cateId 为 `TVgame`（#2 为 `AC`），`voice` 为 `yyzs`。

**实测证据**
- 【实测】与 #2 完全相同的失效：`type=yl/PCgame/…` 返回 `code:2`；Node 执行 `一级` 钩子对 `type=yl` 抛 `Cannot read properties of undefined (reading 'forEach')`。
- 【实测】`type=yqk` 返回 8 条直播间；`type=TVgame` 返回 8 条；`type=AC` 返回 2 条。
- 【实测】`voice` 的默认 `yyzs` 返回 `code:2`；候选 `ylkh` 返回 8 条。

**根因判断**：同 #2 —— 一级分类短名被当作 `type` 参数传给只接受二级 cateId 的接口；`voice→yyzs` 也已失效。
**可修复性**：**可修复（同 #2，已验证）**。
**修复方案**：
```js
class_url:'yqk&LOL&TVgame&wzry&yz&smkj&yiqiwan&ylkh&znl'
// 或仅修 filter_def：voice.cateId = 'ylkh'
```
验证数据见 #2 的表格（`TVgame` 已额外实测为 8 条）。

---

### 6. `爱看影视` — ⚡ 爱看 蓝光

**配置**
- `api`: drpy2.min.js（CDN）；`ext`: `…/vodlib/libs/js/%E7%88%B1%E7%9C%8B.js`（18,941 B）
- 脚本 `host=https://aikanys.vip`，`hostJs` 从首页 `li:eq(2) a href` 提取真实域名；`url=/index.php/api/vod#type=fyfilter`；`一级` 用 POST + `md5("DS"+t+"DCC147D11943AF75")` 签名。

**实测证据**
- 【实测】`https://aikanys.vip` 超时（HTTP 000）；`http://aikanys.vip/` 返回 403；`https://www.aikanys.vip/` 超时。
- 【实测】`http://aikanys.vip/map/` 与 `/index.php/api/vod?type=1…` 均 404。
- 发布页不可达导致 `hostJs` 无法解析真实 API 域名。

**根因判断**：站点不可达 / 拒绝本机访问；发布页 404 说明原域名已无服务。【推测】可能已迁站或仅对特定地区/客户端开放。
**可修复性**：**不可修复**（本机拿不到新域名，也无法验证签名接口）。
**修复方案**：无。建议移除或替换。

---

### 7. `js_亲子` — ⚡ 亲子教育

**配置**
- `api`: `https://gh-proxy.org/https://raw.githubusercontent.com/maoystv/api/refs/heads/main/JS/drpy2.min.js`
- `ext`: `https://gh-proxy.org/https://raw.githubusercontent.com/maoystv/6/refs/heads/main/JS/童趣.js`（8,198 B，下载成功）
- 脚本 `title=童趣`，`host=https://www.boosj.com`，`url=/search_res_3362_fyclassfyfilter`，`filter_url=_fypage_{{fl.by}}.html{{fl.area}}`，`class_url` 19 个（_、_28、_582…）；`一级` 用选择器 `div.bj-col4:has(h3)`。

**实测证据**
- 【实测】`https://www.boosj.com/search_res_3362__1_.html` 超时（HTTP 000）；`https://www.boosj.com/baby/` 超时。
- 【实测】`http://www.boosj.com/baby/` 返回 502 `upstream connect failed: connection timed out`；`https://www.boosj.com/` 返回空。
- DNS 正常（115.227.7.195），但 TCP/HTTP 连接超时或上游失败。

**根因判断**：站点不可达（服务离线或拒绝本机出口）。分类名硬编码所以仍显示，列表请求连不上。
**可修复性**：**不可修复**（无可用备用域名线索）。
**修复方案**：无。建议移除或替换。

---

### 8. `dr_奇珍异兽` — ⚡ 奇珍 异兽

**配置**
- `api`: drpy2.min.js（CDN）；`ext`: `…/vodlib/libs/js/%E5%A5%87%E7%8F%8D%E5%BC%82%E5%85%BD.js`（23,564 B）
- 脚本 `host=https://www.iqiyi.com`，`url=https://pcw-api.iqiyi.com/search/recommend/list?channel_id=fyclass&data_type=1&page_id=fypage&ret_num=48`，`class_url=1&2&3&4&6&5&16`。

**实测证据**
- 【实测】7 个 channel_id 全部 `code:A00000` 且 `data.list` 有数据：1→48 条、2→48、3→48、4→48、6→48、5→48、16→6。
- 【实测】带空筛选项 `&is_purchase=&mode=&three_category_id=&market_release_date_level=` 同样返回 48 条。
- 【实测】Node 复刻脚本 `一级` 钩子（注入真实响应）成功产出 **48 条 VOD**，首条 `{url:"1$5322069590536500", title:"欢迎来龙餐馆", desc:"9.2分", pic_url:"…390_520.jpg?caplist=jpg,webp"}`，无异常。
- 注：脚本中另有被注释掉的 `一级:'json:.data.list;.name;.imageUrl;.latestOrder;.albumId'`，其路径在真实响应中同样存在。

**根因判断**：接口、脚本、字段路径均正常，**未能复现空列表**。
- 【推测】真机若为空，可能是端上 engine 对 `MY_CATE` 注入或 `fetch` 回退分支（`code:A00003` 时）的处理差异，而非源站问题。
**可修复性**：**未复现，无需改**。
**建议（可选加固）**：切换到脚本中已注释的简单 `json:` 写法，减少运行时异常面：
```js
一级:'json:.data.list;.name;.imageUrl;.latestOrder;.albumId'
```
> 该简单写法的字段路径已在本机响应中验证存在，但"修复效果"同样未在真机复现验证。

---

### 9. `稀饭动漫` — ⚡ 稀饭 动漫

**配置**
- `api`: `https://bitbucket.org/guot55/ygbh/raw/main/pro/js/drpy2.min.js`
- `ext`: `https://bitbucket.org/guot55/ygbh/raw/main/pro/js/稀饭动漫.js`（2,432 B）
- 脚本 `host=https://dm.xifanacg.com`，`url=/index.php/ds_api/vod#type=fyclass&page=fypage`，`一级` POST + md5 签名。

**实测证据**
- 【实测】`https://dm.xifanacg.com/index.php/ds_api/vod?type=1&page=1` 最终跳转到 `https://next.xifanacg.com/`（302 + 200），返回 507 KB 的 Next.js SPA HTML，`ds_api` 字样命中 0 次。
- 【实测】对 `dm.xifanacg.com` 用脚本签名方式 POST 该路径，返回 18 字节 `Method Not Allowed`。
- 【实测】对 `next.xifanacg.com` 同路径 POST，返回的是 Next.js 流式脚本，非视频 JSON。

**根因判断**：站点改版，老 CMS（MacCMS 风格 `ds_api`）已被 Next.js 新站取代，旧 API 不再存在。【推测】新站可能有新 API，但脚本未适配。
**可修复性**：**不可修复**（需要逆向新站接口，超出"改字段/换 API"范围，且本机未找到可用端点）。
**修复方案**：无。建议移除或替换。

---

### 10. `云播影视` — ⚡ 云播 影视

**配置**
- `api`: drpy2.min.js（CDN）；`ext`: `…/vodlib/lib/TVB%E4%BA%91%E6%92%AD.js`（10,934 B）
- 脚本 `host=http://www.tvyb03.com`，`url=vod/show/id/fyfilter.html`，`class_url=1&2&3&4&16&13&15&14`。

**实测证据**
- 【实测】`http://www.tvyb03.com/vod/show/id/1.html` 与首页均返回 502：`upstream connect failed: 请求的名称有效，但是找不到请求的类型的数据。(os error 11004)`。
- 【实测】`socket.getaddrinfo('www.tvyb03.com')` 抛 `[Errno 11004] getaddrinfo failed` —— DNS 无 A/AAAA 记录。

**根因判断**：源站关站，域名已失效（DNS 层面消失）。**事实**。
**可修复性**：**不可修复**。
**修复方案**：无。建议移除。

---

### 11. `js_czsapp` — ⚡ 厂长 Js

**配置**
- `api`: drpy2.min.js（CDN）；`ext`: `…/vodlib/libs/js/czspp.js`（6,933 B）
- 脚本 `hostJs`: 请求 `https://cz01.vip/`，取 `h3&&a&&href`；`url=/fyclassfyfilter`；`一级` 选择器 `.bt_img&&ul&&li;h3.dytit&&Text;img.lazy&&data-original;.jidi&&Text;a&&href`。

**实测证据**
- 【实测】`https://cz01.vip/` 返回 200，导航页首个 h3 链接为 `//www.4kcz.com`（另有 czzy.top、www.cz4k.com）；页面写明"新地址 www.4kcz.com"。
- 【实测】`https://www.4kcz.com/movie_bt/page/1` 返回 200、15,346 B，但 `.bt_img` 命中 0、`.dytit` 命中 0、`<li` 仅 1 个；页面为纯前端 SPA 壳（含 CSS 变量、`#slg-bg` 等），无服务端渲染影片列表。

**根因判断**：发布页已换域名，新站改版为 SPA，脚本基于 HTML 选择器的 `一级` 钩子抓不到任何条目。【推测】新站应有 JSON API，但本机未在页面中直接找到。
**可修复性**：**不可修复**（需逆向新站 API）。
**修复方案**：无。建议移除或替换。

---

### 12. `dr_腾云驾雾` — ⚡ 腾云 驾雾

**配置**
- `api`: drpy2.min.js（CDN）；`ext`: `…/vodlib/libs/js/%E8%85%BE%E4%BA%91%E9%A9%BE%E9%9B%BE.js`（13,214 B）
- 脚本 `host=https://v.qq.com`（源码中为 `https://v.%71%71.com`），`url=/x/bu/pagesheet/list?_all=1&append=1&channel=fyclass&listpage=1&offset=((fypage-1)*21)&pagesize=21&iarea=-1`，`class_url=choice&tv&movie&variety&cartoon&child&doco`；`一级` 选择器 `.list_item;img&&alt;…`。

**实测证据**
- 【实测】`https://v.qq.com/x/bu/pagesheet/list?...channel=choice...` 被重定向到 `http://v.qq.com/bk/x/bu/pagesheet/list.html`，HTTP 404，标题"那条视频不见了-腾讯视频"，`.list_item` 命中 0。
- 【实测】加 `Referer: https://v.qq.com/` 仍 404；`https://v.qq.com/channel/choice` 200 但为新版 Vue SPA（页面含 `pbaccess.video.qq.com` 预连接，`pagesheet` 字样 0 次）。
- 【实测】`https://pbaccess.video.qq.com/trpc.videosearch.search.http_search?channel=choice&…` 返回 `{"ret":10401,"msg":"unknow error."}`（缺必要参数）。
- 【实测】脚本 `lazy` 依赖的 `https://cache.json.icu/home/api?type=ys&uid=292796&key=…&url=…` 返回空内容。

**根因判断**：腾讯视频旧 `pagesheet/list` 接口下线，页面改版；脚本选择器与 lazy 中转服务同时失效。
**可修复性**：**不可修复**（本机未找到可替代且可验证的列表 API）。
**修复方案**：无。建议移除或替换。

---

### 13. `js_骚火电影` — ⚡ 骚火 影视

**配置**
- `api`: drpy2.min.js（CDN）；`ext`: `…/vodlib/libs/js/saohuo.js`（3,777 B）
- 脚本 `hostJs`: 请求 `http://shapp.us`，取 `a:eq(2)&&href`；源码中另有被注释的 `https://saohuo.vip/`。`url=/list/fyfilter-fypage.html`，`filter_url={{fl.cateId}}`。

**实测证据**
- 【实测】`http://shapp.us` 502 `upstream connect failed: connection timed out`；`https://shapp.us/list/1-1.html` 超时；`https://saohuo.vip/list/1-1.html` 与 HTTP 版均 522。
- 【实测】脚本配置缺陷：`class_name` 6 个（电影/电视剧/动漫/韩剧/美剧/综艺），`class_url` 仅 `1&2&4` 三个；`filter` 与 `filter_def` 也只定义 `1/2/4`（综艺 `28` 被注释掉）。即"韩剧/美剧/综艺"三个板块没有对应 URL，必然为空。

**根因判断**：双重原因 —— ①站点不可达；②分类配置缺 3 个 URL（即使站点恢复，后 3 个板块仍空）。
**可修复性**：**不可修复**（站点不可达，无法验证任何分类 ID；补齐 URL 也需站点在线）。
**修复方案**：站点恢复后可补 `class_url:'1&2&4&22&23&28'`、`filter` 增加 `28` 分组、`filter_def` 增加 `{28:{cateId:'28'}}`（ID 来自脚本注释掉的 filter 配置）。当前不建议单独改配置。

---

### 14. `dr_荐片` — ⚡ 荐片 Js

**配置**
- `api`: drpy2.min.js（CDN）；`ext`: `…/vodlib/libs/js/%E8%8D%90%E7%89%87.js`（8,428 B）
- 脚本 `host=http://api2.rinhome.com`，`homeUrl=/api/tag/hand?code=unknown601193cf375db73d&channel=wandoujia`，`url=/api/crumb/list?page=fypage&type=0&limit=24&fyfilter`，`class_url=0&1&2&3&4`，请求头含 `JPAUTH: y261ow7kF2dtzlxh1GS9EB8nbTxNmaK/QQIAjctlKiEv`。

**实测证据**
- 【实测】`http://api2.rinhome.com/api/crumb/list?page=1&type=0&limit=24&area=0&sort=update&year=0&category_id=0` → nginx 404（146 B）。
- 【实测】`/api/tag/hand`、`/api/node/detail?id=1` 同样 404；HTTPS 版超时；`api.rinhome.com`、`api.jianpianapp.com` 均 502。

**根因判断**：荐片官方 API 端点已下线（全路径 404），且 `JPAUTH` 凭据可能同时失效。【推测】主因是接口下线，凭据问题是次要的。
**可修复性**：**不可修复**。
**修复方案**：无。建议移除或替换。

---

### 15. `js_555` — ⚡ 三五 影视

**配置**
- `api`: drpy2.min.js（CDN）；`ext`: `…/vodlib/libs/js/555.js`（18,808 B）
- 脚本 `host=https://www.555dyy.top`，`hostJs`: 请求首页，取 `.row:eq(2)&&a&&href`，再拼 `/api.php/app/`；`url=video?tid=fyclassfyfilter&limit=20&pg=fypage`；`class_url=1&2&4&3`。

**实测证据**
- 【实测】`https://www.555dyy.top/` 返回 200、43,220 B，是"555电影APP下载-永久发布页"，非 API 站。
- 【实测】发布页 `data-info` 解码后为 `{"site_main":"555yy5.com","site_1":"zj555.vip","site_2":"ju555.org","site_3":"55wulife.com"}`。
- 【实测】脚本 `hostJs` 选择器 `.row:eq(2) a href` 命中的是 `https://5kan1.com/d1/?utm_source=…`，即下载落地页，不是 API 域名；拼出的 `…/d1/api.php/app/video?…` 返回 404。
- 【实测】`555yy5.com`、`zj555.vip`、`ju555.org`、`55wulife.com`、`5dy2.top` 的 `/api.php/app/video?tid=1&limit=20&pg=1` 全部 404（或落地页）。

**根因判断**：发布页改版，`hostJs` 提取目标从 API 域名变成下载链接，导致 HOST 错误；候选新域名的原 API 路径也已不存在。
**可修复性**：**不可修复**（本机未找到可用的 API 路径）。
**修复方案**：无。建议移除或替换。

---

## 三、可修复源的落地建议（供配置维护参考，未改动仓库文件）

仅 #2 / #5（斗鱼两源）有**已实测验证**的修复；#1 有明确方向但缺有效凭据：

1. **斗鱼两源**：在各自 `ext` 脚本中把 `class_url` 改为 `yqk&LOL&AC&wzry&yz&smkj&yiqiwan&ylkh&znl`（#5 的第二项可用 `TVgame` 替代 `AC`，两者均已实测有效），或仅把 `filter_def.voice.cateId` 从 `yyzs` 改成 `ylkh` 并确保端上应用了 `filter_def`。9/9 分类均已实测返回直播间。
2. **B站精简**：更新 `headers.Cookie`（SESSDATA/bili_jct）或在 `预处理` 中接入动态 Cookie；在 `一级` 增加 412 重试；中长期接 WBI 签名。
3. **百忙无果 / 奇珍异兽**：本机接口正常，建议先实机确认是否真的为空；若为空，可尝试报告中的"可选加固"写法（已验证字段路径存在，但未验证修复效果）。

## 四、证据文件索引

所有原始响应保存在 `maotv_tmp/scripts/probes/`（`01_bili_search*.txt`、`02_douyu_*.txt`、`04_mgtv_*.txt`、`07_iqiyi_*.txt`、`08_xifan_home.txt`、`09_tvyb_*.txt`、`10_czspp_home.txt`、`11_qq_choice.txt`、`12_saohuo_home.txt`、`13_jianpian_cat.txt`、`14_555_home.txt` 等）。
脚本副本在 `maotv_tmp/scripts/*.js`；规则结构导出在 `maotv_tmp/scripts/rules_dump.txt`；钩子复刻脚本 `maotv_tmp/scripts/run_hooks.js`；批量探测脚本 `maotv_tmp/scripts/probe_all.py`。
