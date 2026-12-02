# 点播源 v11 本机全量实测报告（2026-12-01）

> 测试方法：对本机可独立执行的 MACCMS HTTP 接口拉 `ac=list`，记录 HTTP 状态/响应毫秒/分类数/视频数；csp/drpy/py 内置脚本源本机无法独立执行，保留不误杀。

## 总体结果

| 指标 | 值 |
|---|---:|
| 源总数 | 778 |
| 本机实测可达 | 37 |
| 内置/脚本源（保留） | 719 |
| 首轮判定死链 | 22 |
| 复核后确认死链（已清除） | 21 |
| v12 最终源数 | 757 |

## 清除的确认死链

| 源 key | 接口 |
|---|---|
| ikunzy | https://ikunzyapi.com/api.php/provide/vod  |
| IK | https://ikunzyapi.com/api.php/provide/vod/from/ikm3u8/ |
| 小胡 | http://xh1.xn--yetu07f.icu/api.php/provide/vod/ |
| 4K | http://8.134.205.252:39466/pz/sx4k.php/api.php/provide/vod/?ac=list |
| 官采 | https://cj.jusj.top/api.php/provide/vod/?ac=list |
| haiwaikan | https://haiwaikan.com/api.php/provide/vod |
| feisu | https://www.feisuzyapi.com/api.php/provide/vod/?ac=list |
| 49zy | https://49zy1.com/api.php/provide/vod/?ac=list |
| 可可资源 | https://kekezy1.com/api.php/provide/vod/?ac=list |
| 豆瓣资源 | https://caiji.dbzy.tv/api.php/provide/vod/ |
| CO4K | http://8.134.205.252:39466/pz/co4k.php/api.php/provide/vod/?ac=list |
| ckzy | https://api.xinlangapi.com/xinlangapi.php/provide/vod |
| 天堂 | http://caiji.dyttzyapi.com/api.php/provide/vod/from/dyttm3u8/at/m3u8/ |
| 柚子资源 | https://api.yzzy-api.com/inc/api.php |
| csp_SNzy | https://suoniapi.com/api.php/provide/vod/?ac=list |
| lzzy | https://cj.lziapi.com/api.php/provide/vod/ |
| 暴风采集 | https://app.bfzyapi.com/api.php/provide/vod/ |
| 新浪资源 | http://api.xinlangapi.com/xinlangapi.php/provide/vod/ |
| 暴風 | https://bfzyapi.com/api.php/provide/vod/?ac=list |
| site_mwek85v84fy7d | https://subocaiji.com/api.php/provide/vod/?ac=list |
| 采集集合 | http://zhangqun1818.serv00.net/cj/cjjh.php |

## 实测可达源 TOP20（按加权分降序，已用于 v12 排序）

| 源 key | 加权分 | 响应ms | 分类数 | 视频数 |
|---|---:|---:|---:|---:|
| 猫眼资源 | 74.8 | 1020 | 53 | 30 |
| 建安采集 | 73.4 | 658 | 21 | 20 |
| 最大资源站 | 72.0 | 804 | 59 | 20 |
| 非凡直连 | 71.1 | 887 | 31 | 20 |
| 无尽资源 | 66.9 | 1314 | 63 | 20 |
| ffzy | 65.9 | 1414 | 31 | 20 |
| 天涯采集 | 65.8 | 1420 | 39 | 20 |
| feifan | 63.9 | 1610 | 31 | 20 |
| gszy | 62.7 | 1732 | 44 | 20 |
| 红牛资源 | 62.4 | 1764 | 44 | 20 |
| site_mwek9i4l1p0tt | 61.2 | 1876 | 59 | 20 |
| taopian | 58.8 | 2622 | 30 | 30 |
| 虎牙 | 57.3 | 2274 | 44 | 20 |
| spider_2097848346373787648 | 53.0 | 702 | 10 | 10 |
| site_mwekapidnvcvu | 52.6 | 2742 | 59 | 20 |
| 闪电资源 | 52.6 | 2736 | 59 | 20 |
| site_mwekdvp9jrvf5 | 50.2 | 2978 | 48 | 20 |
| 百度 | 48.7 | 3129 | 54 | 20 |
| heimuer | 47.8 | 3216 | 44 | 20 |
| 爱奇艺资源站 | 47.8 | 3620 | 43 | 20 |

## 判读说明

- 加权分 = 响应速度(最高40) + 分组完整度(最高30) + 视频量(最高15) + 质量关键词(最高4)。
- `jisu` 首轮判死、复核第 1 次即恢复，属网络抖动，未清除。
- 豆瓣 `sites[0]`、金牌 drpy `sites[1]` 为硬置顶，不参与实测评分。
