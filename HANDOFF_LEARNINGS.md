# Learnings

Corrections, insights, and knowledge gaps captured during development.

**Categories**: correction | insight | knowledge_gap | best_practice

---

## [LRN-20251129-001] correction

**Logged**: 2026-11-29T09:06:00+08:00
**Priority**: high
**Status**: pending
**Area**: config

### Summary
maoTV 每次优化后必须同步更新 HTML + MD 两份地址文件，工作区只保留这两份最新版。

### Details
用户反馈：浏览器/预览面板会缓存 HTML，打开后看到的仍是旧地址，导致用错版本（曾长期用旧的 @b82a225 地址而以为是最新）。核对确认 HTML 文件本身地址是对的，是缓存问题。

用户明确约定：
1. 每次优化后 HTML 和 MD 两份地址文件必须同步更新、内容一致（同一 commit SHA）。
2. 工作区只保留这两份最新版，旧报告一律删除，避免打开到过期地址。
3. HTML 已加 no-cache 标签；MD 纯文本版作为不缓存的对照，且含"纯文本地址"区块方便直接复制。
4. 报地址时必须明确告知哪个 SHA 是当前唯一有效、哪些旧地址已作废。

### Suggested Action
后续任何 maoTV 调整：改完线上配置 → 拿新 commit SHA → 同时写 HTML 和 MD（地址一致）→ 删掉工作区所有旧地址文件 → 呈现时明确当前 SHA。

### Metadata
- Source: user_feedback
- Related Files: /workspace/maoTV订阅地址_最新版.html, /workspace/maoTV订阅地址_最新版.md
- Tags: maoTV, 地址报告, 缓存, 版本管理

## [LRN-20251129-002] best_practice

**Logged**: 2026-11-29T10:30:00+08:00
**Priority**: high
**Status**: pending
**Area**: config

### Summary
maoTV 版本管理机制：基准版本永久保留用于回滚，滚动保留最近 3 个优化迭代版本，更早的归档清理。

### Details
用户约定：
1. 基准版本 `@9a576f9256`（1096 源远程资源版）永久锁定，任何清理都不碰，用于回滚。
2. 优化迭代版本滚动保留最近 3 个（按 commit SHA 粒度），超出部分移入 archived 并清理本地快照数据。
3. 清理范围仅限：报告沿革表 + 本地 /tmp 中间文件；不动线上配置、不动 git 提交历史。
4. 每次迭代自动执行：新增版本 → 保留最近 3 个 → 清理超出的。

管理脚本：`/workspace/maoTV版本管理/versions.py`（list/add/rollback/sweep/check），台账 `versions.json`。

### Suggested Action
后续每次 maoTV 优化：拿到新 commit SHA 后，先 `python3 versions.py add <sha> <描述> <源数>`（自动滚动清理），再 `sweep` 清本地快照，再更新 HTML+MD 报告。回滚时用 `versions.py rollback 基准`。

### Metadata
- Source: user_feedback
- Related Files: /workspace/maoTV版本管理/versions.py, versions.json, /workspace/maoTV订阅地址_最新版.html/.md
- Tags: maoTV, 版本管理, 回滚, 滚动清理

## [LRN-20251129-003] critical_finding

**Logged**: 2026-11-29T10:45:00+08:00
**Priority**: high
**Status**: resolved
**Area**: config

### Summary
maoTV 点播第一梯队"转圈不显示内容"的根因是**海报图床域名**，不是播放链接、也不是 API 响应时间。排序必须以图床质量为首要判据。

### Details
用户手机实测：建安秒显，火狐/虎牙/豪华不显示，其他 20 秒+。最初按"播放首包速度"给源标毫秒（`play_probe.py`），与实测严重不符。深挖发现：
- 建安海报图来自 `iqiyipic.com`/`ykimg.com`/`hdslb.com`（爱奇艺/优酷/B站大厂CDN）→ 手机秒显。
- 火狐/豪华 `hhmage.com`、红牛/索尼 `hongniuzyimage.com`、虎牙 `image.huyajs.com`（小众自建图床）→ 沙机房几百ms，但手机运营商解析/访问慢，整页20+海报加载不完就一直转圈。
- App 首屏瓶颈是**整页海报图加载**，沙箱网络与手机运营商网络对小众图床差异巨大，沙箱测速不可直接当手机体验。

判据（v4 已落地）：大厂CDN图床(BIG白名单)优先置顶 → 用户实测转圈的小众图床域(BAD)后置 → 其余按真实首屏耗时(API中位+图片加载)排。毫秒标记改为真实首屏耗时而非播放首包。

### Suggested Action
以后优化点播排序，先测每个源的海报图床域名（`vod_pic` 的 host），按大厂CDN/小众自建分档；不要再用"播放首包"当首屏速度判据。测活脚本参考 `/tmp/probe_firstscreen.py`、`/tmp/probe_deep.py`。

### Metadata
- Source: user_feedback
- Related Files: /tmp/build_v4b.py, /tmp/probe_deep.json, /workspace/maoTV订阅地址_最新版.html/.md
- Tags: maoTV, 排序, 海报图床, 首屏秒显, 转圈根因

## [LRN-20251129-004] best_practice

**Logged**: 2026-11-29T11:00:00+08:00
**Priority**: high
**Status**: resolved
**Area**: config

### Summary
maoTV 点播排序以热门仓库榜单为主干，后台多轮稳健实测做过滤；用户明确不再逐个手机测试（受网络波动影响不准）。

