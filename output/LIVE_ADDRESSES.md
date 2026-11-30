# maoTV 订阅地址（v11 点播 + v6 直播实测优化）

> 更新时间：2026-12-01 凌晨 · 直播 **456 个频道 / 2145 条线路**（同名重复 0）；点播 **778 源 / 72 解析**（豆瓣第一，🌀梯队慢源降权）

## 一、当前唯一有效订阅地址（4 个）

### 【FongMi 影视】
```
直播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/fongmi_live_v6.json
点播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_fongmi_v11.json
```

### 【TVBox / TVBoxOSC】
```
直播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/tvbox_live_v6.json
点播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_tvbox_v11.json
```

## 二、直播直连 m3u（备用填法）
```
https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/iptv2_v6.m3u
```
纯净版（每频道首线路）：`https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/htv_v6.m3u`

## 三、本轮变更（v6 直播 / v11 点播）

- **点播 v11**：778 源 / 72 解析。全量 API 实测（云端 379 有效 / 399 境外不可达属正常、不删源）；仅将 🌀梯队标注 >3000ms 的 3 个慢源（茅台/索尼/爱奇艺资源站）按 ms 升序沉底。**豆瓣 jar 永久第一、金牌 drpy 第二定律保持**。
- **直播 v6**：456 频道 / 2145 线路（v5 为 599/2374）。本轮实测精品化：
  1. 港澳台清除 10 个夹杂国外台（Colors×4 / MBC / Zee / 阿里郎 / 亚洲电视网 / 旅行风光台 / iTVB大后宫）；
  2. 少儿组电视台卡通频道前置（金鹰卡通 / 卡酷少儿 / 优漫 / 炫动 / 嘉佳 / 卡通频道 / 动漫秀场 / 新动漫），国外低质卡通沉底；
  3. 影视综艺组宁缺毋滥：删除地方综合台 37 + 单线路低质长尾 93 + 营销号 6（共 136），增实测高清源（风云音乐·高清 1080P 真音乐节目 / 音乐现场 / NewTV 炫舞未来），281→148 频道。
- 换名原因：新路径 = 新缓存键，彻底绕开 jsDelivr（CDN 12h）与电视盒子（7 天）缓存滞留。**电视端 4 个地址需重新填一次**。

## 四、作废地址（勿用）

- 点播：`_v10.json` 及更早（v10 已被 v11 取代）、所有带 `@SHA`/`@tag`/`@vN` 的旧格式。
- 直播：`fongmi_live_v5.json` / `tvbox_live_v5.json` / `iptv2_v5.m3u` 及更早 v3/v4。
- 备份基准（仅回滚用）：`https://fastly.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/vod_fongmi_v3.json`
