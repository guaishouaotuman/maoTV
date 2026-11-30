# maoTV 订阅地址（直播频道重构与实测校验（去重·归一·分组·排序·存活））

> 更新时间：2026-11-30 · commit `f738c177ab4a89d55361b6d1bb04964d97a10977`
> 直播 **713 个频道 / 2749 条线路**，同名重复 0，无台标

## 一、当前唯一有效订阅地址（4 个）

### 【FongMi 影视】

```
直播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/fongmi_live_v4.json
点播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_fongmi_v8.json
```

### 【TVBox / TVBoxOSC】

```
直播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/tvbox_live_v4.json
点播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_tvbox_v8.json
```

## 二、直播直连 m3u（备用填法）

```
主线路-jsDelivr: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/iptv2_v4.m3u
备用-Fastly   : https://fastly.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/iptv2_v4.m3u
源站-Raw      : https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/output/iptv2_v4.m3u
```

## 三、版本与作废说明

- 点播仍为 **v8**（本次未改点播）。
- 直播已迭代至 **v4**：跳转文件与 m3u 同步换名，新路径 = 新缓存键，彻底绕开 CDN 与盒子缓存；电视端直播地址需重新填一次。
- 作废地址：点播 v7 及更早全部旧地址；直播 v3（`fongmi_live_v3.json` / `tvbox_live_v3.json` → `iptv2.m3u`）因固定名有缓存滞留风险，已被 v4 取代，勿用。

## 四、本次分组构成

| 分组 | 频道 | 线路 |
|---|---:|---:|
| 央视 | 36 | 276 |
| 卫视 | 42 | 378 |
| 地方 | 54 | 243 |
| 港澳台 | 39 | 191 |
| 新闻 | 25 | 111 |
| 少儿 | 87 | 379 |
| 游戏 | 23 | 47 |
| 影视 | 385 | 1073 |
| 国际 | 22 | 51 |

