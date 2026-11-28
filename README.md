# IPTV 源聚合器

自动从多个直播源库拉取 m3u → 按频道名去重合并 → 并发测活剔除失效源 → 输出一个总 m3u。
配合 GitHub Actions 定时运行，电视/盒子上只需订阅一个链接。

## 文件说明

| 文件 | 作用 |
|---|---|
| `merge_iptv.py` | 主脚本（纯标准库，Python 3.8+） |
| `auto_sync.py` | GitHub 上自动发现新源、验证后写回清单 |
| `m3u_to_tvbox.py` | 把 `iptv.m3u` 转成直播 `lives` JSON（默认 FongMi 格式，`--mode proxy` 出 TVBoxOSC 格式） |
| `build_tvbox_full.py` | 把直播 lives 注入点播配置，生成合一完整配置 |
| `sources.json` | 源清单（自动维护；手动改动是可选的） |
| `.github/workflows/update.yml` | 定时工作流（每小时一次，北京时间每小时第 5 分钟） |
| `output/iptv.m3u` | **唯一主推直播源**：FongMi 影视 / HTV 直播「直播源地址」直接填这个（8 个分组） |
| `output/tvbox_vod.json` | 点播配置（只有 sites），需要点播时再填 |
| `output/report.md` | 每次生成的统计报告 |

> 其余 JSON（`fongmi_live.json` / `tvbox*.json` 等）为自动生成的兼容/备用文件，**电视端不用管**，只订阅上面的 `iptv.m3u` 即可。

## 一、部署信息（已部署）

- 仓库：`https://github.com/guaishouaotuman/maoTV`（Public）
- 工作流：`.github/workflows/update.yml`，每小时自动运行（北京时间每小时第 5 分钟）
- 已声明 `permissions: contents: write`，提交产物无需额外改仓库设置
- 如需手动验证：进入仓库 **Actions** 标签 → "更新 IPTV 合并源" → **Run workflow**

## 二、电视上订阅（只看这一段就够）

电视端推荐 **FongMi 影视**（FengMI / 蜂蜜影视，开源仓库 `FongMi/TV`），它会自动跳过失效线路，最省心。

**直播只需填一个地址**。FongMi「设置 → 直播 → 直播源地址」填：

```
https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/iptv.m3u
```

这个 m3u 只有 8 个分组：**央视 / 卫视 / 地方 / 港澳台 / 国际 / 新闻 / 少儿 / 影视**，头部自带 EPG 节目单地址。

- **点播**（可选）：FongMi「设置 → 点播 → 配置地址」填 `https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/tvbox_vod.json`
- **屏蔽内置频道**：FongMi 自定义源是追加的，需到设置里把「默认源服务 / 内置源」清空或选「无」，重启生效。
- **失效源**：FongMi 自动跳过播放失败的线路，配合每小时测活，体验比 TVBox 原版省心。
- **缓存**：若刚改完分组电视端没刷新，jsDelivr 缓存约 1 小时后自动更新（`?v=` 参数实测无效）。

> 老 TVBoxOSC 设备才需要 `tvbox_live_tvbox.json` / `tvbox.json`（proxy 经典格式），FongMi 用户不用管这些文件。

### 地址通用说明

- 所有文件均为英文名，镜像地址无需 URL 编码；源站备案把 `cdn.jsdelivr.net/gh/...@main` 换成 `raw.githubusercontent.com/.../main` 即可。
- raw 在国内常被污染/超时，优先用 jsDelivr（缓存约 1 小时刷新，与产物生成周期同步）。jsDelivr 偶尔抽风时试代理前缀 `https://gh-proxy.com/https://raw.githubusercontent.com/...`。
- 若 jsDelivr 缓存未刷新（约 1 小时），**换文件名是唯一可靠绕过方式**（`?v=` 参数实测无效）。
- 生成脚本：`m3u_to_tvbox.py`（默认 FongMi 格式、`--mode proxy` 出 TVBoxOSC 格式）、`build_tvbox_full.py`（产出纯点播 `tvbox_vod.json` 与合一 `tvbox.json`），均在直播工作流自动运行。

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
6. **输出**：只保留有存活 URL 的频道，按 8 个大众化分组 **央视 → 卫视 → 地方 → 港澳台 → 国际 → 新闻 → 少儿 → 影视** 写入总 m3u（纪录片/音乐/专题/体育/4K 并入影视，教育并入少儿，零散台按内容兜底，不单设「其他」；组内按观看习惯排序：**央视按频道号（CCTV-1 必须第一，其次 CCTV-2/3/4…）**、**卫视按人气热度（湖南/浙江/江苏/山东/广东…）**、其余组按热度+频道号；4K 频道并入对应组（CCTV-8K→央视、东方卫视4K→卫视）；同时生成 `report.md` 统计报告

分组顺序和排除规则都在 `sources.json` 的 `category_order` / `exclude_groups` 里，改完同步即可生效，不用动脚本。

## 六、注意事项

- **GitHub Actions 在境外运行**，测活结果与国内电视实际网络可能不同：有些源在境外能通、国内不通，反之亦然。若发现个别频道在电视上播不了但报告显示存活，属正常现象，可手动在 App 里换源或换库。
- GitHub 定时任务是**尽力而为**，高峰期可能延迟几分钟；要更稳可以加第三方 cron 服务去触发 workflow_dispatch。
- 测活会真实访问各直播流，频道多时耗时较久（近 2000 URL × 10s 超时 ÷ 40 并发，含失败重试），工作流的 30 分钟超时通常足够。
- 所有直播源均由第三方提供，本项目不保证其可用性、稳定性和合法性；请自行评估合规风险。