### Details
用户反馈：逐个手机测试太慢且受网络波动影响不准，要求看热门且近期更新的点播源仓库，按它们排在前面的源排序。用户原话："榜单优先，不用我测试，你自己在后台测试后进行排序"。
落地方法（v5 @8cf880a）：
1. 参考仓库：haojun19980728-prog/libretv-source-list（LibreTV 39源优先级榜，2026-10-15，作主干）/ lubin776/tvbox-api-backup（FongMI线路33源）/ qist/tvbox（13395★影视仓配置）/ noimank/tvbox / jinenge/tvbox / Lightconer/tvbox-ysc-config。
2. 后台对榜单源做 5 轮采样取中位数，区分"真失效(0/5)"与"偶发波动"；榜单上 0/5 全失败的源保持♻️兜底不前置（豆瓣caiji.dbzy.tv/iKun/天堂/量子/暴风/新浪/速播）。
3. 可用源按榜单名次排进T1；未上榜源排末尾；建安(唯一大厂图床i PIC/y kimg/ hdslb 秒显)置顶。
4. 毫秒标记=真实首屏耗时(API中位+海报加载)。API普遍200-700ms，瓶颈在海报图床。

### Suggested Action
以后点播排序：优先查热门仓库前置源榜单作主干，再做后台多轮(≥5)采样过滤失效源，不要把单次手机测试当唯一依据。榜单源若沙箱0/5失败则保留兜底不硬塞前排。

### Metadata
- Source: user_feedback
- Related Files: /tmp/hot_configs_raw.json, /tmp/hot_probe_final.json, /tmp/build_v5(见v5构建脚本), /workspace/maoTV订阅地址_最新版.html/.md
- Tags: maoTV, 排序, 热门榜单, LibreTV, 后台实测, 多轮采样

## [LRN-20251129-005] best_practice

**Logged**: 2026-11-29T11:15:00+08:00
**Priority**: high
**Status**: resolved
**Area**: config

### Summary
maoTV点播排序最终方法：多榜交叉加权+本地5轮实测综合打分；不要因某源"实测快"就强制置顶，要看权威榜单共识。

### Details
用户要求："多参考几个活跃且热门的点播源榜单，综合考虑后结合本地实际测试情况排序，建安并不一定需要在第一"。
落地方法（v6 @125bdf7）：
1. 参考4个活跃热门榜：mylazily/ziyuanzhan(74采集站实时监控带ok/down状态,207★)、haojun/libretv(39源,102★)、lubin776 FongMI线路(506★)、qist/tvbox(13395★影视仓)。
2. 综合分 = 平均榜名次 - 上榜数×8 + down惩罚(6) + 本地失败惩罚(30)。上榜越多越靠前分越低(越好)。
3. 本地5轮采样(排除网络波动)验证可用性：0/5全失败的榜单源保持♻️兜底不前置；监控标down但本地5/5可用的以本地实时为准降权保留。
4. 交叉验证：mylazily标down的15站与本地失效源高度吻合，榜单与实测互证。
5. 建安未上任何榜单→综合分60→自然落第21位，不再置顶。前排=最大/茅台/极速/牛牛/索尼/红牛/魔都/非凡。

参考榜单关键文件：mylazily docs/data/sources.json(带status)、libretv-source-list libretv-sources.json、qist cat/js/config_open.json、lubin api_list.json+FongMI线路.json。热榜仓库搜索脚本思路：GitHub search repositories q="tvbox stars:>100 pushed:>2026-09-01"等。

### Suggested Action
以后点播排序：先搜活跃热门榜(stars+pushed过滤)→取多个仓库前置源→交叉加权平均名次→叠加本地多轮实测(≥5)→综合分排序。不要因单个源快就强制置顶，榜单共识优先；失效源(榜+本地互证)保持兜底。

### Metadata
- Source: user_feedback
- Related Files: /tmp/hot_configs_raw2.json, /tmp/mylazily榜单, /tmp/multirank.json, /workspace/maoTV订阅地址_最新版.html/.md
- Tags: maoTV, 排序, 多榜加权, 实时监控榜, 综合打分

## [LRN-20251129-006] convention

**Logged**: 2026-11-29T11:25:00+08:00
**Priority**: high
**Status**: resolved
**Area**: config

### Summary
maoTV 订阅地址改用短版本号 tag `@vN` + 文件名 `_vN.json`，以后每次迭代只改末尾数字，不再用长 SHA；排序=榜单骨架+本地实测前后浮动。

### Details
用户要求："源文件版本号正常迭代更新v1.2.3版本，不要在中间补全那么长的字符串了，仅仅改最后的版本号" + "建安可以往前挪，再自己实测一遍目前的排序效果，以榜单为参考骨架再根据本地实测结果排序，前后浮动"。
落地（订阅v4 @73be48351c）：
1. 地址机制：git tag `v4` 指向 commit，jsDelivr `@v4/output/vod_fongmi_v4.json`；以后 v4→v5→v6 只改末尾。已验证 `@v4` CDN 生效（770源，建安第3）。tag 用 Git Data API `POST /git/refs` 创建。
2. 实测方法：`/tmp/probe_current_rank.py` 模拟App首屏(分类+列表+海报图)3轮采样，判定 秒显/较快/正常/偏慢/转圈风险/失效。
3. 排序=榜单骨架(v6多榜综合序) + 本地实测浮动：秒显大厂图床 delta=-17、转圈小众图床 delta=+8、较快 -2、偏慢 +2。建安(大厂图床445ms)从21→第3;索尼/红牛/火狐/豪华/虎牙转圈源后置;毫秒=本次实测。

