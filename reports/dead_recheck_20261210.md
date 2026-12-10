# 死源复核 20261210

- 复核对象：初判「目标站全不可达 / 规则取不到」共 24 个
- 方法：每域名 https/http × 3 种 UA × 带 Referer，任一 <500 即判活
- 目的：避免单通道误杀（12-10 上一轮曾把 蔬菜APP 等误判为死）

| 源 | 复核结论 | 证据 |
|---|---|---|
| 🌀 蔬菜APP | 规则内无可探域名 | 规则 200/26B |
| ⚡ 美视网js | 0/1 目标可达 | 规则 200/16001B; www.mgtv.fun:三通道全失败 |
| ⚡ TVB云播js | 0/1 目标可达 | 规则 200/10934B; www.tvyb03.com:三通道全失败 |
| ⚡ Fun4Kjs | 0/1 目标可达 | 规则 200/14485B; www.fun4k.com:三通道全失败 |
| ⚡ 皮皮鸭js | 0/2 目标可达 | 规则 200/18723B; www.ppydy.com:三通道全失败; pipiya.cc:三通道全失败 |
| ⚡ 996影视js | 0/1 目标可达 | 规则 200/18596B; www.cs1369.com:三通道全失败 |
| ⚡ 有声小说js | 0/1 目标可达 | 规则 200/1830B; m.ysxs8.vip:三通道全失败 |
| ⚡ 有声小说 | 0/1 目标可达 | 规则 200/1830B; m.ysxs8.vip:三通道全失败 |
| ⚡ 量子资源js | 0/1 目标可达 | 规则 200/3058B; cj.lzcaiji.com:三通道全失败 |
| ⚡ NY影院js | 0/1 目标可达 | 规则 200/14794B; www.nycvod.com:三通道全失败 |
| ⚡ 童趣播视 | 0/3 目标可达 | 规则 200/8198B; www.boosj.com:三通道全失败; search.boosj.com:三通道全失败; gslb.boosj.com:三通道全失败 |
| ⚡ 童趣js | 0/3 目标可达 | 规则 200/8198B; www.boosj.com:三通道全失败; search.boosj.com:三通道全失败; gslb.boosj.com:三通道全失败 |
| ⚡ 有声小说吧 | 0/1 目标可达 | 规则 200/1830B; m.ysxs8.vip:三通道全失败 |
| ⚡ 星辰影院js | 1/1 目标可达 | 规则 200/1364B; www.40yb.com:http 200/2390B UA=Mozilla/5.0  |
| 📦 被窝电影js | 1/1 目标可达 | 规则 200/7604B; www.bei5dy.com:http 200/2390B UA=Mozilla/5.0  |
| 📦 4K电影网js | 0/2 目标可达 | 规则 200/15822B; xn--4k-ms3d190f0rl.com:三通道全失败; 4kdyw.qsclub.cn:三通道全失败 |
| 📦 KOK影院js | 0/2 目标可达 | 规则 200/15406B; www.kokyy.com:三通道全失败; www.pzjzyy.com:三通道全失败 |
| 📦 妮可动漫1 | 0/1 目标可达 | 规则 200/3058B; www.nicotv.me:三通道全失败 |
| 📦 喵次元js | 0/1 目标可达 | 规则 200/7503B; cym.zhui.la:三通道全失败 |
| 📦 NT动漫js | 0/2 目标可达 | 规则 200/25827B; www.ntdm.tv:三通道全失败; www.ntdm8.com:三通道全失败 |
| 📦 Anime1动畫js | 0/4 目标可达 | 规则 200/4910B; anime1.me:三通道全失败; v.anime1.me:三通道全失败; d1zquzjgwo9yb.cloudfront.net:三通道全失败; sta.anicdn.com:三通道全失败 |
| 📦 在线外剧 | 规则内无可探域名 | 规则 0/0B |
| 📦 美剧网js | 0/1 目标可达 | 规则 200/18370B; www.meiju56.com:三通道全失败 |
| 📦 Jrs球迷 | 0/1 目标可达 | 规则 200/1769B; www.jrkan2022.com:三通道全失败 |
