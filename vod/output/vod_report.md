# 点播源聚合报告

- 生成时间: 2026-11-28 11:35:38 CST
- 源配置数: 15
- 成功源: 13
- 展开后单仓数: 16
- 原始站点数: 1409，去重合并后: 1406

## 各源拉取情况

| 源 | 站点数 | 使用地址 | 状态 |
|---|---:|---|---|
| 肥猫 | 40 | https://6296.kstore.vip/facat.json | OK |
| 老刘备 | 234 | https://raw.liucn.cc/box/m.json | OK |
| 4K小盒子 | 53 | http://xhztv.top/4k.json | OK |
| 小盒子单仓 | 54 | http://xhztv.top/xhz | OK |
| 挺好分享多仓 | 32 | https://ztha.top/TVBox/GYCK.json | OK |
| 王二小 | 95 | https://d.kstore.dev/download/9280/wex.json | OK |
| 小马 | 62 | https://szyyds.cn/tv/x.json | OK |
| 饭太硬 | 0 | - | http://www.饭太硬.net/tv -> JSONDecodeError |
| 讴歌 | 0 | - | http://tv.nxog.top/m/ -> HTTP 403; https |
| 自动-XYQTVBox | 48 | https://raw.githubusercontent.com/xyq254245/x | OK |
| 自动-0 | 48 | https://dxawi.github.io/0/0.json | OK |
| 自动-000 | 165 | https://raw.githubusercontent.com/maoystv/6/m | OK |
| 自动-api | 93 | https://raw.githubusercontent.com/chitue/dong | OK |
| 自动-config | 3 | https://xkykmovie.com/api/tvbox/config | OK |
| 自动-aowu | 84 | https://9763.kstore.vip/aowu.json | OK |

## 订阅地址

- 点播专用配置（推荐，只有 sites）：
  `https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/output/tvbox_vod.json`
- 多仓订阅（推荐，App 内可切换各源）：
  `https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/vod/output/多仓订阅.json`
- 单仓聚合（所有站点合并，开箱即用）：
  `https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/vod/output/单仓聚合.json`

## 说明

- 测活以「配置源可达 + 可解析 + 站点数>0」为准；点播站点 API 形态各异且依赖 spider jar，无法统一逐个探测。
- 失效源会自动回退到上次成功的缓存配置，保证产物始终可用。
- 所有配置来自互联网公开分享，版权归原作者，仅供学习交流。
