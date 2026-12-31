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

## [LRN-20251130-006] best_practice

**Logged**: 2026-11-30T12:14:00+08:00
**Priority**: high
**Status**: resolved
**Area**: config

### Summary
maoTV 新增「任务完成输出文件清单」OUTPUT_CHECKLIST.md，供云端/本地端对照执行，避免漏产出文件。

### Details
用户："把任务完成后需要输出文件的说明给我一份，我让本地电脑对照执行"。
落地：新建仓库根目录 OUTPUT_CHECKLIST.md：①必产出文件总表 9 项（线上点播/直播配置、merge_iptv.py、版本台账、HTML+MD 报告、交接文档、经验库、任务看板、README）；②按任务类型差异（点播/直播/回滚/纯文档）；③命名路径规范易错点表；④DoD 勾选清单（回复完成前逐项打勾）；⑤验证方法命令；⑥6 条常见漏项。PROJECT_HANDOFF.md 第 12 节加入口。

### Suggested Action
任何端完成 maoTV 任务后，先过 OUTPUT_CHECKLIST.md 的 DoD 勾选清单，确认 9 类必产出文件（按任务类型）齐全、仓库与本地一致，再回复"完成"。直播改动务必静态+脚本同时改。

### Metadata
- Source: user_feedback
- Related Files: /workspace/OUTPUT_CHECKLIST.md, /workspace/PROJECT_HANDOFF.md
- Tags: maoTV, 输出文件清单, DoD, 交付核验, OUTPUT_CHECKLIST

## [LRN-20251130-007] correction

**Logged**: 2026-11-30T12:17:00+08:00
**Priority**: high
**Status**: resolved
**Area**: config

### Summary
用户澄清："任务完成后输出文件"实际指"任务完成后必须把新版订阅地址报给用户"。新建 ADDRESS_OUTPUT.md 规范此交付动作。

### Details
用户纠正上一轮理解偏差："我的意思是任务完成后需要给我输出新版的地址这个事情"。
关键认知：这是任务最后一步交付动作，不是文件清单。落地 ADDRESS_OUTPUT.md：①何时输出（点播出新vN/回滚必须报新地址；直播地址不变但汇报列4个供确认；纯文档变更说明未改即可）；②输出哪4个地址（FongMi/TVBox 各直播+点播，直播固定@main v3，点播仅递增末尾vN不加@SHA/@tag）；③回复格式模板；④报地址前4件事（CDN验证/purge/HTML+MD同步/回写快照）；⑤7条常见错误；⑥本地端执行要点（完成即主动报，不等用户问）。PROJECT_HANDOFF.md 第3节加入口。

### Suggested Action
任何端完成 maoTV 任务后最后一步：按 ADDRESS_OUTPUT.md 模板主动把新版地址发给用户——点播报新vN地址、直播列4个供确认、明确当前有效+作废地址、CDN验证后再报、HTML/MD两份同步。不要等用户来问，也不要只报点播漏直播。

### Metadata
- Source: user_feedback
- Related Files: /workspace/ADDRESS_OUTPUT.md, /workspace/PROJECT_HANDOFF.md
- Tags: maoTV, 新版地址输出, 交付动作, 订阅地址, ADDRESS_OUTPUT

## [LRN-20251130-010] insight

**Logged**: 2026-11-30
**Priority**: high
**Status**: resolved
**Area**: config

### Summary
运营商 IPTV 源要按「协议能否被解析器接收」和「地址在哪能开」两层筛选；RTSP 源对 m3u 聚合器是零贡献，湖北的正确解法是找公网直连的 HLS 平台。

### Details
用户指令："把湖北联通 RTSP 源换成能直接播的"。
根因：`merge_iptv.py` 的 `parse_m3u()` 只接受 `http://` / `https://`，`rtsp://` 与 `rtp://` 线路被静默丢弃。所谓「湖北联通源」117 频道里 108 条是 RTSP，9 条 HTTP 又全部失效，对产物实际零贡献——之前它还占着一个源位却从未生效。
最终解法（湖北广电 IPTV 公网直连 HLS）：
- 地址形态 `http://120.40.39.246:352/newlive/live/hls/<频道号>/live.m3u8`，本机实测 37/37 全部可播，首包 100–450ms。
- 频道号→名称映射用两处独立来源交叉验证：`best-fan/iptv-sources` 的 `cn_all.m3u8`（CCTV6=7、CCTV10=11、CCTV11=12、CCTV14=15、广东卫视=34、黑龙江卫视=38）与公开的「湖北IPTV(长江云TV)武汉移动版频道一览」编号体系完全吻合；不同频道号的 TS 分片哈希互不相同，可排除「同一路不同号」。
- 同类省台可复用该思路：先找省广电 IPTV 平台的 hls 路径模式，再用各地台自建 CDN（`liveplay.ycrmt.cn`、`stream.jmtv.com.cn`、`p8.vzan.com`、`ls.qingting.fm`）补齐地市台。
- 失效路径记录：`auth_key` 首段是过期时间戳（如 1640966399 = 2021-12-31），过期即 403，且 md5 含服务端密钥无法本地重算；`*.live.cjyun.org` 泛解析子域名已整体失效；`39.135.x.x` 是移动省网内网 IP，公网超时。

### Suggested Action
以后接运营商源先问两件事：①协议是不是 http/https（否则解析器直接丢）②地址是不是公网可直连（内网 IP 只能本省宽带用）。优先找「省台 IPTV 平台的 hls 路径 + 地市台自建 CDN」，而不是找运营商的组播/单播播放列表。对公网可播性有疑问时，一律用本机 `Invoke-WebRequest` 或 urllib 逐条探测首包，不要只看「能不能拉下 m3u 文件」。

### Metadata
- Source: user_feedback + 本机实测
- Related Files: repo sources/hubei_guangdian.m3u, repo sources.json, repo merge_iptv.py
- Tags: maoTV, 湖北联通, IPTV, RTSP零贡献, HLS直连, 频道号映射, 本地网络实测

## [LRN-20251130-011] best_practice

