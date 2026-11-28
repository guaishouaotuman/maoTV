# IPTV 源聚合器

自动从多个直播源库拉取 m3u → 按频道名去重合并 → 并发测活剔除失效源 → 输出一个总 m3u。
配合 GitHub Actions 定时运行，电视/盒子上只需订阅一个链接。

## 文件说明

| 文件 | 作用 |
|---|---|
| `merge_iptv.py` | 主脚本（纯标准库，Python 3.8+） |
| `auto_sync.py` | GitHub 上自动发现新源、验证后写回清单 |
| `m3u_to_tvbox.py` | 把 `iptv.m3u` 转成 TVBoxOSC 的 `lives` JSON |
| `build_tvbox_full.py` | 把直播 lives 注入点播配置，生成完整配置 |
| `sources.json` | 源清单（自动维护；手动改动是可选的） |
| `.github/workflows/update.yml` | 定时工作流（每小时一次，北京时间每小时第 5 分钟） |
| `output/iptv.m3u` | 生成的合并源（HTV 订阅这个） |
| `output/tvbox_live.json` | 纯直播配置（只有 lives，直播专用软件订阅这个） |
| `output/tvbox_vod.json` | 纯点播配置（只有 sites，点播专用软件订阅这个） |
| `output/tvbox.json` | 直播+点播合一完整配置（TVBoxOSC 全功能入口用，新文件名避开镜像缓存） |
| `output/report.md` | 每次生成的统计报告 |

## 一、部署信息（已部署）

- 仓库：`https://github.com/guaishouaotuman/maoTV`（Public）
- 工作流：`.github/workflows/update.yml`，每小时自动运行（北京时间每小时第 5 分钟）
- 已声明 `permissions: contents: write`，提交产物无需额外改仓库设置
- 如需手动验证：进入仓库 **Actions** 标签 → "更新 IPTV 合并源" → **Run workflow**

## 二、电视上订阅

在 HTV 的「设置 → 自定义直播源」填入（**镜像优先，实测国内直连约 1 秒**）：

```
https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/iptv.m3u
```

源站地址（境外或代理环境可用，国内常超时，仅作备案）：

```
https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/output/iptv.m3u
```

> 提示：raw.githubusercontent.com 在国内经常被污染/超时。jsDelivr 缓存约 1 小时刷新一次，而产物本身每小时才生成一次，延迟基本无感。若 jsDelivr 也偶尔抽风，可再试 GitHub 代理前缀：
> `https://gh-proxy.com/https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/output/iptv.m3u`

### TVBox 配置地址（直播 / 点播已分离，推荐）

为避免**直播专用软件**（HTV、看电视等）误读 `sites` 导致直播列表识别异常，
直播与点播已拆成**两个独立配置**，各填各的入口：

**① 直播专用**（只有 `lives`，无任何点播站点，直播软件不会识别异常）：

```
https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/tvbox_live.json
```

**② 点播专用**（只有 `sites`，供 TVBox / 影视仓 / OK 影视等点播入口）：

```
https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/tvbox_vod.json
```

**③ 合一版**（同时含 `sites` + `lives`，仅给需要"一个地址通吃"的 TVBoxOSC 完整配置用）：

```
https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/tvbox.json
```

- **直播格式说明**：`lives` 用 TVBox 经典的 `proxy://do=live&type=txt&ext=<m3u地址>` 写法——依据官方源码 `ApiConfig.loadLiveApi`，App 在 lives 元素里搜到 `proxy://` 后交给内置代理拉取 ext 指向的 m3u 并按 `group-title` 分组。**这是所有 TVBox 系版本（官方原版 + 绝大多数魔改版）都兼容的写法**；此前试过的内嵌 `group/channels` 和 `{name,type,url}` 远程引用在很多版本上都会导致直播列表为空。
- `lives` 内置 3 条线路（jsDelivr 主 / Fastly 备 / raw 源站），在 App 的「线路选择 / 多路切换」里可切换。
- 三个文件都是英文名，镜像地址无需 URL 编码；`tvbox.json` / `tvbox_full.json` 仍同步更新（后者为旧文件名，等缓存自然刷新后内容一致）。
- 若 jsDelivr 缓存未及时刷新（约 1 小时），**换文件名是唯一可靠的绕过方式**（`?v=` 参数实测无效）；源站备案把 `cdn.jsdelivr.net/gh/...@main` 换成 `raw.githubusercontent.com/.../main` 即可。
- pharaoh2012「看电视」等精简版用的是旧的内嵌格式，需用 `m3u_to_tvbox.py --mode embed` 生成的版本。
- 生成脚本：`m3u_to_tvbox.py`（proxy 经典格式 lives）、`build_tvbox_full.py`（同时产出纯点播 `tvbox_vod.json` 与合一 `tvbox.json`），均在直播工作流自动运行。