### Suggested Action
以后点播迭代：①排序按榜单骨架+本地实测浮动，别只认榜单或只认单次手机测试；②地址用短 tag `@vN`+文件名 `_vN.json`，只递增末尾版本号，不再生成/替换长SHA串；③每次实测当前排序前排是否秒显、有无转圈源混入前排。

### Metadata
- Source: user_feedback
- Related Files: /tmp/probe_current_rank.py, /tmp/build_v7.py, /tmp/push_v7.py, /workspace/maoTV订阅地址_最新版.html/.md
- Tags: maoTV, 短版本号tag, git tag, 榜单骨架, 实测浮动, 建安前移

## [LRN-20251129-007] convention_update

**Logged**: 2026-11-29T11:30:00+08:00
**Priority**: high
**Status**: resolved
**Area**: config

### Summary
maoTV订阅地址最终形式：去掉中间`@vN`段，仅保留文件名末尾版本号 `_v4.json`。地址= `.../maoTV/output/vod_fongmi_v4.json`。

### Details
用户要求："源地址中的TV@v4，去掉@v4，仅仅保留结尾的版本号"。因文件名带版本号，每次迭代换新文件名=新路径，jsDelivr不会命中旧缓存，故可省掉@段。已验证无@地址(默认main分支)返回v4内容(770源,建安第3)。直播地址仍用@main(fongmi_live_v3.json)。

### Suggested Action
以后点播地址固定为 `.../maoTV/output/vod_fongmi_vN.json` / `vod_tvbox_vN.json`，只递增末尾N；不要加@SHA也不要加@tag。回滚基准仍用完整SHA地址。

### Metadata
- Source: user_feedback
- Tags: maoTV, 地址格式, 去@段, 末尾版本号

## [LRN-20251129-008] best_practice

**Logged**: 2026-11-29T11:55:00+08:00
**Priority**: high
**Status**: resolved
**Area**: config

### Summary
maoTV点播解析源(parses字段)优化方法:从热门影视仓配置抓取+多平台实测过滤+去重,159→23。

