# maoTV 10 个不可修复点播源 —— 替代源调研报告

- 调研日期：2026-12-01
- 配置文件：`maotv_repo/output/vod_fongmi_v15.json`（758 源）
- 背景报告：`maotv_repo/EMPTY_SOURCES_FIX_REPORT.md`
- 验证环境：Windows 11 / Git Bash；curl + Python urllib；本机出口 IP 非中国大陆家宽
- 输出测试订阅：`maotv_tmp/vod_replacement_test.json`（16 个源）

## 事实 / 推测约定

- 【实测】= 本机 curl / HTTP 请求直接得到的响应码、响应体、JSON 字段。
- 【推测】= 基于现象的推断，未在本机或真机确认。
- 本机不可达 ≠ 全球关站。凡本机拿不到响应的，一律标注 ⚠️「本机不可达，真机自测」，不作为 ✅ 推荐。
- 本报告未修改 `output/` 下任何文件。

---

## 一、总览结论

| 原源 key | 同站替代 | 同类替代 | 结论 |
|---|---|---|---|
| 酷奇js（酷奇MV） | ❌ 无（域名出售页，实测 HTTP 200 内容为 4.cn 交易页） | ✅ A8 音乐（MV/音乐视频） | 用同类 |
| 爱看影视（爱看蓝光） | ❌ 无（akanhd.com / aikanhd.com / aikanys.vip 本机全不可达） | ✅ 猫眼资源、百度资源 | 用同类 |
| js_亲子（亲子教育） | ❌ 无（boosj.com 不可达；兔小贝旧 API 路径 404） | ⚠️ 央视少儿（上游 API 已实测）；✅ 猫眼资源「动画片」分类 | 用同类 |
| 稀饭动漫 | ⚠️ **发现同站新 API 并实测可用，但未找到可直接导入的 drpy 脚本** | ✅ 爱奇艺资源站 / 淘片采集（动漫）；⚠️ 内置 csp 源 | 同站 API 有线索，配置用同类 |
| 云播影视 | ❌ 无（DNS 无记录） | ✅ 最大资源站、闪电资源 | 用同类 |
| js_czsapp（厂长Js） | ❌ 无可用（4kcz.com 已变 WordPress，仅 WP REST API，无 VOD 列表接口） | ✅ 光速资源、淘片采集 | 用同类 |
| dr_腾云驾雾（腾讯） | ✅ **有：同站新 MVL API，已实测返回 12 条视频** | （不需要） | 同站替代成功 |
| js_骚火电影 | ❌ 无（shdy3.com 522；shapp.us 502） | ✅ 非凡直连、金鹰资源 | 用同类 |
| dr_荐片 | ❌ 无（api2.rinhome.com 全 404；另见安全公告，不建议恢复） | ✅ 魔都资源、淘片采集 | 用同类 |
| js_555（三五影视） | ❌ 无可用（新站 API 返回 `{"code":1,"msg":"no auth"}`） | ✅ 茅台资源、极速资源 | 用同类 |

**统计**：10 个源中，**1 个找到可直接导入的同站替代**（腾云驾雾→腾讯视频新接口）；**1 个发现同站新 API 但未形成可直接导入配置**（稀饭动漫）；**8 个无可用同站替代**。10 个均找到同类替代候选（其中 2 个含 ⚠️ 真机自测项）。测试订阅共 **16 个源**（14 个 ✅、2 个 ⚠️）。

---

## 二、逐源详情

### 1. 酷奇js — ⚡ 酷奇 MV（MV / 音乐视频）

**同站探测【实测】**
- `http://www.kuqimv.com/` → HTTP 200，但正文为 `kuqimv.com is for sale` / `域名正在出售中`（4.cn 交易页，1,651 B）；`https://www.kuqimv.com/` 超时。无新域名线索。
- 仓库内 `drpy_js_酷奇MV`（旧目录 `vodlib/js/酷奇MV.js`）ext HTTP 200、含 `var rule`，但 `host` 仍是 `https://www.kuqimv.com`，同样失效。