**Logged**: 2026-11-30
**Priority**: medium
**Status**: resolved
**Area**: config

### Summary
直播源文件应放仓库 `sources/` 目录由 jsDelivr 镜像分发，并给 `fetch_source()` 配多地址回退，避免 CDN 抖动导致整源消失。

### Details
问题：新建的源文件若只放在本地，订阅端拉不到；只配一个 CDN 地址时，一次 SSL 握手超时就会让该源整轮消失（实测 `game-roundup` 在一次生成中拉取失败，游戏组从 9 个掉到 2 个）。
落地：
1. 新增 `sources/` 目录存放自建源清单（`hubei_guangdian.m3u`、`game_roundup.m3u`），由 `raw.githubusercontent.com` 与 `cdn.jsdelivr.net` 双地址分发。
2. `fetch_source()` 改为支持 `urls` 数组：主地址 `url` 失败或返回空内容时依次尝试备用地址，全部失败才判定该源失败；`sources.json` 里两个新源各配 2 个地址。
3. 注意：`raw.githubusercontent.com` 在部分网络下会 502（沙箱代理问题），jsDelivr 更稳，故以 jsDelivr 为主地址、raw 为备用。

### Suggested Action
任何自建源清单都提交进 `sources/` 目录并在 `sources.json` 配至少两个地址；生成后核对「该源拉取到的频道数」是否与预期一致，若为 0 先查地址可达性再查分类规则。

### Metadata
- Source: handoff_verification
- Related Files: repo sources/, repo sources.json, repo merge_iptv.py
- Tags: maoTV, 源托管, jsDelivr, 多地址回退, CDN抖动

## [LRN-20251130-012] insight

**Logged**: 2026-11-30
**Priority**: high
**Status**: resolved
**Area**: config

### Summary
海阔视界 v2 口令可以批量解码并逐项评估可移植性，但只有纯 REST API 型规则适合改成 TVBox drpy 源；依赖 `hiker://`、`x5_webview`、`evalPrivateJS` 的规则不能移植。

### Details
用户给出微信目录 9 个 TXT，要求按此前网飞猫的方法改造为 TVBox 点播源。9 个文件全部是 `￥home_rule_v2￥base64://@名称@<base64>` 格式，base64 解码后均为合法 JSON（3,311 至 1,038,585 字符）。逐项扫描技术标记后分类：
- 金牌：纯 REST API + CryptoJS 签名，无海阔专有运行时依赖，可完整移植。
- 瓜子影视：唯一模块是 `evalPrivateJS("密文")`，需应用内置私钥，本机无法解。
- 影猫仓库、影视合集：依赖 `x5_webview_single` 和 `hiker://page/` 页面栈，TVBox drpy 无对应能力。
- 青豆剧场：37 页、100 万字符，含网盘登录、弹幕、AI 接口，不可移植。
- 123TV：首页 URL 实测 404，且依赖 `lazyRule`。
- 聚阅 / 聚阅v1：依赖多个 GitHub 镜像动态加载外部 JS。
- 枫叶4K影院：自包含网页抓取，理论可移植，但需把 `pdfa/pdfh/pd` 映射为 drpy `jsp.*` 并处理反爬盾。
金牌按 qist/tvbox 主流写法重写为 `js:` 字符串模板 + `setResult(d)` + 全局 `VOD`，签名 `SHA1(MD5(query+key+t))` 原样保留。本机实测分类 30 条、详情取剧集、lazy 取真实 m3u8；用户 TVBoxOSC 真机确认正常。

### Suggested Action
批量处理小程序口令时，先解码并扫描技术标记做可移植性分类，再动手改写。不要对 `evalPrivateJS` 或 `x5_webview` 类规则浪费时间。移植 drpy 时坚持 `js:` 字符串模板写法，`async function` + `return` 在 TVBox js1 引擎不被识别。

### Metadata
- Source: 用户任务 + 本机实测 + 真机反馈
- Related Files: repo drpy/jinpai.js, repo drpy/JINPAI_README.md, local work/rules/改造报告.md
- Tags: maoTV, 海阔视界, v2口令, drpy, 金牌, 可移植性分类

## [LRN-20251130-013] best_practice

**Logged**: 2026-11-30
**Priority**: high
**Status**: resolved
**Area**: delivery

### Summary
jsDelivr 对新推送文件有索引延迟、对已缓存文件 purge 可能返回旧版本；诊断"配置无法解析"时必须先用 raw 源站交叉验证，不要反复改配置内容。

### Details
用户 TVBoxOSC 反复报"配置无法解析"和"站点空白"。排查链条：
1. 三个订阅地址（jsdelivr / raw / fastly）本机均 HTTP 200 且返回合法 JSON，排除语法问题。
2. 关键误判：曾根据错误回答认为"主配置也不能用"，把方向带偏到 drpy 配置；用户后来澄清主配置正常，问题才锁定回订阅地址层。
3. 实测发现：新推送的 `test_simple.json` 在 raw 源站 HTTP 200、合法 JSON，但 jsdelivr 返回 404 持续超过 15 秒，purge 无效（文件尚未被索引）；已缓存的主配置地址 purge 后仍返回旧的 1104 站点版本，而 raw 源站已是 1106 站点。
4. 用户真机用 `gh-proxy.org` 代理的 raw 地址后，金牌站点正常，证明问题在 CDN 层而非脚本层。

### Suggested Action
推送新配置后，先用 raw 源站确认文件内容，再查 jsdelivr。新文件索引延迟期间不要反复改配置；必要时给用户 gh-proxy 代理 raw 地址作为即时验证入口。诊断 TVBox 问题前，务必先确认"原有主配置是否正常"这一基准，避免把 App/网络/CDN 问题误判为配置问题。

### Metadata
- Source: 真机排错 + 本机实测
- Related Files: repo drpy/, repo output/vod_tvbox_v9.json
- Tags: maoTV, jsDelivr, CDN缓存, 配置解析失败, 排错方法

## [LRN-20251130-014] insight

