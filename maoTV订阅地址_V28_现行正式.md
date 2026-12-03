# maoTV 订阅地址 · V28 现行正式（2026-12-03 19:55 审计版）

> **本页为唯一现行地址页**（V27 页内直播/合并地址已过时勿用）。v28 点播 = v27 排序 + emoji 分区统一（同名覆盖未加版本号）。

## 正式地址（现行）

| 端 | 类型 | 地址 |
|---|---|---|
| FongMi | 点播 v28 | `https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_fongmi_v28.json` |
| TVBox | 点播 v28 | `https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_tvbox_v28.json` |
| FongMi | 直播 v15 | `https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/fongmi_live_v15.json` |
| TVBox | 直播 v18 | `https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/tvbox_live_v18.json` |
| 合并 txt | TVBox | `https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/live/iptv_merged_v17.txt` |
| 合并 m3u | FongMi | `https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/live/iptv_merged_v17.m3u` |

## 要点
- 点播 v28：489 站；豆瓣[0]+360[1]固定；门户区[2..7]=芒果TV/爱奇艺/腾讯视频/北漂/云朵/优酷官；平台源[8..13]按实测响应（B站直播/KPL/B站视频/CNFLIX/快车/虎牙）；采集头部随实测；猫眼[488]尾部降权；虎牙系关搜索；**emoji 分区统一**（🔍豆瓣/🏆360+平台/🌀门户+drpy/⚡采集/📦jar，尾部三段连续）。
- 直播 v18（TVBox txt）/ v15（FongMi m3u）：**三级线路合并 372 频道/837 线路**（精选实测 77 → Raw 335 → Guovin 425），CCTV-1 综合 8 条/CCTV-13 新闻 10 条/湖南卫视 9 条/江苏卫视 6 条；层2=原精选、层3=Raw 回退。
- **若直播层显示占位"CCTV 高清"或分组只有央视/卫视 = 合并层加载偶发超时**（raw 偶发 12s）：force-stop 重启 App 重试即可，勿手动换层。
- 作废：点播 v19~v27、直播 v11~v17（tvbox）/v13~v14（fongmi）、iptv_merged_v15.txt/m3u（旧二级合并）。
- 合规：猫眼资源 12-03 曾实测涉黄片源（用户多轮未复现，降权保留）；魔都等源片头赌博广告水印为源站注入。