### 纯直播 m3u 入口（HTV 自定义直播源）

部分 App 用独立的「直播源地址」入口，直接填 m3u 即可：

```
https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/iptv.m3u
```

### 只显示自定义源（屏蔽 HTV 自带频道）

HTV 的自定义源是**追加**到内置源后面的，只填自定义地址不会屏蔽内置频道。正确做法：

1. 打开 HTV → **设置 → 直播源 → 默认源服务**
2. 把默认源服务**清空 / 选择无**（不要选内置源）
3. 在 **设置 → 自定义直播源** 填入上面的订阅地址
4. 退出并重新打开 HTV 生效

如果之前开通过内置增值源，也要在这里关掉；否则列表里仍会混有内置频道。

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
| `--workers` | 25 | 测活并发线程数（已下调以减少源站限流误杀，机器好可调高） |
| `--timeout` | 12 | 单个频道测活超时（秒，已上调以适配境外测国内源的延迟）；失败自动重试 1 次 |
| `--source-timeout` | 25 | 拉取单个源的超时（秒） |
| `--max-urls` | 3 | 每个频道最多保留几个源 URL（低配电视建议 2~3） |
| `--no-probe` | 关 | 跳过测活，纯合并（最快，但可能含失效源） |
| `--exclude-groups` | 读取 sources.json | 排除点播类分组，避免点播内容混进直播列表；设为空字符串则不排除 |
| `--write-health` | 关 | 把源健康度写回 sources.json（自动停用失效源、到期重试） |

## 五、实现逻辑

1. **拉取**：并发读取 `sources.json` 中所有启用的源（支持 m3u/m3u8 文本）
2. **解析**：提取 `#EXTINF` 的 tvg-name/id/logo/group-title 和下一行 URL
3. **去重**：按频道名归一化（去空格、去 4K/HD 后缀）分组；同名频道合并多个 URL 作为备份源
4. **测活**：并发对每个 URL 发 GET 请求读前 512 字节，能读到数据即视为存活（兼容 m3u8 和 ts/flv 二进制流）；失败重试 1 次、不支持 Range 的流自动退回普通 GET，降低境外测国内源的误杀
5. **EPG**：自动从各直播源头部的 `x-tvg-url` 提取节目单地址（https 优先、按提供的源数投票），写入 m3u 头部；也可在 `sources.json` 里手动设 `epg_url` 覆盖
6. **输出**：只保留有存活 URL 的频道，按主流直播 App 常见顺序 **央视 → 卫视 → 地方 → 港澳台 → 国际 → 体育 → 少儿 → 影视 → 新闻 → 纪录片 → 音乐 → 4K → 其他** 写入总 m3u（组内按频道号自然排序，CCTV-2 在 CCTV-10 前）；同时生成 `report.md` 统计报告

分组顺序和排除规则都在 `sources.json` 的 `category_order` / `exclude_groups` 里，改完同步即可生效，不用动脚本。

## 六、注意事项

- **GitHub Actions 在境外运行**，测活结果与国内电视实际网络可能不同：有些源在境外能通、国内不通，反之亦然。若发现个别频道在电视上播不了但报告显示存活，属正常现象，可手动在 App 里换源或换库。
- GitHub 定时任务是**尽力而为**，高峰期可能延迟几分钟；要更稳可以加第三方 cron 服务去触发 workflow_dispatch。
- 测活会真实访问各直播流，频道多时耗时较久（几千 URL × 12s 超时 ÷ 25 并发，含失败重试），工作流的 30 分钟超时通常足够。
- 所有直播源均由第三方提供，本项目不保证其可用性、稳定性和合法性；请自行评估合规风险。