**Logged**: 2026-11-30
**Priority**: high
**Status**: in_progress
**Area**: config

### Summary
drpy 脚本处理二进制加密响应时，必须用引擎原生 `toBase64: true`，不能假设 `request` 返回 hex 文本；同时要显式清空 `Referer`，否则引擎自动注入的 Referer 可能触发服务端反爬。

### Details
网飞猫小程序改造成 drpy 后，本机沙箱能取到数据，但用户 TVBoxOSC 真机反馈服务端反爬、无法获取。排查发现两处根因：
1. 原海阔规则用 `fetch(..., {toHex:true})` 拿到 hex 字符串再 AES 解密；drpy 的 `request` 返回 `res.content`，二进制响应在真机里不是 hex 文本，按 hex 解析必然失败。drpy 引擎原生支持 `obj.toBase64`（实现为 `obj.buffer=2`），传入后返回 base64 字符串，用 CryptoJS 直接解密即可。
2. drpy 的 `request` 会自动注入 `Referer: getHome(url)`，而原规则请求头里完全没有 Referer。显式传 `"Referer": ""` 可阻止注入，让请求头更贴近原 APP。
3. 另需保留小写 `user-agent`：引擎检测 `keys.includes("user-agent")`，只要存在就不会注入浏览器 UA。同时补大写 `User-Agent` 双写以防底层覆盖。
4. 解密兼容函数 `wfmDecrypt` 改为 mode 参数（base64/hex/auto），auto 先试 base64 再试 hex；校验解密结果必须是可读文本（无 `\ufffd`、无控制字符），不能强制要求含 `{`，否则 DoH 的 TXT 解密（CSV 文本）会被误判失败。

本机验证：`toBase64` 方案下推荐 21 条、详情取到 m3u8。新增独立测试配置 `drpy/test_wfm2.json`，不影响已正常的金牌 v9。

### Suggested Action
移植任何返回二进制密文的海阔接口时，一律用 `toBase64: true` 而非假设 hex；解密用兼容函数自动识别编码。请求头尽量逐字段复刻原规则，并显式清空引擎自动注入的 Referer。真机被反爬而本机正常时，优先比对两边实际发出的请求头差异。

### Metadata
- Source: 真机反馈 + 引擎源码核查 + 本机实测
- Related Files: repo drpy/wangfeimao.js, repo drpy/test_wfm2.json
- Tags: maoTV, 网飞猫, toBase64, 反爬, Referer, drpy

## [LRN-20251130-015] convention

**Logged**: 2026-11-30 23:35
**Priority**: high
**Status**: resolved
**Area**: config

### Summary
云端接手时必须以 GitHub API contents 端点的线上真实状态为准校正文档快照——交接文档快照会滞后于本地端实际推送（本次滞后到 commit e46059d2/v8，实际已 c5d7d80d/v9 点播+v4 直播）。

### Details
用户指令"接手 maotv 优化工作，先阅读仓库进度再开始工作"。按接手清单第一步核对发现多处文档与线上不一致：PROJECT_HANDOFF 快照写 `e46059d2`、点播 v8、直播 v3/691 台；地址报告写点播 v8；LIVE_ADDRESSES 写 v8/commit f738c177。而 API 实时核对真实状态：HEAD `c5d7d80d75c7`、点播 v9（778 源/72 解析）、直播 v4（713 频道/2749 线路，`fongmi_live_v4.json`→`iptv2_v4.m3u`）。
校正方法：①API `/git/ref/heads/main` 取真实 HEAD；②`/contents/output` 列文件名确认 v9/v4 存在；③下载 v9 JSON 数 sites/parses、v4 m3u 数 EXTINF/URL；④据此逐项改文档，线上配置一律不动。
另发现机制文档漂移：TASK_BOARD 第 4 行按用户 09:31 指令已取消固定排班/runner/租约协议，但 PROJECT_HANDOFF 第 1/11 节仍写旧机制——本次聚焦快照对齐未改，列为待办。

### Suggested Action
任何端接手 maoTV 第一步：先用 GitHub API contents 端点核对线上真实 HEAD/版本号/源数/频道数，不要相信交接文档里的快照数字（会滞后）；不一致时以线上为准校正文档再动手。下载 JSON/m3u 实际计数，不要凭记忆。校正文档不动线上配置。

### Metadata
- Source: 云端接手核对
- Related Files: repo PROJECT_HANDOFF.md, LIVE_ADDRESSES.md, output/maoTV订阅地址_最新版.md/.html
- Tags: maoTV, 快照对齐, 接手核对, API实时状态, 文档漂移

## [LRN-20251130-016] best_practice
### Context
用户 2026-11-30 深夜下达 8 点优化要求（点播豆瓣第一定律恢复 + 直播东森假源/凤凰提前/去国外源/影视综艺改名+KPL前置），并强调"参考上一版优化办法，全量拉到云电脑实际跑一下，看能否显示、显示效果、需要显示时间，再据此调整排序"。

