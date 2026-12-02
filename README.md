> 📘 **智能体/云端-本地接手本项目请先读 [`PROJECT_HANDOFF.md`](PROJECT_HANDOFF.md)（唯一事实源）**；云电脑接手请额外先读 [`CLOUD_HANDOFF_2026-12-02_家庭宽带实测收口.md`](CLOUD_HANDOFF_2026-12-02_家庭宽带实测收口.md) 与 [`交接_最新版优化说明_V21_V13_2026-12-02.md`](交接_最新版优化说明_V21_V13_2026-12-02.md)。经验库见 [`HANDOFF_LEARNINGS.md`](HANDOFF_LEARNINGS.md)，任务看板见 [`TASK_BOARD.md`](TASK_BOARD.md)，交付清单见 [`OUTPUT_CHECKLIST.md`](OUTPUT_CHECKLIST.md)，地址输出规范见 [`ADDRESS_OUTPUT.md`](ADDRESS_OUTPUT.md)。历史产物已归档至 [`archive/`](archive/README.md)，不要从归档区取正式地址。

# IPTV 源聚合器

自动从多个直播/点播源库拉取 → 按频道名去重合并 → 并发测活剔除失效源 → 生成 TVBox 与 FongMi 各一套直播+点播配置（**严格分离，不做合集**）。
配合 GitHub Actions 定时抓取、自我更新。

## 电视端只用这 4 个地址（直播/点播分开，勿混填）

当前正式版本：**点播 v21 / 直播 v13**（2026-12-02 家庭宽带实测收口）。

| App | 直播（填「直播/直播源地址」） | 点播（填「点播/配置地址」） |
|---|---|---|
| **FongMi** | `https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/fongmi_live_v13.json` | `https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_fongmi_v21.json` |
| **TVBox** | `https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/tvbox_live_v13.json` | `https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_tvbox_v21.json` |

> 直播配置只有 `lives`、点播配置只有 `sites`，互不夹杂。tvbox 与 fongmi 的直播格式不同（前者 proxy 经典格式、后者 http m3u 直链），**不可互换**。
> 点播地址不带 `@main`，只递增文件名末尾版本号；直播使用 `@main`。旧 v19/v20/v11/v12 地址作废，v20/v12 仅作回滚锚点保留。

## 文件说明

| 文件 | 作用 |
|---|---|
| `merge_iptv.py` | 直播主脚本（拉取/去重/测活/质量+热度排序/无台标） |
| `vod/merge_vod.py` | 点播主脚本（拉取/去重/剔除网盘站） |
| `auto_sync.py` | 自动发现新源、验证后写回清单 |
| `build_final.py` | 一次生成 TVBox/FongMi 的 4 个分离配置 |
| `sources.json` / `vod/vod_sources.json` | 直播 / 点播源清单（自动维护） |
| `.github/workflows/update.yml` | 直播工作流（每小时，北京时间每小时第 5 分钟） |
| `.github/workflows/update_vod.yml` | 点播工作流（每 4 小时） |
| `output/iptv2_v13.m3u` | 当前直播后备 m3u（335 频道 / 1682 线路，按三轮实测重排）；`iptv2_v11.m3u` 保留作派生源 |
| `output/report.md` | 统计报告 |

## 一、部署信息（已部署）

- 仓库：`https://github.com/guaishouaotuman/maoTV`（Public）
- 工作流：`.github/workflows/update.yml`，每小时自动运行（北京时间每小时第 5 分钟）
- 已声明 `permissions: contents: write`，提交产物无需额外改仓库设置
- 如需手动验证：进入仓库 **Actions** 标签 → "更新 IPTV 合并源" → **Run workflow**

## 二、电视上订阅（只看这一段就够）

电视端推荐 **FongMi 影视**（会自动跳过失效线路，最省心）；TVBoxOSC 老盒子用 TVBox 那套。
**直播、点播是两个独立入口，分开填，别互相串填。**

### FongMi 影视（推荐）

- 直播：设置 → 直播 → 直播源地址，填
  `https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/fongmi_live.json`
- 点播：设置 → 点播 → 配置地址，填
  `https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/vod_fongmi.json`

### TVBox / TVBoxOSC

- 直播：设置 → 直播 → 配置地址，填
  `https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/tvbox_live.json`
- 点播：设置 → 点播 → 配置地址，填
  `https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/vod_tvbox.json`

> 直播 m3u 为 8 组：**央视 / 卫视 / 地方 / 港澳台 / 国际 / 新闻 / 少儿 / 影视**，已取消台标（列表整齐），头部自带 EPG。
> 点播已剔除网盘/磁力/工具站（需 token、设置麻烦），只留可直接播放的高清采集站。
> 屏蔽 App 内置频道：把「默认源服务 / 内置源」清空或选「无」，重启生效。

### 地址通用说明

- 所有文件均为英文名，镜像地址无需 URL 编码；源站备案把 `cdn.jsdelivr.net/gh/...@main` 换成 `raw.githubusercontent.com/.../main` 即可。
- raw 在国内常被污染/超时，优先用 jsDelivr（缓存约 1 小时刷新，与产物生成周期同步）。jsDelivr 偶尔抽风时试代理前缀 `https://gh-proxy.com/https://raw.githubusercontent.com/...`。
- 若 jsDelivr 缓存未刷新（约 1 小时），**换文件名是唯一可靠绕过方式**（`?v=` 参数实测无效）。
- 生成脚本：`build_final.py`（一次产出 TVBox/FongMi 的 4 个分离配置），在直播工作流自动运行。

### 只显示自定义源（屏蔽 App 自带频道）