**替代候选：`js_a8音乐` — A8 音乐（同类 MV/音乐，非同站）— ✅验证通过**

```json
{
  "key": "repl_a8_mv",
  "name": "✅ 音乐MV(A8)",
  "playerType": 1,
  "type": 3,
  "api": "https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/vodlib/libs/js/drpy2.min.js",
  "ext": "https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/vodlib/libs/js/a8%E9%9F%B3%E4%B9%90.js",
  "searchable": 1, "quickSearch": 1, "filterable": 1
}
```

**实测数据**
| 项目 | 结果 |
|---|---|
| ext 脚本 | HTTP 200，547 B，含 `var rule` |
| 脚本内容 | `host=http://v.a8.com`，`url=/category/fyclass?p=fypage`，`class_parse` 从首页取 4 个分类 |
| 首页/分类页 | `http://v.a8.com/category/1?p=1` → HTTP 200，57,102 B |
| 视频条目 | 分类页 `.v_item` 出现 42 次（有实际音乐视频条目） |
| 分类 | 音乐 / 娱乐 / 演奏 / 活动（4 个，≥3） |
| 内容匹配 | ✅ 音乐视频/MV 类，与原站 MV 板块同类；不是同一站点 |

> 另一个同类候选 `drpy_js_爱车MV`（`www.ichemv.com`）实测 HTTP 503（Verifying 验证页），**不推荐**。

---

### 2. 爱看影视 — ⚡ 爱看 蓝光（综合影视）

**同站探测【实测】**
- `https://akanhd.com/`、`https://www.akanhd.com/`、`https://aikanhd.com/`、`https://aikanys.vip/`：curl 全部 HTTP 000（超时/不可达）。
- 联网检索确认 akanhd.com / ikan6.vip / aikanys.vip 为官方域名发布页，但本机无法取得任何内容或 API 路径。【推测】可能仅对特定地区/客户端开放。
- 结论：**无同站替代**。

**替代候选 A：`猫眼资源` — ✅验证通过**

```json
{"key":"repl_maoyan","name":"✅ 猫眼资源(含动画片)","type":1,"api":"https://api.maoyanapi.top/api.php/provide/vod","searchable":1,"quickSearch":1,"filterable":1}
```

**实测**：`?ac=list` → HTTP 200 / 9,225 B；`class` 53 个（电影/连续剧/综艺/动漫/动画片…）；`list` 30 条；`?ac=detail&ids=158682` → 播放地址 `第01集$https://play.maoyanplay.top/20261130/BYfgByY0/index.m3u8#第02集$…`。内容类型匹配：综合影视 ✅。

**替代候选 B：`百度` — ✅验证通过**

```json
{"key":"repl_baidu","name":"✅ 百度资源","type":1,"api":"https://api.apibdzy.com/api.php/provide/vod?ac=list","searchable":1,"filterable":0,"header":{"User-Agent":"Mozilla/5.0"}}
```

**实测**：`?ac=list` → HTTP 200 / 6,293 B；`class` 54 个；`list` 20 条；`ac=detail` 播放样本 `第01集$https://b3.bdzybf22.com/videos/202612/01/.../index.m3u8`。综合影视 ✅。

---

### 3. js_亲子 — ⚡ 亲子教育（儿童/亲子教育）

**同站探测【实测】**
- `https://gslb.boosj.com/ipv2.json`、`https://search.boosj.com/m_ajax?q=儿歌&p=1&typeId=3362`、`https://www.boosj.com/search_res_3362__1_.html`：curl 全部 HTTP 000。
- 仓库内 `dr_兔小贝` 脚本 ext HTTP 200 / 含 `var rule`，但 `https://www.tuxiaobei.com/list/mip-data?typeId=2&page=1&callback=` → HTTP 404；兔小贝首页已改版（v2024），分类变成 `/erge`、`/gushi`、`/guoxue`，旧脚本接口失效。
- 结论：**无同站替代**。