### Details
1. **豆瓣第一定律**：点播 v9 把金牌 drpy 放 sites[0] 违规。v10 交换 sites[0]/[1] 恢复豆瓣 jar 第一、金牌第二，其余 776 源完全不动（用 JSON dump indent=2 保持格式，全文件 diff 仅 22 行=两条站点交换）。教训：金牌并入时不应挤占豆瓣首位，二者可并存但豆瓣必须第一。
2. **直播假源必须抓帧实证**：用户反馈"东森新闻实际是歌曲视频"属实——ffprobe 显示 h264/1080P 可播，但 ffmpeg 抓首帧证实是"车载DJ舞曲/美女热舞"及 NO SIGNAL 占位图。**仅靠 ffprobe 能解码无法判断内容真伪，必须抓帧看图**。据此移除该频道。
3. **云端在境外测境内源大量连不上是正常的**：全量拉 26 源得 12186 频道，但 ffprobe 探测仅 5/31 目标线路 OK（境内 IP 源境外不可达）。脚本已有 keep_alive_keywords 保底机制。判源真伪/优劣以抓帧实证 + 线路数 + 台名规范度为准，不能因云端连不上就删境内源。
4. **KPL 真源定位**：`https://live.metshop.top/huya/660002` 抓帧证实是真实王者荣耀 KPL 赛事（重庆狼队 vs 老姜加油瓷），1080P/2.5s 首包，云端可播；而 `live.iill.top/*` 的 KPL 线路全部探测失败（JS 挑战页）。新增 KPL 用 metshop 源。
5. **直播 v4/v5 是手工静态快照，不在自动工作流链路内**：`update.yml` 每小时生成的是 `iptv2.m3u`（固定名），用户填的是手工推送的 `iptv2_v5.m3u`。静态改动不会被 Actions 覆盖。但重组是手工脚本，需把 `rebuild_live_v5.py` 随仓库留存保证可复现。
6. **影视综艺组改名 + 组名规范度**：影视组削减 87 个冷门国外台（印度/孟加拉/Pluto/MBC/Zee 长尾）、去 36 个 `_` 前缀、清 20 个话术式低质频道，增军事/歌舞综艺后组名改「影视综艺」更贴实际。

### Suggested Action
直播内容优化标准姿势：①全量拉源（sources.json 全部启用源）→②ffprobe 批量探测编码/分辨率/首包→③ffmpeg 抓首帧**逐张看图**核对内容真伪（不能只信 ffprobe）→④据此剔假源/优选/排序→⑤重组脚本随仓库留存→⑥vN 换名绕缓存。点播改排序时只动目标站点、保持 indent=2 格式、全文件 diff 核验。

### Metadata
- Source: 云端实测优化
- Related Files: repo rebuild_live_v5.py, output/iptv2_v5.m3u, output/vod_fongmi_v10.json
- Tags: maoTV, 抓帧实证, 东森假源, KPL, ffprobe, 实测排序, 豆瓣第一, 静态快照

## [LRN-20251201-001] best_practice

### Suggested Action
直播"宁缺毋滥"精品化标准姿势：①按分组关键词精确分类（BRAND品牌/MUSIC歌舞/LOCAL地方/MULTI多线路/SINGLE单线路长尾/MARKETING营销号）；②删除地方综合台+单线路长尾主题搬运号+营销号，保留多线路品牌台；③组内前置规则要匹配用户点名的频道（如"金鹰/卡酷等电视台卡通前置"→在少儿组 sortkey 里 CARTOON_TV 列表置顶）；④增补源必须抓帧验真——风云音乐抓帧1080P真音乐节目可用，而1905抓帧是"服务器超负载"占位图则弃用；⑤国外台清除要在港澳台组内按名称关键词（Colors/MBC/Zee/阿里郎等）过滤，不能只靠组名。点播全量实测后，只动"标注ms与云端实测一致偏慢"的头部源降权，境外不可达的399源不删（既定原则），豆瓣第一/金牌第二定律绝不因排序调整破坏。

### Metadata
- Source: 云端实测精品化（用户4点要求）
- Related Files: repo rebuild_live_v6.py, output/iptv2_v6.m3u, output/vod_fongmi_v11.json
- Tags: maoTV, 宁缺毋滥, 港澳台清国外台, 卡通前置, 抓帧验真, 1905占位图, 慢源降权, 豆瓣第一定律

## [LRN-20251201-002] best_practice
影视综艺组"彻底重构"标准姿势：①用户说"某组不满意/此类直接清理"时，整组推倒重建比逐条删更干净（v7 影视综艺 148→64 全清，NewTV/军旅剧场/综艺旅游/地方台综艺/低质长尾归零）；②高质量轮播源不在常规央视/卫视仓库，而在"网络直播聚合"仓库——kimwang1978/tvbox 的 `抖音、斗鱼、B站、YY.txt`、zhaozhaozha/iptv-sources 是宝库，含李子柒/郭德纲相声/风味人间/荒野求生/电影解说等精品轮播；③这类源同一上游常有两个域名（dns.yiandrive.com 云端连不上、live.metshop.top 云端 HTTP200），**云端只做地址可达性验证、不做内容判定**（境外节点内容实测无意义，交本地网络），并把两个域名都写进 m3u 互为备份；④品类用 emoji 前缀分层排序（👒作者生活→🎵音乐→😂相声小品→🎬电影解说→🎞️电影轮播→高清大台），用户点名的标杆频道（李子柒）置顶；⑤用户点名但公开直播源稀缺的品类（红果AI短剧/南翔不爱吃饭/音综/军事点评——多为点播 json 接口而非直播轮播）要如实说明，不可编造，留待本地补源。

### Metadata
- Source: 云端直播v7影视综艺组重构（用户不满v6+6类抓取要求）
- Related Files: repo rebuild_live_v7.py, output/iptv2_v7.m3u, verified_cands.json
- Tags: maoTV, 影视综艺重构, 网络直播聚合源, metshop域名, 地址可达验证, emoji分层, 标杆置顶, 点播接口非直播轮播

## [LRN-20251201-003] reference
增量源调研结论（用户问王牌对王牌/天赐的声音/抖音虎牙作者/红果短剧点播）：①版权综艺（王牌/天赐/奔跑吧/歌手等）在 2627 个公开网络轮播频道里命中 0，直播轮播抓不到，只能走点播；②新发现 live.ottiptv.cc（B站高清轮播聚合）含 195 个生活/知识/风景优质频道，云端境外连不上（0/502）但本地可试；③红果官方 SDK（skydeadpeng/hongguo-android-cast）走签名+v1_令牌无公开接口，不能并入订阅，但其内置的苹果CMS源可直接用——**360zy `https://www.360zy.com/api.php/provide/vod/` 云端验证 HTTP200、7.6万部、含"爽文短剧"(id46)与"综艺"(id3)分类**，是红果短剧点播源的最佳可行方案；④详见 /workspace/EXTRA_SOURCE_RESEARCH.md（含 A/B/C/D 四方案待用户拍板）。

