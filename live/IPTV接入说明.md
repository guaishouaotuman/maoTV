# IPTV 央视/卫视源接入说明

日期：2026-12-02（本地端）
产物：`live/iptv_cctv_ws.m3u` —— **48 个频道、77 条线路，全部逐条实测出流**（HTTP 200/206 且内容为 m3u8/视频片段）。
构建脚本：`maotv_tmp/scripts/build_iptv.py`（多源抓取 + 逐条探测 + 多轮累积）与 `iptv_targeted.py`（缺口定向补测）。

---

## 一、候选公开源实测

| 源 | 地址 | 结果 |
|---|---|---|
| vbskycn/iptv | `cdn.jsdelivr.net/gh/vbskycn/iptv@master/tv/iptv4.m3u` | ✅ 337 条，主力来源 |
| iptv-org | `gh/iptv-org/iptv@master/streams/cn.m3u` | ✅ 177~515 条（波动） |
| fanmingming/live | `gh/fanmingming/live@main/tv/m3u/ipv6.m3u` | ✅ 82 条（IPv6 线路居多，纯 IPv4 网络多数不可用） |
| suxuang/myIPTV | `gh/suxuang/myIPTV@main/ipv4.m3u` | ✅ 可用 |
| YanG-1985/m3u | `gh/YanG-1985/m3u@main/Gather.m3u` | ✅ 可用 |
| Guovin/iptv-api | `gh/Guovin/iptv-api@gd/output/result.m3u` | ❌ 本机多次获取失败（不记入） |

说明：同一源不同时刻返回的条数会波动，且**「列表里有」不等于「能播」**——本次 375 个候选线路里只有 70 条实测出流，死亡率 80%+，这正是 v11 里央视/卫视只有一半能看的原因。

## 二、最终源覆盖

| 分组 | 线路数 |
|---|---|
| 央视 | 32（CCTV-1/2/3/4/6/7/8/9/10/11/12/13/14/15/16/17、5+） |
| 卫视 | 45（湖南/浙江/东方/北京/山东/广东/天津/深圳/黑龙江/吉林/云南/河北/山西/甘肃/海南/宁夏/青海/新疆/西藏/内蒙古/广西/江西/湖北/陕西/重庆/贵州/河南/四川/辽宁/安徽/江苏/福建/东南/农林/延边等，按实测为准） |

**已知缺口**：CCTV-5（体育）、江苏/安徽/辽宁/四川/重庆/贵州/河南/陕西/兵团卫视。这些频道的候选线路**全部实测死亡**（000/404/返回 HTML），其中 CCTV-5 是典型的「运营商组播源」，公网基本拿不到；试过的 `ivi.bupt.edu.cn`、`39.134.*`（移动组播）、`zby.130519.xyz` 均无响应。

## 三、EPG（节目单）

- 节目单地址：`https://epg.pw/xmltv/epg_CN.xml`（HTTP 200，约 0.5 MB，583 个频道）
- m3u 头部已写：`#EXTM3U x-tvg-url="https://epg.pw/xmltv/epg_CN.xml"` —— 仓库的直播构建管线会自动提取这个头部地址作为节目单
- 每条频道的 `tvg-id` 已映射成 epg.pw 的数字频道 id（如 CCTV-1 综合 = `545932`、湖南卫视 = `572162`），不再是空值
- `epg.112114.xyz` 与 `live.fanmingming.com` 本机实测 000（DNS 污染/不可达），不要用

## 四、怎么接入

直播配置（`fongmi_live_v12.json` / `tvbox_live_v12.json`）把这份源加在第一位：

```json
{
  "lives": [
    { "name": "央视卫视-实测精选", "url": "https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@<commit>/live/iptv_cctv_ws.m3u" },
    { "name": "主线路-jsDelivr", "url": "...原有 iptv2_v11.m3u ..." },
    ...
  ]
}
```

TVBox 侧也可以直接把这份 m3u 的地址填进「直播源」输入框（m3u 直链，无需转换）。

## 五、维护

- 频道是会死的：`tools/check_live.py` 已配每日 08:00 定时检查，报告落在 `reports/live_check_*.md`
- 重建这份精简源：`python maotv_tmp/scripts/build_iptv.py`（多轮运行会累积可用线路池 `maotv_tmp/iptv_ok_pool.json`，跑 2~3 轮效果更好），缺口定向补测用 `iptv_targeted.py`，tvg-id 修正用 `iptv_fixids.py`
