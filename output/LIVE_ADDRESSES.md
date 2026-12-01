# maoTV 订阅地址（v12 点播 + v8 直播影视综艺精品重构）

> 更新时间：2026-12-01 凌晨 · 直播 **393 个频道 / 1890 条线路**（同名重复 0）；点播 **778 源 / 72 解析**（豆瓣第一，🌀梯队慢源降权）

## 一、当前唯一有效订阅地址（4 个）

### 【FongMi 影视】
```
直播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/fongmi_live_v11.json
点播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_fongmi_v15.json
```

### 【TVBox / TVBoxOSC】
```
直播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/tvbox_live_v11.json
点播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_tvbox_v15.json
```

## 二、直播直连 m3u（备用填法）
```
https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/iptv2_v11.m3u
```
纯净版（每频道首线路）：`https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/htv_v7.m3u`

## 三、本轮变更（v7 直播影视综艺组推倒重建）

- **直播 v7**：372 频道 / 1890 线路（v6 为 456/2145）。用户指出 v6 影视综艺组仍不满意——综艺新增频道打不开/画质差、地方台综艺、综艺旅游类、NewTV/军旅剧场等基本没用，要求直接清理并从其他仓库抓取高质量轮播。
  1. **影视综艺组 148 → 64 频道**：全部推倒重建。NewTV/军旅剧场/综艺旅游/清河经济/金牌综艺/低质长尾**清零**。
  2. **云端抓取 + 可达实测**：从 `kimwang1978/tvbox`（抖音/斗鱼/B站/YY 网络轮播）、`zhaozhaozha/iptv-sources` 等活跃仓库抓取候选；`live.metshop.top` 域名逐条实测 **53/57 HTTP 200** 验证通过。
  3. **精品重建**：51 个验证可达高质量轮播 + 13 个 ≥5 线路高清大台（HBO/CHC/Cinemax/乐天/经典电影频道等）。品类排序：👒作者生活（**李子柒置顶**、风味人间、荒野求生、德爷荒岛）→🎵音乐→😂综艺相声小品（郭德纲/赵本山/贾玲/宋小宝/大碗娱乐）→🎬电影解说→🎞️电影轮播→高清大台。每源双线路（metshop 主 + yiandrive 备）。
  4. **其他 8 组完全不动**；点播保持 v11。
  5. **内容质量以本地网络实测为准**：云端境外节点只验证地址可达，不做内容判定。用户点名但公开直播源稀缺的品类（红果AI短剧/南翔不爱吃饭/音综/军事点评，多为点播接口非直播轮播），留待本地端补充。
- 换名原因：新路径 = 新缓存键，彻底绕开 jsDelivr（CDN 12h）与电视盒子（7 天）缓存滞留。**电视端直播地址需重新填一次**（点播 v11 地址不变）。

## 四、作废地址（勿用）

- 点播：`_v10.json` 及更早（v10 已被 v11 取代）、所有带 `@SHA`/`@tag`/`@vN` 的旧格式。
- 直播：`fongmi_live_v6.json` / `tvbox_live_v6.json` / `iptv2_v6.m3u` 及更早 v3/v4/v5。
- 备份基准（仅回滚用）：`https://fastly.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/vod_fongmi_v3.json`