### Metadata
- Source: 云端增量源调研（用户追加问题）
- Related Files: /workspace/EXTRA_SOURCE_RESEARCH.md
- Tags: maoTV, 增量源调研, 版权综艺抓不到, ottiptv, 360zy, 苹果CMS短剧源, 红果SDK不可并入

## [LRN-20251201-004] insight

**Logged**: 2026-12-01
**Priority**: high
**Status**: resolved
**Area**: config

### Summary
两个"红果短剧"海阔视界规则的参考价值分辨 + 自改造 drpy 源：纯 REST 的 MACCMS 站（hongguoguo.tv）可移植且端到端实测通过；字节官方 fqnovel API（spade/argus 设备签名 + gitee 外链 eval + registerkey 解密）不可移植，且作者真机都"因权限无法播放"时复刻无意义。

### Details
用户提供两个 v2 口令规则要求"优先自己改造，行不通多抓接口，两个小程序自行分辨参考价值"。方法：base64→JSON→提取 pages/rule→扫技术标记分类。
- 规则A「红果果短剧AI」：解出 JS 引擎，数据源 hongguoguo.tv（MACCMS），首页/分类/搜索/详情全标准 HTML + `var player_aaaa` JSON，纯 REST 无 hiker 专有依赖 → 可移植。按 qist/tvbox 主流写法重写为 drpy2 脚本 `drpy_hongguo_duanju.js`（var rule + 中文勾子 推荐/一级/二级/搜索/lazy + setResult + 全局 VOD + globalThis 工具函数）。Node 模拟 drpy 环境真实 curl 端到端实测：分类24条/搜索17条/详情取到 m3u8，全通过。
- 规则B「红果短剧 v277」：418KB 巨型规则，6 页面全从 gitee 外链 eval 加载；播放靠 FQ.audioPlay() + ensureDevice 设备注册（spade/argus 指纹签名）+ registerkey 解密；设备凭证 fqfalldev 占位，无签名调官方 API 返回 PARAM_INVALID(code100103)。三个不可移植理由：hiker://page/ 无对应能力、设备签名无法硬编码、作者真机都因版权/区域权限无法播放（复刻拿不到直链）。故不采用。
- "能抓到地址但无法播放"根因判定：先看 DNS。两个视频 CDN（vodcnd*.tix8opu.cn / uvjtih.cn）在 8.8.8.8/223.5.5.5/114.114.114.114 全部无 A 记录，是源站 CDN 失效而非云端境外问题；按"本地网络可能可解析"原则保留脚本，交用户本地实测。
- 技术坑：MACCMS `var player_aaaa={...}` 用正则 `[^<]*` 会被 JSON 内特殊字符截断，必须用括号平衡法（处理转义/字符串内括号）提取完整 JSON。
- 多抓接口：360zy(7.6万/爽文短剧id46 28291部)、jszyapi(11.8万/AI漫剧id54)、hongniuzy2、maotaizy、zuidapi 五个苹果CMS源云端验证有效；后4个已在线上 v11，真正新增候选仅 360zy 爽文短剧。

### Suggested Action
处理"某内容能否做成点播源"类需求：先按技术标记把规则分三档（纯REST可移植 / 网页抓取可映射jsp / hiker外链签名不可移植），只对前两档动手；对依赖设备签名或官方 SDK 的源，先确认"规则作者真机能否播放"，若其自己都因权限放不出，直接判定复刻无意义。drpy 脚本改完必须端到端实测（Node 模拟 request/setResult/VOD），不能只做纸面语法检查。新增源未本地实测前不并入线上，遵守"新增源需本地拍板"规范。

### Metadata
- Source: 云端红果短剧自改造（用户提供两个海阔小程序规则）
- Related Files: /workspace/maoTV红果短剧改造/drpy_hongguo_duanju.js, /workspace/maoTV红果短剧改造/红果短剧点播改造报告.md
- Tags: maoTV, 红果短剧, 海阔视界, drpy改造, MACCMS, player_aaaa括号平衡, 字节fqnovel签名, 设备注册, CDN-DNS失效, 360zy爽文短剧, 可移植性分辨

## [LRN-20251202-001] insight

**Logged**: 2026-12-02
**Priority**: high
**Status**: resolved
**Area**: config

### Summary
drpy2 点播源真机"空白/搜不到内容"的两大根因 + 修复范式：B站搜索接口风控需 buvid3 Cookie；缺模板字段致引擎无分组无 input 注入。附 TVBox 登录界面的现实边界（无弹窗、搜索框是唯一输入口）与清晰度上限。

### Details
用户真机反馈基于 B站/虎牙直播经验新做的两个点播源"搜不到、没分组、什么都看不到"。逐项复现定位：
- **根因1（搜不到）**：`api.bilibili.com/x/web-interface/search/type` 不带 Cookie 时返回 HTML 风控页（curl 首字节 `<!DOCTYPE html>`），带 `buvid3=...infoc` 才返回 `code:0` + 20 条 JSON。v1 搜索勾子的 headers 只有 UA/Referer、没带 Cookie → 解析器 `JSON.parse(html)` 拿到 HTML → 抛错 → 0 条。同理 `x/web-interface/view` 取 cid 也需 buvid3，否则 412。修复：所有请求统一经 `blRequest()` 注入 `Referer + Cookie`。
- **根因2（空白/无分组）**：对比已真机验证的红果脚本/仓库 B站精简源，它们都有 `homeUrl/url/searchUrl` 模板 + `class_name/class_url` 分组；引擎按模板替换 `fyclass/fypage/**` 后把完整 URL 作为 input 传给勾子。v1 两者皆缺，勾子自己拼 URL，引擎不给分组 tab、input 语义也不对 → 真机一片空白。修复：补齐全部模板字段，勾子改为 `request(input)` 直接消费引擎注入的 URL。这是"drpy 源真机能否显示"的硬前提，纸面语法正确不等于真机可用。
- **登录界面边界**：调研确认 TVBox/FongMi/影视仓没有网页弹窗登录框，网盘扫码登录依赖服务端聚合器（token.json 派发），纯 drpy2 源无法弹窗。drpy2 唯一能接收用户自由文本的输入口是"搜索框"——`cookie_config.js` 方案：searchable 源 + 搜索勾子里 `setItem(key, input)` + 目标源 `getItem(key)` 读取。跨源共享 KV 可行（红果脚本已用 getItem/setItem 缓存 host 证明）。网盘 Cookie 只能引导用户去 App 原生配置。
- **清晰度上限**：B站免登录 `playurl?fnval=0` 最高 qn=64=720P（mp4 音画合一）；1080P+ 走 DASH(fnval=16) 需 SESSDATA 且音画分离，TVBox 兼容差——故免登录锁 720P 是最优解。虎牙点播详情页 streams 内嵌 `definition=yuanhua` 的 1080×1920 原画档，按 definition 字段识别并标注即可。虎牙直播 `rateArray` 有蓝光4M/超清，profileRoom 的 flv.multiLine 已是最高可达线路。
- **验证方法**：写 Node harness（vm 模拟 drpy 全局 request/setResult/VOD/input/getItem/setItem），直接 `runInContext` 执行脚本里的全局函数与中文勾子，用真实 curl 取数，端到端断言条数/VOD/lazy 结构。比纸面检查可靠得多。