FongMi / HTV 的自定义源是**追加**到内置源后面的，只填自定义地址不会屏蔽内置频道。需在设置里把「默认源服务 / 内置源」清空或选「无」，再填上面的订阅地址，重启生效。

## 三、自动同步机制（已开启，无需手动维护）

之前的 `sync_sources.py` 是**本地手动工具**，不会自己发现新源。现已改成 GitHub 上自动运行：

- `auto_sync.py` 每次在 Actions 中搜索近期活跃的 IPTV 仓库、读取固定索引页，提取 m3u/m3u8 地址，实际拉取验证（含 `#EXTM3U` 且频道数达标）后**自动写回 `sources.json`**。
- `merge_iptv.py --write-health` 会记录每个源的失败次数：**连续 3 次拉不到就自动停用并冷却 3 天**，到期自动重新启用重试。完全不用你手动加源/停源。
- 工作流每小时跑一次（北京时间每小时第 5 分钟左右），GitHub 调度是尽力而为，高峰期可能延迟几分钟。
- 自动发现参数在 `sources.json` 的 `auto` 对象里：可开关、限制单次新增数量、候选数量、自动源上限等。

`sync_sources.py` / 手动编辑 `sources.json` 仍然保留，但只作为**可选覆盖手段**：比如你想强行加入某个特定源，或立刻停用某源，才需要用。平时不用管。

```bash
# 可选：手动强制加源（会自动同步 + 触发一次运行）
python sync_sources.py add "源名字" "https://example.com/playlist.m3u"
python sync_sources.py remove "源名字"
```

## 四、本地手动运行（可选）

```bash
python merge_iptv.py
# 指定参数
python merge_iptv.py --config sources.json --out output/iptv.m3u --workers 60 --timeout 8
# 只想快速合并、不测活
python merge_iptv.py --no-probe
```

参数：

| 参数 | 默认 | 说明 |
|---|---|---|
| `--workers` | 40 | 测活并发线程数 |
| `--timeout` | 10 | 单个频道测活超时（秒）；失败自动重试 1 次 |
| `--source-timeout` | 45 | 拉取单个源的超时（秒），源多时避免并发竞争误判 |
| `--max-urls` | 8 | 每个频道最多融合几个源 URL（多源聚合，优质源排前） |
| `--no-probe` | 关 | 跳过测活，纯合并（最快，但可能含失效源） |
| `--exclude-groups` | 读取 sources.json | 排除点播类分组，避免点播内容混进直播列表；设为空字符串则不排除 |
| `--write-health` | 关 | 把源健康度写回 sources.json（自动停用失效源、到期重试） |

## 五、实现逻辑

1. **拉取**：并发读取 `sources.json` 中所有启用的源（支持 m3u/m3u8 文本）
2. **解析**：提取 `#EXTINF` 的 tvg-name/id/logo/group-title 和下一行 URL
3. **去重融合**：按频道名归一化（去空格、去 4K/HD/分辨率后缀）分组；同名频道在 9 个源里的多个 URL 合并到一起（如 CCTV-1 聚合 5~8 条线路）
4. **测活+质量排序**：并发对每个 URL 发 GET 读前 512 字节测活，兼容 m3u8/ts/flv；同频道多源按「画质 + 响应时延」综合评分排序——4K/1080P 高清源优先、时延低的优先，优质线路排最前；失败重试 1 次、不支持 Range 自动退回普通 GET
5. **EPG**：自动从各直播源头部的 `x-tvg-url` 提取节目单地址（https 优先、按提供的源数投票），写入 m3u 头部；也可在 `sources.json` 里手动设 `epg_url` 覆盖
6. **输出**：只保留有存活 URL 的频道，按 8 组 **央视 → 卫视 → 地方 → 港澳台 → 新闻 → 少儿 → 影视 → 国际**（国际置后）写入总 m3u；组内按观看习惯排序：**央视按频道号（CCTV-1 第一）**、**卫视按人气热度（湖南/浙江/江苏…）**、**地方组十堰最优先 → 湖北地市 → 热门城市**、其余按热度+频道号；纪录片/音乐/专题/体育/4K 并入影视，教育并入少儿，动画轮播/经典动画归入少儿。湖北/十堰等本地台与少儿台即使境外测活失败也保底保留（`sources.json` 的 `keep_alive_keywords`），供电视端自行尝试。同时生成 `report.md`。

7. **点播**：`vod/merge_vod.py` 拉取去重、剔除网盘/磁力/工具站与「配置中心」模块（保留夸克/UC），`vod/vod_rank.py` 再按 **清晰度（4K/蓝光>高清）+ 响应时间（http 站实测）+ 热度（热门站点榜）** 综合排序，优质源排前面。

分组顺序、排除规则、保底关键词都在 `sources.json`（`category_order` / `exclude_groups` / `keep_alive_keywords`）里，改完同步即可生效，不用动脚本。

## 六、注意事项

- **GitHub Actions 在境外运行**，测活结果与国内电视实际网络可能不同：有些源在境外能通、国内不通，反之亦然。若发现个别频道在电视上播不了但报告显示存活，属正常现象，可手动在 App 里换源或换库。
- GitHub 定时任务是**尽力而为**，高峰期可能延迟几分钟；要更稳可以加第三方 cron 服务去触发 workflow_dispatch。
- 测活会真实访问各直播流，频道多时耗时较久（近 2000 URL × 10s 超时 ÷ 40 并发，含失败重试），工作流的 30 分钟超时通常足够。
- 所有直播源均由第三方提供，本项目不保证其可用性、稳定性和合法性；请自行评估合规风险。