**替代候选 A：`py_cctv_少儿` — ⚠️本机上游已验证，真机自测**

```json
{
  "key": "repl_cctv_kids",
  "name": "⚠️ 央视少儿(上游已验证)",
  "type": 3,
  "api": "py_cctv_full",
  "jar": "https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/vodlib/libs/jar/HCCX.jar",
  "ext": "https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/vodlib/libs/hccx/py_%E5%A4%AE%E8%A7%86%E5%B0%91%E5%84%BF.py",
  "filterable": 1
}
```

**实测（上游 API，非脚本执行）**
| 项目 | 结果 |
|---|---|
| ext PY 文件 | HTTP 200，7,932 B（Python Spider，非 `var rule` drpy 脚本） |
| 上游 API | `https://api.cntv.cn/list/getVideoAlbumList?channelid=CHAL1460955899450127&fc=动画片&p=1&n=24&serviceId=tvcctv&topv=1&t=json` → HTTP 200，25,721 B |
| 内容 | `data.list` 含 CCTV-14 少儿频道的《征途小脚丫》《江豚先锋队》等动画片，字段 `title/image/url/id` 齐全 |
| 内容匹配 | ✅ 少儿/动画片，最接近亲子教育 |

> ⚠️ 说明：这是 PY 蜘蛛（api=`py_cctv_full` 内置引擎），本机只验证了脚本文件可达与其上游 API 返回，**未验证端上 PY 引擎执行**，故标 ⚠️。

**替代候选 B：猫眼资源「动画片」分类 — ✅验证通过**

同一 type1 api，`class` 中 `type_id=29 / type_name=动画片`，可用 `?ac=list&t=29` 过滤。测试订阅中已含 `repl_maoyan`，不再重复计数。

---

### 4. 稀饭动漫 — ⚡ 稀饭 动漫（动漫）

**同站探测【实测】—— 找到新 API，但无可直接导入配置**
- `https://next.xifanacg.com/` → HTTP 200 / 507,045 B（Next.js SPA）。
- 扫描其 21 个 `/_next/static/chunks/*.js`，发现新后端：`https://api.xifanacg.com`（Supabase/GoTrue v2.196.0）、备用 `https://supa.xifanacg.com`、`https://api2.xifandm.net`，以及公开 publishable key。
- 实测（带 `apikey`/`Authorization: Bearer sb_publishable_OBIVAWACIX6lPXrO98_z24_HcsmalkA`）：
  - `GET https://api.xifanacg.com/rest/v1/animes?select=*&limit=2` → **HTTP 200**，返回 `[{"id":1532,"title":"旋风管家 CAN'T TAKE MY EYES OFF YOU",...},…]`。
  - `GET /rest/v1/animes?select=id,title,type_id&limit=3` → HTTP 200，含 `type_id`。
  - `GET /rest/v1/anime_types?select=*&limit=5` → HTTP 200，含「连载新番」「完结旧番」等分类。
  - `GET /rest/v1/episodes?select=*&limit=1` → HTTP 200，含 `anime_id/episode_number/title`。
  - `/auth/v1/health` → HTTP 200（GoTrue 正常）。
- 【事实】这是同站新后端，数据结构完整（番剧+分类+剧集）。
- 【事实】GitHub 代码搜索 `"api.xifanacg.com" "var rule"` → 0 结果；仓库内也没有适配该 Supabase API 的 drpy 脚本。
- 结论：**同站新 API 已验证，但无法给出"可直接填进 TVBox 订阅"的完整配置**（需要新写并托管一个 drpy 脚本）。不把 API 本身伪装成可用源。

**替代候选 A：`AnimeXiFan`（内置 csp）— ⚠️真机自测**

```json
{"key":"repl_xifan_csp","name":"⚠️ 稀饭动漫(内置源)","type":3,"api":"csp_AnimeXiFanGuard","searchable":1,"changeable":0}
```