### Suggested Action
新做/改 drpy2 点播源必须：①对齐已真机验证脚本的模板字段（homeUrl/url/searchUrl/class_name/class_url），勾子消费 input 而非自拼 URL；②凡 B站接口一律带 buvid3 Cookie；③改完用 Node harness 端到端实测各勾子，不通过不交付。用户要"登录界面"时先讲清 TVBox 无弹窗的现实，用"搜索框存 Cookie"的 drpy 源实现，网盘登录引导至 App 原生配置。免登录画质按平台上限定，不虚标 1080P。

### Metadata
- Source: 云端平台点播源 v2 修复（用户4点反馈）
- Related Files: /workspace/平台点播源/bilibili_vod.js, /workspace/平台点播源/huya_vod.js, /workspace/平台点播源/cookie_config.js, /workspace/平台点播源/vod_platform_all_test.json
- Tags: maoTV, drpy2, B站风控buvid3, 模板驱动, class_name分组, 真机空白根因, TVBox登录界面, Cookie配置中心, searchable存Cookie, 虎牙原画definition, 清晰度上限, Node-harness实测

## [LRN-20251202-002] reference

**Logged**: 2026-12-02
**Priority**: medium
**Status**: resolved
**Area**: config

### Summary
王者荣耀 KPL 赛事点播源的平台可抓取性分辨：虎牙/B站可抓（虎牙有真原画），腾讯视频/王者营地因签名墙不可免签抓取。

### Details
用户要求从腾讯视频、王者营地抓 KPL 赛事做点播源、目标原画级。实测四平台：
- 虎牙：`www.huya.com/search?type=video&keyword=KPL` → 20 条 video/play/<vid>.html；详情 streams 含 `definition=yuanhua` 的 1080×1920 原画档（bitrate~3199）→ 真原画可抓。
- B站：`search/type?search_type=video&keyword=KPL 赛事` → 20 条，含 2026 KPL 年度总决赛、2016 冠军杯、十周年等历史回放，赛事内容最全；免登录 fnval=0 最高 qn=64=720P（accept_quality [64,16]），登录 SESSDATA 才有 1080P+ DASH。
- 腾讯视频：`pbaccess.video.qq.com/...SearchMobile` POST 返回 `ret:10401 unknow error`（缺 ckey/vusession 签名）；`v.qq.com/x/search` 仅 1.4KB 空壳（JS 渲染），无内嵌 JSON → 无签名抓不到。
- 王者营地 `yingdi.qq.com` 是 SPA（1282 字节壳 + CSP 限制），视频接口需签名 → 无公开免签接口。

按项目「可移植性分辨」原则（见 LRN-20251201-004）不硬啃签名平台，改用虎牙原画 + B站回放双平台聚合做 `kpl_vod.js`：分类前缀 `bili:` 决定平台、搜索双平台合并、原画优先。Node harness 端到端实测全通过。

### Suggested Action
处理「某赛事/内容从某平台做点播源」需求：先逐个平台实测搜索接口是否返回可用数据（curl 看首字节是 JSON 还是 HTML 空壳），再查清晰度档位。遇到需 ckey/设备签名的平台（腾讯视频/王者营地/B站1080P+）直接判定为不可免签移植，转向有公开接口的平台（虎牙/B站），用「原画档优先 + 多平台互补」满足清晰度诉求，不为单一平台复刻签名算法（易失效、维护成本高）。

### Metadata
- Source: 云端 KPL 赛事点播源平台调研（用户追加需求）
- Related Files: /workspace/平台点播源/kpl_vod.js, /workspace/平台点播源/修复报告_2026-12-02.md
- Tags: maoTV, KPL赛事, 王者荣耀, 虎牙原画, B站回放, 腾讯视频ckey签名, 王者营地SPA, 平台可移植性分辨, 双平台聚合

## [LRN-20251202-003] insight

**Logged**: 2026-12-02
**Priority**: critical
**Status**: resolved
**Area**: config

### Summary
【重大教训】drpy2 源必须用**真实引擎 drpy2.min.js** 测，绝不能用自写假 harness（Node 直接执行脚本）——假环境会掩盖三个导致真机全崩的加载级 bug。本轮用户实测"分组全没/搜不到/直播分组也没了"，根因是注释里的 `var rule`、勾子 `var d` 变量冲突、缺 `detailUrl`，均与接口/Cookie 无关。

### Details
用户真机反馈基于 B站/虎牙经验的点播源"无分组、搜不到、连直播分组都没了、搜索栏附Cookie不便"。这次不再靠假 harness，而是加载仓库真实 `drpy/drpy2.min.js`（把 ES module import 替换成 mock、注入 req/cheerio/模板等），用引擎自带的 init/home/homeVod/category/search/detail/play 跑源，逐一定位：

