# maoTV 订阅地址（v10 点播 + v5 直播实测优化）

> 更新时间：2026-11-30 深夜 · 直播 **599 个频道 / 2374 条线路**（同名重复 0）；点播 **778 源 / 72 解析**（豆瓣第一）

## 一、当前唯一有效订阅地址（4 个）

### 【FongMi 影视】
```
直播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/fongmi_live_v5.json
点播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_fongmi_v10.json
```

### 【TVBox / TVBoxOSC】
```
直播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/tvbox_live_v5.json
点播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_tvbox_v10.json
```

## 二、直播直连 m3u（备用填法）
```
主线路-jsDelivr: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/iptv2_v5.m3u
备用-Fastly   : https://fastly.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/iptv2_v5.m3u
源站-Raw      : https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/output/iptv2_v5.m3u
```

## 三、版本与作废说明
- 点播当前 **v10**：豆瓣 jar 恢复 sites 首位（永久第一定律），金牌 drpy 第二，其余 776 源不变。
- 直播当前 **v5**：跳转文件与 m3u 同步换名（`fongmi_live_v5.json` → `iptv2_v5.m3u`），新路径 = 新缓存键，彻底绕开 CDN/盒子缓存。
- 作废：点播 v9 及更早、直播 v4 及更早（旧地址有缓存滞留或内容过时），勿用。
- 电视端直播/点播地址均需重新填一次（版本升级换名）。

## 四、本轮实测优化（8 条要求全部落实）
1. 东森新闻实测为车载DJ舞曲/NO SIGNAL → 移除频道（抓帧证实）。
2. 凤凰中文台/电影/香港台 提前到港澳台组前三。
3. 影视 `_` 前缀 36 个去前缀、少儿 10 组同台别名归并、全局零重名。
4. 影视削减 87 个冷门国外台（印度/孟加拉/Pluto/MBC/Zee 长尾），保留 HBO/Cinemax/华语。
5. 地方组十堰/湖北保持置顶。
6. 影视组改名「影视综艺」，增 NewTV 军事评论/军旅剧场/金牌综艺/睛彩广场舞并置顶。
7. 游戏组新增「王者荣耀KPL」排第一（抓帧证实真实 KPL 赛事，1080P/2.5s 首包）。
8. 各组内按频道热度排序。

## 五、本次分组构成
| 分组 | 频道 |
|---|---:|
| 央视 | 36 |
| 卫视 | 42 |
| 地方 | 54 |
| 港澳台 | 38 |
| 新闻 | 25 |
| 少儿 | 77 |
| 游戏 | 24 |
| 影视综艺 | 281 |
| 国际 | 22 |
| **合计** | **599** |