> ⚠️ 内置 csp 源没有可 curl 的 ext URL；本机无法验证其是否已适配新站。仅因原配置中存在该同名内置源而列出，供真机自测，不算 ✅。

**替代候选 B：`爱奇艺资源站` — ✅验证通过（同类动漫）**

```json
{"key":"repl_iqiyi_anime","name":"✅ 动漫资源(爱奇艺资源站)","type":1,"api":"https://iqiyizyapi.com/api.php/provide/vod","searchable":1,"quickSearch":1,"filterable":1}
```

**实测**：`?ac=list` → HTTP 200 / 6,401 B；`class` 43 个，含「国产动漫/日韩动漫/欧美动漫/港台动漫/动漫电影/里番动漫」；`list` 20 条；`ac=detail` 播放样本 `第01集$https://play.ly166.com:65/videos/.../index.m3u8`。同类动漫 ✅。

---

### 5. 云播影视 — ⚡ 云播 影视（综合影视）

**同站探测【实测】**：`http://www.tvyb03.com/` → HTTP 502 `upstream connect failed ... (os error 11004)`，DNS 无 A 记录。原报告结论一致。**无同站替代**。

**替代候选 A：`最大资源站` — ✅验证通过**

```json
{"key":"repl_zuidazy","name":"✅ 最大资源站","type":1,"api":"http://zuidazy.me/api.php/provide/vod/","searchable":1,"quickSearch":1,"filterable":1}
```

**实测**：HTTP 200 / 6,623 B；`class` 59（电影/电视剧/综艺/动漫/纪录片…）；`list` 20；播放样本 `第01集$https://v14.zuidazym3u8.com/.../index.m3u8`。同类综合影视 ✅。

**替代候选 B：`闪电资源` — ✅验证通过**

```json
{"key":"repl_sdzy","name":"✅ 闪电资源","type":1,"api":"http://sdzyapi.com/api.php/provide/vod/","searchable":1,"quickSearch":1,"filterable":1}
```

**实测**：HTTP 200 / 6,563 B；`class` 59；`list` 20；播放样本 `第01集$https://v14.qqqrst.com/.../index.m3u8`。✅。

---

### 6. js_czsapp — ⚡ 厂长 Js（综合影视）

**同站探测【实测】**
- `https://www.4kcz.com/` → curl HTTP 200 / 97,770 B，标题「厂长资源 – 厂长影视官网 | 超清视频站」，是 **WordPress 站**。
- `https://www.4kcz.com/api/` → HTTP 200 / 488,352 B，返回 WordPress REST 索引（`namespaces: wp/v2, mibt, ninghao/v1…`），候选路由里没有 VOD/影视列表接口；`https://www.4kcz.com/api.php/provide/vod?ac=list` → HTTP 404。
- 结论：**无可用同站替代**（新站不是苹果CMS，旧脚本选择器必然抓空）。

**替代候选 A：`gszy` / 光速资源 — ✅验证通过**

```json
{"key":"repl_guangsu","name":"✅ 光速资源","type":1,"api":"https://api.guangsuapi.com/api.php/provide/vod/","searchable":1,"quickSearch":1,"filterable":1}
```

**实测**：HTTP 200 / 7,063 B；`class` 44；`list` 20；播放样本 `全集完结$https://v.gsuus.com/play/bYEVAk2b/index.m3u8`。✅。

**替代候选 B：`taopian` / 淘片采集 — ✅验证通过**

```json
{"key":"repl_taopian","name":"✅ 淘片采集(动漫分类全)","type":1,"api":"https://taopianapi.com/cjapi/mc/vod/json.html","searchable":1,"filterable":0}
```

**实测**：HTTP 200 / 253,447 B；`class` 30（动漫/日本动漫、综艺/日韩综艺、电视剧/韩国剧…）；`list` 30；播放样本 `第1集$https://sd8.taopianplay1.com:43333/.../playlist.m3u8`。✅。