- **bug1（致命，全崩）**：引擎 `init` 用 `js.replace("var rule", "rule")` 只替换**第一处**把规则声明从 `var` 提出到引擎作用域。我 5 个源文件头注释里都写了「drpy2 约定：var rule + 中文勾子」，第一处命中注释 → 真正的 `var rule={` 保持 var 成 IIFE 局部变量 → 引擎全局 rule 为空 → 分组/推荐/搜索/直播全空。**这正是"连原本正常的直播分组都没了"的根因**。修复：注释禁用「var rule」字样。
- **bug2**：勾子由引擎 `eval` 进 `homeVodParse/categoryParse/searchParse`，这些函数体内已有 `let d/p/url/html/vod/list` 等。我勾子写 `var d=[]` → `Identifier 'd' has already been declared` → 推荐/一级/搜索全抛错。修复：勾子局部变量加 `v_` 前缀。
- **bug3**：引擎 `detail()` 在调用二级前必先拼 URL：`rule.detailUrl.replaceAll("fyid",...)`。我的点播源缺 detailUrl → `undefined.replaceAll` → 点详情即崩。修复：补 `detailUrl` 含 fyid 占位。
- **bug4**：二级勾子的 `input` 被引擎设成拼好的 detailURL（含 bvid），非纯 bvid；且勾子直接引用的顶层 `var BL_API/HY_HOST` 在 eval 作用域不可见（源脚本 IIFE 执行完即销毁，只有挂 globalThis 的函数闭包能捕获）。修复：从 URL 正则提取 bvid；所有顶层常量改 `globalThis.X=`。
- **登录界面**：用户明确指出电视搜索栏粘贴 Cookie 不便。改为热门 TVBox 源标准做法——去掉输入交互，源 headers 用 `$变量`/`getItem('bili_cookie')` 读 App 环境变量，helper 源变纯说明页。电视端零操作。

### Suggested Action
【铁律】改完 drpy 源必须加载**真实引擎**跑 `init→home→homeVod→category→search→detail→play` 全勾子，任一抛错/0 条即不交付。禁止用"直接 vm.runInContext 执行脚本"的假 harness 下真机结论。源文件头注释严禁出现字面 `var rule`（写「规则对象」）；勾子内局部变量一律 `v_` 前缀避开引擎保留变量；点播源必须有 `detailUrl`；需要跨勾子复用的常量挂 `globalThis`。用户要登录时按 TVBox 现实：App 环境变量 + getItem，不在电视上输入。

### Metadata
- Source: 云端平台源 v3 真机修复（用户实测失败反馈）
- Related Files: /workspace/平台点播源/{bilibili_vod,huya_vod,kpl_vod,cookie_config}.js, /workspace/平台直播源优化/{bilibili_live_v5,huya_live_v5}.js, /root/.codebuddy/artifact/2f8a7d30-9c21-4f0b-1d83-26f581774000/engine_harness.js
- Tags: drpy2真实引擎测试, 假harness掩盖bug, var-rule注释致命, 勾子变量冲突, detailUrl缺失, input是拼接URL, 顶层常量globalThis, TVBox环境变量登录, 真机全崩根因

## [LRN-20261204-001] correction

**Logged**: 2026-12-04
**Priority**: critical
**Status**: resolved
**Area**: config

### Summary
CMS 采集源（type=1）配置的 `categories` 名必须与源站 `ac=list` 返回的 `type_name` **完全一致**，否则电视端板块全空——哪怕源站本身有内容。优酷门户源即因此被删：源站 44 分类、搜「庆余年」返 8 条正片、API 200 全正常，但配置写「电视剧/综艺/动漫/内地剧/港台剧/欧美剧/韩剧/日剧」，源站实际是「连续剧/国产剧/港澳剧/...」，分类名对不上 → 板块拉空。用户实测「板块基本都是空的」为真。

### Details
排查路径：先证伪「源站无内容」假设——`curl ac=list` 得 44 分类、`ac=videolist&wd=庆余年` 得 8 条正片、HTTP 200；再核对配置 `sites[7].categories` 与源站分类名，发现中文别名与源站 type_name 不一致。用配置里第一个分类名「电视剧」直接拉 `ac=videolist&t=电视剧` 得 0 条，坐实根因。这类问题 HTTP 层全绿、只有内容/板块层暴露，容易被误判为「源坏了」。

### Suggested Action
【铁律 12】改任何 CMS 源分类前，先 `ac=list` 拉源站真实分类名，配置 `categories` 逐字照抄 type_name，不用别名/简称。已落地 `tools/check_cms_categories.py`（并发≤8）自动比对配置分类名与源站分类、标记拉空的分类；改动后门禁 `.github/workflows/quality-gate.yml` P0-6 自动跑。HTTP 200 ≠ 板块有内容，内容层必须单独验。

### Metadata
- Source: v32 删除优酷门户源根因排查（用户实测板块全空）
- Related Files: /workspace/tools/check_cms_categories.py, /workspace/.github/workflows/quality-gate.yml, /workspace/output/vod_fongmi_v32.json
- Tags: CMS分类名一致性, 板块全空, HTTP200不等于有内容, 优酷门户删除, type_name逐字照抄, 内容层门禁

## [LRN-20261204-002] correction

**Logged**: 2026-12-04
**Priority**: critical
**Status**: resolved
**Area**: deploy

### Summary
jsDelivr 用默认分支/`@main` 引用**新推送的文件名**时，边缘节点同步有延迟——v31 于 23:59 推送、用户 00:07 测试报 HTTP 404，间隔仅 8 分钟。文件本身没丢（源站/API 都是 200），是 CDN 边缘节点还没同步到 v31/v19/v16 这几个新文件名。教训：发版绝不能「推送即收工」，把验证责任推给用户当第一个测试员。

### Details
排障：curl 4 个正式地址均 200、内容体检正常（489 站/72 解析/豆瓣[0]），说明配置没坏；但用户电视端 404 → 定位为 CDN 同步延迟而非配置错误。执行 `purge.jsdelivr.net/gh/...` 强制刷新（CF+FY 双节点 finished）后复测全 200。根因是推送时刻与用户测试时刻太近，新文件名尚未在全球边缘节点生效。