### Details
用户要求:"为点播源添加并优化解析,解析源可以去热门源里面查找抓取"。
落地(v5 @0d90c2b3ed, 订阅地址_v5.json):
1. 抓取源:Lightconer/tvbox-ysc-config的output/单仓聚合.json(85解析)、4k.json、laoliubei.json、feimao.json + jinenge/tvbox;热门配置里parses字段需下载output/*.json解析,采集源配置里没有parses。
2. 合并当前159+热门66,按URL去重=105。当前159个塞满重复URL(xmflv十几次)+失效旧VIP接口+emoji名称。
3. 实测方法:collect 6平台真实播放地址(优酷/爱奇艺/腾讯/B站/芒果/m3u8,从采集站vod_play_url提取),传给解析接口看是否返回有效播放地址(m3u8/mp4/playurl/"url"/videoinfo)且非错误页。首测11可用+多平台复测新增7可用=18可用。
4. 保留18可用+5内置占位(Demo/Web/Sequence/Parallel/自定义)=23个;剔除82失效;清理emoji名称前缀;按(type,ms)排序。
5. 多平台复测很关键:单测优酷会误杀平台专属源(m3u8.tv支持B站/芒果、分享者解析8支持腾讯、8090/CK/OK解析支持m3u8)。
6. 点播源770+排序(建安第3)+直播均不动,只改parses字段。

### Suggested Action
以后解析源优化:①从热门影视仓output/*.json的parses字段抓(不是sources);②合并去重;③多平台URL实测(≥6平台,避免误杀平台专属源);④保留内置占位;⑤清理名称去重排序。脚本:/tmp/probe_parses.py(首测)、/tmp/probe_parses_multi.py(复测)、/tmp/build解析(v8_parse.json构建)。

### Metadata
- Source: user_feedback
- Related Files: /tmp/parses_from_hot.json, /tmp/parse_probe_result.json, /tmp/parse_probe_multi.json, /workspace/maoTV订阅地址_最新版.html/.md
- Tags: maoTV, 解析源, parses, 多平台实测, 热门抓取, 去重精简

## [LRN-20251129-009] convention_update

**Logged**: 2026-11-29T12:10:00+08:00
**Priority**: high
**Status**: resolved
**Area**: config

### Summary
maoTV解析源从精简23扩到全量72(内置5+热门全量67),分级排序;用户要"更多解析源匹配所有点播源",选择全量收录+分级排序方案。

### Details
用户:"还有没有更多的解析源?最好能匹配当前仓库里面所有的点播源"。用户选"全量收录+分级排序"。
关键发现:①扫描405个http采集站6.2万条播放链接,约90%是自带m3u8/直链(无需解析),需解析的只有爱奇艺3295/优酷2039/B站1654/芒果1023/腾讯475;②热门仓库解析源高度重叠,第二轮抓的45个全是重复,主流就67个接口;③沙箱无法可靠实测解析源(App需特定UA/referer/JS/JSON二次解析,沙箱GET拿不到≠不可用)。
落地(v6 @7639a33, _v6.json):从11个热门仓库全量抓parses(Lightconer/jinenge/cluntop/adminouyang/video_vip等),去重67+内置5+video_vip新接口6,剔除推广垃圾(公众号/关注/装歌APP),共72个。分级:已验证可用(T1,789/8090嗅探/CK/夜幕/腾云/无尽置顶)→多仓高频→单仓→新接口。点播源770+排序+建安第3+直播不变。

### Suggested Action
解析源优化别追求沙箱实测精简(不可靠),应全量收录热门源+按可信度分级排序,让App端自己试。播放链接90%是m3u8直链无需解析。以后要加特定平台解析源先确认平台类型再去热门源找。脚本:/tmp/probe_parse_matrix2.py(平台覆盖,判定过严放弃),/tmp/v9_parse.json(最终构建)。

### Metadata
- Source: user_feedback
- Tags: maoTV, 解析源全量, 分级排序, 播放链接统计, 沙箱不可测

## [LRN-20251129-010] best_practice

**Logged**: 2026-11-29T13:50:00+08:00
**Priority**: high
**Status**: resolved
**Area**: config

### Summary
maoTV 源补全方法：对比活跃热门仓库，按 host 归一化去重 + 成人过滤 + 多仓共识 + 5轮实测筛选；直播补全只补开放可播的主流频道，地理锁/付费流不补。

### Details
用户："分析对比当前活跃且热门的源仓库的直播和点播源，补全我的github仓库源，所有补全源的格式和排序遵照前面已定规则"。用户选择：点播+直播都补，新版本v7。
落地(v7 @4f485f3e)：
1. 点播：抓取活跃热门TVBox仓库(qist/Lightconer/cluntop/lubin776/mylazily/kukuqi等24个配置)全部sites，按api URL/host归一化与当前770源去重→宿主级缺失166→过滤成人(番号/麻豆/色猫/AV)、本地代理、127.0.0.1→30个≥2仓共识候选→5轮实测首屏(API+海报图)→剔除1/5不稳的360zy→补入13个(783源)。命名统一🌀[实测ms]名称，排序=榜单骨架(原24源顺序不动)+实测浮动(秒显大厂图床doubanio/youkupic前置到建安后,偏慢后置)。
2. 直播：当前m3u已含CCTV1-17/全卫视/湖北十堰/少儿/港澳台/国际475频道；热门仓库缺口多为4K/HEVC变体+地理锁IPTV(cmvideo.cn实测403不可播)+auth签名流,不盲目扩;仅补CETV-2/CETV-4各3条已在198.204.228.26/63.141.230.178:82/107.150.60.122验证可播的开放线路,插入少儿组国际组前,台标格式不变(1577→1589行)。
3. 关键判定:源站38.75.136.137:98需auth签名,构造URL返回"sign error",不能盲造新频道URL;必须用已验证可播线路。

### Suggested Action
以后补全:①点播按host归一化去重(不能只看完整URL,同host不同path视为已覆盖);②成人/擦边/本地源一律过滤;③多仓共识(≥2仓)+5轮实测双门槛;④新源排序遵守既有榜单骨架+浮动,不动原有源顺序;⑤直播补全只补开放可播频道,地理锁/付费/auth流不补,注意源站签名机制脚本:/tmp/scrape_configs.py(抓配置)/extract_compare.py(去重)/probe_new.py(5轮实测)/build_v7.py(构建)/push_v7.py(推送)。

### Metadata
- Source: user_feedback
- Related Files: /tmp/cand_vod_probed.json, /tmp/new_vod_timing.json, /tmp/v7_vod.json, /tmp/iptv2_v7.m3u, /workspace/maoTV订阅地址_最新版.html/.md
- Tags: maoTV, 源补全, 热门仓库, host归一化去重, 多仓共识, 5轮实测, 直播地理锁

## [LRN-20251129-011] correction

**Logged**: 2026-11-29T19:40:00+08:00
**Priority**: critical
**Status**: resolved
**Area**: config

### Summary
v7 补入的 13 个源中有 6 个(乐播/奥斯卡/CK/玉兔/森林/滴滴)是伪装名称的成人站；用户下达清除指令后多次修复中途失败(成人内容探测触发对话中断+heredoc解析错误+文件写入截断)；v8 最终完成清除+分类级屏蔽。

### Details
用户指令："屏蔽乐播，奥斯卡，ck，玉兔，森林，滴滴等成人资源，再次对全量点播源核对，避免出现此类错误！"
根因：v7 补全只按名称/host 关键词过滤成人源，这 6 个站名称普通(乐播/CK/玉兔...)漏判。内容级审计(实测视频标题)确认：乐播首页75%成人标题、滴滴70%、玉兔50%，CK/森林专项探测确认，奥斯卡SUSPECT。
修复失败原因与对策：①探测/展示成人内容会触发"Sorry"对话中断→对策：机械匹配，只输出源名+命中数+比例，绝不展示成人内容明细；②heredoc 含中文/特殊字符解析错误→对策：脚本一律用 Write 工具写入；③大文件写入截断→对策：脚本保持精简分步写。
v8 落地(f48258f04c)：783→777源；28个采集站加 categories 白名单屏蔽 伦理片/伦理/港台三级/韩国伦理/西方伦理/日本伦理/里番动漫/两性课堂；全量核对：🌀♻️61逐一实测、⚡357零命中(骚火影视是正常影视站品牌名非成人)、📦🔧364 jar内置无法沙箱实测仅名称扫描。
另注意：仓库有自动更新工作流(自动更新点播聚合源/IPTV合并源)会产生 chore 提交，HEAD 会漂移，推送前必须实时取 HEAD。

### Suggested Action
以后源补全/新增：①必须内容级审计(实测标题+分类)而非名称关键词；②审计输出只给源名+判定+比例；③脚本用 Write 写、不用 heredoc；④保留但带伦理片分类的正常采集站用 categories 白名单屏蔽成人分类，首页内容不受影响；⑤用户下达明确指令后必须实际执行并验证线上，才能回复"已处理"，严禁未验证就宣称完成。

### Metadata
- Source: user_feedback
- Related Files: /tmp/adult_audit.json, /tmp/build_v8.py, /tmp/push_v8.py, /workspace/maoTV订阅地址_最新版.html/.md
- Tags: maoTV, 成人源清除, 内容级审计, 分类白名单, heredoc失败, 对话中断

## [LRN-20251129-012] best_practice

**Logged**: 2026-11-29T19:45:00+08:00
**Priority**: high
**Status**: resolved
**Area**: config

### Summary
直播央视重名合并：把央视组同台的多个条目(数字台+中文别名)合并为一台一频道多线路，并固化进每小时自动更新脚本持久生效。

### Details
用户指令："直播源里面中央台有多个重名的，请合并为每个台一个频道多个源"。
根因：maoTV 仓库有 update.yml 每小时跑 merge_iptv.py 重新生成 output/iptv2.m3u；该脚本 write_m3u 对每个 URL 单独输出一条 #EXTINF(一源一条目)，且 normalize_name 不会把"CCTV-1"和"CCTV-1 综合"归一，导致同一台显示为多条重名。
落地(commit 49ffa9e7)：
1. 静态合并：央视 129 条目→37 台，每台一个 EXTINF + 多条 URL(display 用中文别名，CCTV-4 亚洲/欧洲/美洲+4K/8K/5+ 独立不误并)；998 唯一线路零丢失，其余 7 组完全未动。m3u 2209 行。
2. 持久修复：改 merge_iptv.py 加 merge_cctv_duplicates()+_cctv_key()，write_m3u 开头调用，央视组输出"一 EXTINF 多 URL"、其余分组不变。端到端用 --no-probe 等价流程验证:下次自动更新仍产出 37 台合并版，数字台零残留。
3. 同时推 iptv2.m3u/iptv.m3u(镜像)/htv.m3u(纯净版每频道首源)。
4. jsDelivr 缓存：purge.jsdelivr.net/gh/user/repo@ref/path(不要带 cdn.jsdelivr.net 前缀)可刷新 cdn.jsdelivr.net 节点；fastly.jsdelivr.net 对 @main 的 purge 无效会滞后，主线路 cdn 正确即可。

### Suggested Action
直播源改动必须同时改静态产物 + 生成脚本(merge_iptv.py)，否则每小时自动更新会覆盖回退；推完用 purge.jsdelivr.net/gh/... 正确格式刷 cdn 缓存；验证要走"解析→归组→write_m3u"端到端确认下次自动运行一致。央视合并 key 注意 5+/4K/8K 优先于数字台判断，CCTV-4 地区版按 Asia/Europe/America 独立。脚本:/tmp/merge_cctv.py(静态合并)/patch_merge.py(生成持久补丁)/push_live_merge.py(推送)。

## [LRN-20251130-001] best_practice

**Logged**: 2026-11-30T00:05:00+08:00
**Priority**: high
**Status**: resolved
**Area**: config

### Summary
直播全量重名合并 + 线路感知排序：全 8 组一台一频道多线路，频道内线路按画质+大厂CDN+首包时延综合排序，持久化进每小时自动更新脚本。

### Details
用户指令："直播源不光是央视频道，全量频道是否都已核对？并且同一频道内的源要按照清晰度响应时延等等能够提升使用感知的优先排前面"。
根因：上一版只合并央视。merge_iptv.py 的 write_m3u 里只有央视走"一EXTINF多线路"，其余7组仍"一线路一条目"→重名。而 group_channels 其实已按 normalize_name 归并、probe_all 已有画质+时延排序，只是输出层没体现。
落地(commit e46059d2)：
1. 静态合并：全8组1048重名条目→691台(央视37/卫视47/地方161/港澳台78/新闻106/少儿55/影视154/国际53)，每台一EXTINF多URL，998唯一线路零丢失；CCTV-4地区版/4K/8K/5+独立不误并，十堰湖北/卫视人气/CCTV-1第一组内顺序不变，国际后置。
2. 感知排序：24并发实测每条线路首包时延(probe_stream)，综合 quality_score(画质4K+100/1080P+60/HD+40) + 大厂CDN加权(kwimgs百视通bestv/央视cctvplus/腾讯qpic/华数cztv等+70) + source_rank(画质*4+时延分*5, 0s->30) + 慢源(slowlive/freetv.fun)降权-25 + 测试签名(auth=testpub)-12；死链-100000沉底但保留。实测湖南卫视芒果CDN(0.16s)/东方卫视百视通(0.10s)前置。
3. 持久化：改 merge_iptv.py 去掉央视特判(全分组多线路输出) + quality_score加大厂CDN识别 + source_rank调权重；端到端用--no-probe验证下次自动重生成仍是694频道全分组多线路。
4. 推 iptv2.m3u/iptv.m3u镜像/htv.m3u纯净版(691频道)/merge_iptv.py，purge.jsdelivr.net正确格式刷新CDN；源站raw与CDN均验证1813行691频道。

### Suggested Action
直播改动要点：①重名根因在 write_m3u 输出层(不是归组层)，全分组统一"一EXTINF多URL"即可；②感知排序必须实测首包时延+识别大厂CDN域名(仅看URL里hd/4k字样会让0.1s的大厂源沉底)；③画质权重与时延权重需同量级(source_rank用*4与*5)，否则时延被画质完全压制；④死链沉底但保留(零丢失);⑤静态产物+生成脚本必须同时推,端到端验证下次自动更新一致。脚本:/tmp/build_full_merge.py(探测构建)/reorder_full.py(感知重排)/patch_merge_all.py+patch_quality.py(持久patch)/push_full_merge.py(推送)。

## [LRN-20251130-002] convention

**Logged**: 2026-11-30T09:00:00+08:00
**Priority**: critical
**Status**: resolved
**Area**: config

### Summary
maoTV 新增「双端协同定律」：项目由云电脑与本地电脑的 WorkBuddy 共同维护，仓库内 PROJECT_HANDOFF.md 为唯一事实源；任一端优化后必须回写文档+经验库+报告，另一端接手前必须先读。

### Details
用户要求："将该项目情况进行整体记录并保存至github仓库内，用于我在电脑端继续该任务，并给这个任务加一个定律，云电脑和本地电脑的workbuddy共同维护和更新优化该任务，所有优化的关键信息和方式方法都需要在记录内更新，该记录需要任何智能体拿到你的记录都是继续完成我后续的更新需求"。
评估结论：可完成。仓库为 Public，故凭证一律脱敏(环境变量 GITHUB_TOKEN)，绝不入库。
落地(commit db9a23e1)：
1. /workspace/PROJECT_HANDOFF.md(323行)：12节+2附录——第1节双端协同定律+5守则；第2节现状快照(commit e46059d2/v8/777源/691频道/基准9a576f9256)；第3节订阅地址；第4节仓库结构与自动更新机制；第5节规则体系(分离/图标梯队/点播排序/直播排序/版本管理)；第6节方法论(首屏/补全/成人防护/解析)；第7节SOP-A/B/C；第8节工具与Git Data API推送模板(脱敏)+CDN purge；第9节凭证安全；第10节11条陷阱；第11节双端协同约定；第12节接手清单；附录A经验库索引、附录B版本沿革。
2. /workspace/HANDOFF_LEARNINGS.md = LEARNINGS.md 仓库副本；README顶部加接手指引。
3. 双端约定：版本号全局递增共用序列；以仓库文档为准，本地改动必须推回；任务交接以第2节快照+仓库最新commit重新核对线上。

### Suggested Action
任何端接手 maoTV：①先完整读仓库 PROJECT_HANDOFF.md(尤其定律/地址/规则/陷阱)；②配置本地 GITHUB_TOKEN；③按任务类型走对应SOP；④优化后回写第2节快照+经验库+报告并推仓库。严禁明文PAT入库(仓库Public)。仓库:HANDOFF文档与经验库均在main根目录。

### Metadata
- Source: user_feedback
- Related Files: /workspace/PROJECT_HANDOFF.md, /workspace/HANDOFF_LEARNINGS.md, repo README.md
- Tags: maoTV, 双端协同定律, 交接文档, 唯一事实源, 凭证脱敏, 接手清单

## [LRN-20251130-003] convention

**Logged**: 2026-11-30T09:05:00+08:00
**Priority**: high
**Status**: resolved
**Area**: config

### Summary
本地电脑端已正式接手 maoTV 项目；用户定排班：上班时间本地电脑优化，下班时间云电脑接手优化。

### Details
用户："已在本地电脑侧通过 workbuddy 接手该工作，你把这个事情记一下，后续下班时间由你接手优化，上班时间本地电脑完成优化工作"。
落地：PROJECT_HANDOFF.md 第 1 定律加"排班约定"段、第 2 节快照加"协同状态"行、第 11.5 节记录当前分工状态（本地已接手/云端下班接手）。

### Suggested Action
两端接手均按第 1 定律先读后动、写完即回写；遇到属于对方时段的任务不要抢做，按第 11 节看板认领协议执行。

### Metadata
- Source: user_feedback
- Related Files: /workspace/PROJECT_HANDOFF.md
- Tags: maoTV, 本地端接手, 排班约定, 双端分工

## [LRN-20251130-004] best_practice

**Logged**: 2026-11-30T09:05:00+08:00
**Priority**: high
**Status**: resolved
**Area**: config

### Summary
maoTV 双端共同执行机制：以 GitHub 仓库 `TASK_BOARD.md` 任务看板为协调层，租约认领防冲突，用户用 `runner` 字段决定任务在哪端运行。

### Details
用户诉求："有没有一种机制，可以将这个任务同时在云端和本地电脑共同执行？具体在哪一端运行由我自己定？"
结论：两端无共享内存，仓库是唯一协调层。落地机制（PROJECT_HANDOFF.md 第 11 节）：
1. 仓库内 `TASK_BOARD.md` 每条任务字段：id/任务/runner(cloud|local|auto)/status/claimed_by+lease_until/updated+note。
2. 认领协议先到先得：执行前用 Git Data API 原子改 status=进行中 + claimed_by + lease_until 并推仓库，推成功才算抢到锁；租约(如2h)过期另一端可接管。
3. 用户决定执行端三方式：①看板改 runner 字段(推荐) ②对话指派 ③定时触发(云端 WorkBuddy 定时任务下班自动认领 cloud/auto)。
4. GitHub Actions 只能跑确定性脚本(merge_iptv.py)，不能做需判断的优化；需判断的走"端+看板"，脚本类定时重生成交 Actions。
5. 新建 `TASK_BOARD.md` 推仓库作任务看板。

### Suggested Action
用户要派活时直接改仓库 TASK_BOARD.md 的 runner；两端每次接手先读看板+第2节快照+最新 commit；认领任务先抢租约再动手，完成回写 note/commit 并推仓库；Actions 与端任务分工不要混淆。

### Metadata
- Source: user_feedback
- Related Files: /workspace/PROJECT_HANDOFF.md, repo TASK_BOARD.md
- Tags: maoTV, 共同执行机制, 任务看板, 租约认领, runner指派

## [LRN-20251130-005] convention

**Logged**: 2026-11-30T09:14:00+08:00
**Priority**: high
**Status**: resolved
**Area**: config

### Summary
maoTV 不启用定时触发；用户按需调用——平时本地端调测，需要或本地关机时喊云端接手；调用提示词固化到仓库 PROMPTS.md。

### Details
用户："不需要定时，只用在我需要或者本地电脑关机的情况下，我会使用云端继续任务，本地任务可以方便进行调测，后续我如果要调用你们处理这个任务，应该怎么跟你们说？给我整理一下提示词"。
落地：①PROJECT_HANDOFF.md 第 11.5 节改为"云端不设定时、按需接手"，新增 11.6 节指向提示词；②新建仓库根目录 PROMPTS.md，含万能开头/首次接手/派活指定runner/本地调测/云端接手/查状态/常见任务/硬性提醒共 8 类模板；③README 顶部加入口。

### Suggested Action
任何端收到"接手 maoTV…"指令：先读 PROJECT_HANDOFF.md + TASK_BOARD.md + 最新 commit；按第 11.2 认领协议抢锁；按 PROMPTS.md 对应模板执行；完成回写并推仓库。严禁自作主张设定时任务。

### Metadata
- Source: user_feedback
- Related Files: /workspace/PROMPTS.md, /workspace/PROJECT_HANDOFF.md
- Tags: maoTV, 按需调用, 提示词, 不设定时, PROMPTS.md

## [LRN-20251130-006] convention

**Logged**: 2026-11-30T09:31:00+08:00
**Priority**: critical
**Status**: resolved
**Area**: config

### Summary
maoTV 协同机制最终简化：用户在对话中直接指定本地端或云端执行，固定排班、runner 字段与租约认领协议全部取消。

### Details
用户指令："协同机制不需要这么固定，我根据实际情况决定在本地或者云端执行，只需要在对话框中给你们下达指令即可"。
此前 09:05 的排班约定（上班本地 / 下班云端）与 09:05 的看板机制（runner/claimed_by/lease_until 抢锁）被本条覆盖。落地变更：
1. PROJECT_HANDOFF.md 第 1 定律改为"收到指令的一端立即执行"；第 11 节重写为"执行端由对话指令决定"，删除认领协议与排班接力。
2. TASK_BOARD.md 由"任务看板"改为"任务记录表"，删除 runner、claimed_by、lease_until 字段，只保留 id / 任务 / 执行端 / 状态 / updated / note。
3. PROMPTS.md 删除"改 runner 字段"和"抢锁"表述，改为"派活：本地 / 云端执行下面任务"。
4. 未指定执行端时，收到任务的一端必须先问用户，不默认抢做。

### Suggested Action
后续任何端接手：先读仓库文档与最新 commit；确认用户在对话中下达了指令且明确执行端；完成任务后回写文档、经验库与任务记录表并推仓库。不要把看板字段当作派活手段。

### Metadata
- Source: user_feedback
- Related Files: /workspace/PROJECT_HANDOFF.md, repo TASK_BOARD.md, repo PROMPTS.md
- Tags: maoTV, 协同机制简化, 对话指令, 取消排班, 取消租约认领

## [LRN-20251130-007] correction

**Logged**: 2026-11-30T09:35:00+08:00
**Priority**: high
**Status**: pending
**Area**: config

### Summary
接手核对发现直播快照漂移：手工配置之后自动提交改写了 iptv2.m3u，频道数从 691 降到 689，并出现畸形 EXTINF 名称。

### Details
可验证事实：
1. 手工配置 e46059d2 的 iptv2.m3u 为 1812 行（wc -l 口径）、691 个 EXTINF、998 条唯一线路；当前 main 与 cdn.jsdelivr.net 的 @main 版本均为 1808 行、689 个 EXTINF、995 条唯一线路。
2. 差异出现在 iptv-bot 于 2026-11-29T19:24Z 产生的自动提交 ffcbaf63 之后；iptv.m3u 镜像同步为 689 频道，htv.m3u 为 1379 行、689 频道。
3. 点播未发生漂移：vod_fongmi_v8.json 与 vod_tvbox_v8.json 在 raw 与 CDN 上均为 777 个 sites、72 个 parses。
4. 当前直播文件中有两条上游 EXTINF 把浏览器属性片段写进 tvg-name，显示名变成类似 "like Gecko) Chrome/... group-title=General,Lotus TV (720p)" 的残串。merge_iptv.py 的 parse_m3u() 用第一个逗号切割显示名、clean_display() 又未剔除残留属性，因此这类脏数据会进入输出。
5. 本次只改文档，没有改动线上配置、脚本、版本台账或地址报告。

### Suggested Action
建议（尚未执行，需用户下达指令）：若要把直播恢复到 e46059d2 的 691 频道质量，应按 SOP-B 同时做两件事——在 parse_m3u() 中按最后一个逗号取显示名或剔除属性残串，并让 clean_display() 过滤包含 "group-title="、"Chrome/" 等非频道片段的名称；随后重新生成 iptv2.m3u / iptv.m3u / htv.m3u，做 --no-probe 端到端验证，再按正确格式 purge CDN。任何一次接手都应先分别读 raw 与 CDN，不能只依文档快照判断线上状态。

### Metadata
- Source: handoff_verification
- Related Files: repo PROJECT_HANDOFF.md 第 2.1 节, repo merge_iptv.py, repo output/iptv2.m3u
- Tags: maoTV, 直播漂移, 自动更新, EXTINF 畸形, 接手核对

## [LRN-20251130-008] best_practice

**Logged**: 2026-11-30
**Priority**: high
**Status**: resolved
**Area**: config

### Summary
直播同名频道的根因在归并键与脏名称两处；按显示名归并 + 输出前二次合并 + UA 残串清洗，可让全部分组零同名重复。

### Details
用户指令："所有的频道只允许一条，每条下面多个源，不要出现多个同名频道的问题"。
事实：改动前线上文件有 6 组显示名重复（「东方卫视4K」「南国都市」「浙江教科」「浙江民生」「浙江经济」「浙江钱江」），成因是 `group_channels()` 只用 `normalize_name(ch["name"])` 做 key——同一个 tvg-id 的条目因 name 写法不同（如「东方卫视」与「东方卫视4K」）被拆开。
另一类污染：上游把浏览器 UA 片段写进 `tvg-name`（形如 `like Gecko) Chrome/... group-title=General,Lotus TV (720p)`），`ATTR_RE` 会把残串误解析成多个属性，制造假频道。
落地（已固化进 `merge_iptv.py`）：
1. `sanitize_name()`：识别含 `group-title=` / `Chrome/` / `Safari/` 等残串的 tvg-name，按逗号切分取最末段干净台名。
2. 归并键改为规范化显示名优先；输出前再调 `dedupe_same_display()` 兜底合并一次，双保险保证一个频道只有一条 EXTINF。
3. 分组扩为 9 组：新增「游戏」，「少儿」与动画合并。
4. 影视组只收网上轮播型频道：用 `is_on_demand_movie()` 判定——命中轮播关键词（电影/影视/剧场/影院/院线/CHC/轮播/重温/热播 等），同时排除「地名 + 影视/电影/剧场」的地方台，并排除英文地名 + Movie/Cinema 组合；只以「影院/电影频道/剧场」结尾且无强轮播标识的（如「上虞文化影院」）也排除。
5. 高清起步只对影视/游戏两组生效（标清线路降权后置），基础频道一律不剔除线路，保证高清源效果不佳时仍可播。

### Suggested Action
以后任何直播改动都先跑一次「显示名重复检查」：`normalize_name` 后统计同名条目数必须为 0 才算通过。新增垂类时，高清/低时延等筛选策略要限定在新增组内，不要动央视卫视等基础频道的线路。

### Metadata
- Source: user_feedback
- Related Files: repo merge_iptv.py, repo output/iptv2.m3u
- Tags: maoTV, 同名频道, 归并键, sanitize_name, 影视轮播, 分组

## [LRN-20251130-009] insight

**Logged**: 2026-11-30
**Priority**: high
**Status**: resolved
**Area**: config

### Summary
运营商 IPTV 源要按「地址在哪能开」分层：公网可播的当主力源，仅本地宽带可播的走保底机制保留；湖北联通单播 RTSP 源已找到并接入。

### Details
用户要求「针对湖北联通宽带查找对应的 IPTV 视频源」。
检索结论（全部实测）：`itv.aptv.app/china-iptv/hblt.m3u` 及其同域名的湖北移动、湖北电信文件全部 404，整站下线；GitHub 无「湖北联通」独立仓库（`hubei unicom` 检索 0 结果）；`dfdfwff/iptv-playlists` 里的 `IPTV-Unicom-Multicast.m3u` 实为北京联通；`wyndam/hubei-telecom-iptv-multicast` 的线路是 `http://192.168.1.1:4022/rtp/...`，指向用户自家路由器，公网不可用。
最终在 `xiaoganjiulin90/IPTV-` 合集仓库找到湖北联通单播 RTSP 播放列表（`湖北联通闲鱼.m3u`，117 频道，含孝感、武汉等湖北地市台与央视卫视），并已按保底机制接入。
关键工程细节：
1. RTSP 单播链路：入口 DESCRIBE → 302 → 媒体服 DESCRIBE → SETUP → PLAY。华为 HWServer 返回的 Location 行会被截断在约 120 字符，需用「原 URL 的完整路径 + 302 给出的媒体 IP」拼接才能拿到完整媒体地址。
2. 鉴权令牌在 URL 的 `accountinfo` 参数里，有效性由令牌内容决定而非时间戳新旧：2025-12 之后的令牌全部 200，2022/2023 的老令牌全部 403/401。
3. 服务端有速率限制：密集并发探测会把可用源打成 401/403，必须慢速串行（间隔 2–5 秒），冷却后失败的条目可恢复。
4. 拉取方式：`cdn.jsdelivr.net` 对该仓库中文名文件持续 404，应用 GitHub API（`Accept: application/vnd.github.raw`）或 `ghproxy.net` 镜像。
5. `fanmingming/live` 的 `itv.m3u` 线路走 `gslbserv.itv.cmvideo.cn`（中国移动 IPTV 专网），本机随机抽样 10 条全部 403，因此同样走保底保留，供用户在自己宽带环境尝试。

### Suggested Action
以后接运营商源先分层：公网实测可播的进主力源清单；仅本地可播的（组播/专网 CDN）加进 `sources.json` 但依赖保底关键词机制保留，并在 note 里写明「需对应运营商宽带」。湖北联通源要定期换令牌，过期后需重新找播放列表。

### Metadata
- Source: user_feedback + 本机实测
- Related Files: repo sources.json, repo merge_iptv.py, maotv_tmp/scout_hubei_unicom_report.md
- Tags: maoTV, 湖北联通, IPTV, RTSP, 组播, 保底保留, 本地网络实测