---

### 7. dr_腾云驾雾 — ⚡ 腾云 驾雾（腾讯视频）— ✅同站替代成功

**同站探测【实测】**
- 旧接口 `https://v.qq.com/x/bu/pagesheet/list?...channel=choice...` → HTTP 404（"那条视频不见了"）。
- 仓库内 `drpy_js_腾云驾雾` / `dr_qq` 脚本里的 `/channel/fyclass?...` 是**被注释掉的旧写法**，实际启用仍是 pagesheet，**不能直接用**。
- 找到 `js_腾讯视频`（企鹅）脚本：`var rule` 中含新接口构造：
  `POST https://pbaccess.video.qq.com/trpc.multi_vector_layout.mvl_controller.MVLPageHTTPService/getMVLPage?&vversion_platform=2`
  body：`{"page_params":{"channel_id":"100113","filter_params":"sort=75","page_type":"operation","page_id":"channel_list"}}`
- **实测**：HTTP 200 / 90,150 B；`ret=0`；`data.modules.normal.cards[0].children_list.poster_card.cards` = **12 条视频**，首条「多喜一家人」，cid=`mzc002006266llu`，有封面 URL；`page_context` 存在（可翻页）。
- 脚本 7 个分类映射 channelId：tv=100113 / movie=100173 / variety=100109 / cartoon=100119 / child=100150 / doco=100105 / mini_series=120188，与原源「精选/电视剧/电影/综艺/动漫/少儿/纪录片」高度一致。

**替代候选：`js_腾讯视频` — ✅验证通过（同站新接口）**

```json
{
  "key": "repl_qq_new",
  "name": "✅ 腾讯视频(新MVL接口·同站)",
  "type": 3,
  "api": "https://gh-proxy.org/https://raw.githubusercontent.com/maoystv/api/refs/heads/main/JS/drpy2.min.js",
  "ext": "https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/vodlib/PY/qq.js",
  "searchable": 2, "filterable": 1, "multi": 1
}
```

| 验证项 | 结果 |
|---|---|
| ext 脚本 | HTTP 200，29,918 B，含 `var rule` |
| 脚本 host | `https://v.qq.com`（可达） |
| 分类页（新 API） | POST HTTP 200，`ret=0`，12 条视频 |
| 内容匹配 | ✅ 腾讯视频官方内容，精选/电视剧/电影/综艺/动漫/少儿/纪录片 |

> 注意：脚本内 `parse_url` 指向几个第三方解析接口，播放能否成功仍取决于解析服务，真机需实测播放。

---

### 8. js_骚火电影 — ⚡ 骚火 影视（电影/电视剧/动漫）

**同站探测【实测】**
- `https://shdy3.com/`、`https://shdy3.com/list/1-1.html` → HTTP 522；`http://shapp.us/` → HTTP 502（连接超时）。脚本 `drpy_js_骚火电影` 里的 `shdy3.com` 是被注释的旧 host，实际启用 `shapp.us`。
- **无同站替代**。

**替代候选 A：`非凡直连` — ✅验证通过**

```json
{"key":"repl_ffzy","name":"✅ 非凡直连","type":1,"api":"http://ffzy.tv/api.php/provide/vod/","searchable":1,"quickSearch":1,"filterable":1}
```

**实测**：HTTP 200 / 5,963 B；`class` 31（电影片/连续剧/综艺片/动漫片/国产剧/韩剧…）；`list` 20；播放样本 `第01集$https://vip.ffzy-plays.com/share/...`。✅。

**替代候选 B：`金鹰资源` — ✅验证通过**

```json
{"key":"repl_jyzy","name":"✅ 金鹰资源","type":1,"api":"https://jyzyapi.com/provide/vod/from/jinyingm3u8/at/json","searchable":1,"quickSearch":1,"filterable":1}
```