### Suggested Action
【铁律 11】发版收尾固定流水线：推送 → purge（`purge.jsdelivr.net/gh/...` 确认 CF+FY finished）→ 复测 4 地址 HTTP 200 + 内容体检（站点数/解析数/固定位）→ 全过才报完成。绝不「发版即收工」。另外 purge 只刷新被请求过的路径，改完 PROJECT_HANDOFF 等文档后若 CDN 仍显示旧版（如本轮 v28），也要单独 purge 该文档路径。

### Metadata
- Source: v31 发版后用户 00:07 报 404 排障
- Related Files: /workspace/PROJECT_HANDOFF.md（铁律11）, /workspace/maoTV_404排障与正式地址_20261204.md
- Tags: jsDelivr同步延迟, 发版404, purge强制刷新, CF+FY双节点, 发版即收工是错的, 推送后复测200

## [LRN-20261204-003] best_practice

**Logged**: 2026-12-04
**Priority**: high
**Status**: resolved
**Area**: automation

### Summary
自动化工具/工作流必须**从版本单一事实源读路径**，不能硬编码版本号，否则每次发版后门禁检查的还是作废旧版（v21/v13），形同虚设。本轮发现 3 个 GitHub Actions 全部引用失效版本、update.yml 是 LFS 空指针、自动更新引用仓库里不存在的脚本，且全是 `continue-on-error` 观察模式——等于自动化完全没在保护正式配置。

### Details
`guard_publish.py` 的 WATCH 列表还停在 v21/v13，结构校验也写死 `output/vod_fongmi_v21.json`、`output/iptv2_v13.m3u`。每次发版递增版本号后，这些硬编码路径要么指向旧文件、要么 404，门禁结果毫无意义。根因：版本号散落在工具脚本、工作流 YAML、文档多处，发版时只改了配置和文档，忘了同步工具。

### Suggested Action
建立 `config/current.json` 作为版本单一事实源（点播/直播/合并层/回滚锚点路径）。`guard_publish.py` 改为从它读 WATCH，结构校验改为「按内容特征自动识别」（含 `sites` 字段按点播校验、含 `channels` 字段按直播校验），彻底去版本硬编码。`quality-gate.yml` 加一步读 current.json 生成环境变量供各检查步骤引用，并加 CMS 分类检查 + 发布指纹守卫。发版时只需更新 current.json 一处，所有门禁自动跟随。

### Metadata
- Source: 仓库资源与自动化深度分析（用户第6项指令）
- Related Files: /workspace/config/current.json, /workspace/tools/guard_publish.py, /workspace/.github/workflows/quality-gate.yml, /workspace/仓库资源与自动化深度分析_20261204.md
- Tags: 版本解耦, 单一事实源, current.json, 门禁形同虚设, 版本硬编码, 按内容特征识别, 自动化长期稳定

## [LRN-20261214-001] best_practice

**Logged**: 2026-12-14T13:10:00+08:00
**Priority**: high
**Status**: resolved
**Area**: live

### Summary
直播死链验证分三层：m3u8 列表可达 ≠ TS 分片可取 ≠ 真机出画；真机判据不能只看帧差。

### Details
本机按门禁同口径全量复跑 v27 合并层 1137 条线路，DEAD 644（56.64%），高于境外门禁的 47.2%，"境外误判"假设不成立。分层验证发现门禁盲区：check_live_content.py 只判 m3u8 列表 HTTP 状态，不判 TS 分片。深圳卫视线路1 列表可达（880B）但分片 HTTP 502，真机 27 秒黑屏转圈。20 条判 OK 线路抽分片，13 条 PLAYABLE、6 条 SEG_FAIL、1 条 LIST_FAIL，真实可播率 65%。真机侧，加载转圈动画产生亮度 0↔7、帧差 6.9~7.5 周期跳变，8 个频道初判 playing=True 全为误判；24 秒长时观察视频区亮度始终 0。CCTV-1 综合 11 线中 8 线 DEAD 但首线 OK，真机首切命中，说明死链是线路级而非频道级指标。

### Suggested Action
直播验证结论必须标注层级与环境；"可播"至少要有分片层证据。真机出画判定用视频区亮度+方差+内容抽验，帧差仅作必要条件。报告同时给线路级死链率与首切命中率，禁止用线路级数据推导频道不可看率。并发继续 ≤8，adb daemon 子进程保活。

### Metadata
- Source: user_task
- Related Files: reports/maoTV_P1直播死链_实机验证报告_20261214.md, local_live_check_20261214.csv, segment_check.json
- Tags: maoTV, 直播, 死链, 分层验证, 分片, 真机, 帧差, 门禁盲区

---

## 2026-12-31 · 外部直播源合入的筛选与置顶口径

### Observation
按用户要求把 `mymsnn/DailyIPTV` `tier_a.m3u` 合入正式合并层并逐频道置顶。63 条候选中列表层 62 OK、分片层 54 PLAYABLE、4 条春晚录播回看；最终仅列表+分片双通过且非录播的 50 条合入，6 条原位、6 条提档、38 条新增线路，29 个新频道；v28 原 941 条线路一条未删。同口径门禁境外列表层死链率 v28 64.8% → v29 63.2%（未恶化）。

### Suggested Action
外部源合入前必须以「列表 HTTP 200 + TS 分片 ≥500B + 排除点播录播伪装」三重筛选；同名同 URL 只提档不重复插入；升级合并层时同步双端 lives 与点播单文件内嵌 lives，避免用户使用单文件时直播改动不生效；门禁存量红灯按铁律 16 四要素对比前后差值，不放宽阈值、不掩盖存量欠债。

### Metadata
- Source: user_task
- Related Files: reports/直播v34发版报告_20261231.md, config/current.json, live/iptv_merged_v29.txt
- Tags: maoTV, 直播, DailyIPTV, tier_a, 合并层, 置顶, 分片层, 发版