**实测**：HTTP 200 / 7,064 B；`class` 44；`list` 20；播放样本 `全集完结 $https://hd.kuktxu.com/play/axkoEq9e/index.m3u8`。✅。

---

### 9. dr_荐片 — ⚡ 荐片 Js（电影/电视剧/动漫/综艺）

**同站探测【实测】**
- `http://api2.rinhome.com/api/crumb/list?...` → HTTP 404（nginx）；`https://api.jianpianapp.com/`、`https://api.rinhome.com/` → HTTP 000。
- 仓库内 `drpy_js_荐片`、`csp_Jianpian` 均指向同一失效 host；**无同站替代**。
- 【事实·公开安全公告】CNCERT 2026-09 通报「荐片播放器」Windows 端内置后门、大规模传播风险，官方域名为 jianpian.com。**不建议为了恢复该源去部署官方客户端或新接口**。（来源：公开公众号通报，非本机实测。）

**替代候选 A：`mdzy` / 魔都资源 — ✅验证通过**

```json
{"key":"repl_mdzy","name":"✅ 魔都资源(动漫分类全)","type":1,"api":"https://www.mdzyapi.com/api.php/provide/vod/?ac=list","searchable":1,"quickSearch":1,"filterable":1}
```

**实测**：HTTP 200 / 6,371 B；`class` 42（国产动漫/日韩动漫/欧美动漫/电影/连续剧/综艺…）；`list` 20；播放样本 `正片$https://play.modujx17.com/20261201/3IWpzLBH/index.m3u8`。✅。

**替代候选 B：淘片采集** — 见 #6，已纳入测试订阅（动漫/综艺/剧集分类齐全）。

---

### 10. js_555 — ⚡ 三五 影视（电影/连续剧/动漫/综艺纪录）

**同站探测【实测】**
- `https://www.555dyy.top/` → HTTP 200 / 43,224 B，是「555电影APP下载-永久发布页」（曾指向下载落地页）。
- 新站 `https://555yy5.com/` → HTTP 200 / 102,626 B，标题「555电影_最新Netflix新剧_韩国电影免费在线观看」，页面有 `/index/home.html`、`/vodsearch/...` 等影视内容页（141 处 `vod`）。
- 但其 API `https://555yy5.com/api.php/app/video?tid=1&limit=20&pg=1` → **HTTP 404**；`https://www.555dyy.top/api.php/app/video?...` → HTTP 200 但仅 26 B：`{"code":1,"msg":"no auth"}`（需要鉴权）。
- 结论：**无可用同站替代**（站点还在，但没有可匿名调用、可直接填进 TVBox 的列表接口）。

**替代候选 A：`maotaizy` / 茅台资源 — ✅验证通过**

```json
{"key":"repl_maotai","name":"✅ 茅台资源","type":1,"api":"https://caiji.maotaizy.cc/api.php/provide/vod/?ac=list","searchable":1,"quickSearch":1,"filterable":1}
```

**实测**：HTTP 200 / 7,875 B；`class` 54（电影/连续剧/综艺片/动漫/纪录片/动漫电影…）；`list` 20；播放样本 `第01集$https://vodcnd16.tix8opu.cn/.../index.m3u8`。✅。

**替代候选 B：`jisu` / 极速资源 — ✅验证通过**

```json
{"key":"repl_jisu","name":"✅ 极速资源","type":1,"api":"https://jszyapi.com/api.php/provide/vod/?ac=list","searchable":1,"quickSearch":1,"filterable":1}
```

**实测**：HTTP 200 / 6,835 B；`class` 48；`list` 20；播放样本 `全集完结 $https://vv.jisuzyv.com/play/azpqJPYd$$$…`。✅。

---

## 三、type1 候选统一实测表（全部 ✅）

所有候选均以 `?ac=list` 请求，并以取到的第一条 `vod_id` 请求 `?ac=detail&ids=`：

| 候选 key | HTTP | 分类数 | 视频数 | 播放地址样本（截断） | 内容类型匹配 |
|---|---|---:|---:|---|---|
| 猫眼资源 | 200 | 53 | 30 | `第01集$https://play.maoyanplay.top/20261130/BYfgByY0/index.m3u8#…` | 综合+动画片 ✅ |
| 百度 | 200 | 54 | 20 | `第01集$https://b3.bdzybf22.com/videos/202612/01/…/index.m3u8` | 综合 ✅ |
| 爱奇艺资源站 | 200 | 43 | 20 | `第01集$https://play.ly166.com:65/videos/…/index.m3u8` | 动漫为主 ✅ |
| 最大资源站 | 200 | 59 | 20 | `第01集$https://v14.zuidazym3u8.com/…/index.m3u8` | 综合 ✅ |
| 闪电资源 | 200 | 59 | 20 | `第01集$https://v14.qqqrst.com/…/index.m3u8` | 综合 ✅ |
| 光速资源 | 200 | 44 | 20 | `全集完结$https://v.gsuus.com/play/bYEVAk2b/index.m3u8` | 综合 ✅ |
| 淘片采集 | 200 | 30 | 30 | `第1集$https://sd8.taopianplay1.com:43333/…/playlist.m3u8` | 动漫/综艺/剧集 ✅ |
| 非凡直连 | 200 | 31 | 20 | `第01集$https://vip.ffzy-plays.com/share/…` | 综合 ✅ |
| 金鹰资源 | 200 | 44 | 20 | `全集完结$https://hd.kuktxu.com/play/axkoEq9e/index.m3u8` | 综合+动漫 ✅ |
| 魔都资源 | 200 | 42 | 20 | `正片$https://play.modujx17.com/…/index.m3u8` | 动漫/综合 ✅ |
| 茅台资源 | 200 | 54 | 20 | `第01集$https://vodcnd16.tix8opu.cn/…/index.m3u8` | 综合 ✅ |
| 极速资源 | 200 | 48 | 20 | `全集完结$https://vv.jisuzyv.com/play/azpqJPYd` | 综合 ✅ |

> 另有 6 个 type1 也通过同样验证（建安采集 21 类、无尽资源 63 类、红牛资源 44 类、最大资源 59 类、樱花资源 29 类、百度资源 54 类），未纳入测试订阅以避免重复。速播资源 `vod_play_url` 为空（PARTIAL），不推荐。

---

## 四、测试订阅说明

文件：`maotv_tmp/vod_replacement_test.json`

- 16 个 `sites`，每个带 `_meta` 字段说明等级/替代原源/类型（不影响 TVBox 识别，可按需删除）。
- 14 个 ✅（本机 curl 实测通过），2 个 ⚠️（`repl_cctv_kids` PY 引擎未验证、`repl_xifan_csp` 内置 csp 无可 curl 地址）。
- 直接把该文件作为 TVBox/影视仓点播订阅导入即可；建议逐个打开板块确认有内容，再确认播放。
- 【推测】真机（中国大陆家宽/移动网络）可达性可能与本机不同：本机不可达的 akanhd.com、boosj.com、shdy3.com 等在真机可能恢复，但本报告不把它们当可用源。

## 五、证据文件

- `maotv_tmp/replace_probe/inspect_out.txt`：候选 ext 脚本下载与字段解析
- `maotv_tmp/replace_probe/batch1_out.txt` / `batch1_results.json`：同站/同类 URL 首轮探测
- `maotv_tmp/replace_probe/type1_out.txt` / `type1_results.json`：type1 列表+详情实测
- `maotv_tmp/replace_probe/bodies/`：原始响应体（`qq_mvl.json`、`xf_animes*.json`、`cntv_kids2.json`、`a8cat.html` 等）
- `maotv_tmp/replace_probe/xifan_api_out.txt` / `xifan_chunks/`：稀饭新站 API 发现过程
- `maotv_tmp/replace_probe/build_test_sub.py`：测试订阅生成脚本
