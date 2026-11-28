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
| `output/iptv.m3u` | 生成的合并源（FongMi / HTV 直播源入口订阅这个） |
| `output/fongmi_live.json` | **FongMi 影视直播配置（主推，订阅这个）**：lives 为 http 直链引用；新文件名避开 jsDelivr 对旧文件的缓存 |
| `output/tvbox_live.json` | FongMi 直播配置（内容同上，旧文件名，镜像可能缓存旧格式，仅兼容旧引用） |
| `output/tvbox_live_tvbox.json` | TVBoxOSC 老版本直播配置（proxy 经典格式，备用） |
| `output/tvbox_vod.json` | 纯点播配置（只有 sites，FongMi / TVBox / 影视仓通用） |
| `output/tvbox.json` | 直播+点播合一完整配置（TVBoxOSC 全功能入口用，proxy lives） |
| `output/report.md` | 每次生成的统计报告 |

## 一、部署信息（已部署）

- 仓库：`https://github.com/guaishouaotuman/maoTV`（Public）
- 工作流：`.github/workflows/update.yml`，每小时自动运行（北京时间每小时第 5 分钟）
- 已声明 `permissions: contents: write`，提交产物无需额外改仓库设置
- 如需手动验证：进入仓库 **Actions** 标签 → "更新 IPTV 合并源" → **Run workflow**

## 二、电视上订阅（电视端主推 FongMi 影视）

> **选型结论**：电视端推荐用 **FongMi 影视**（FengMI / 蜂蜜影视，开源仓库 `FongMi/TV`）。
> 它会自动跳过失效线路——正好弥补本仓库直播源存活率约 40% 的短板；且生态持续活跃、
> 直播点播功能最全、向下兼容 TVBox 点播接口。以下地址以 FongMi 为主配置，TVBoxOSC 老设备见文末备用。

FongMi 的**直播和点播是两个独立入口**，分开填（这也是本仓库做配置分离的原因）：

### ① FongMi 直播入口（主推）

FongMi「设置 → 直播 → 配置地址」填：

```
https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/fongmi_live.json
```

> **务必用 `fongmi_live.json` 这个新文件名**：旧的 `tvbox_live.json` 曾被 jsDelivr 缓存成 proxy 老格式
> （FongMi 读不到、直播列表空白），`?v=` 参数实测无效，换新文件名才能立刻拿到正确内容。

这个 JSON 的 `lives` 是 FongMi 认识的 **http 直链远程引用**格式（`{"name","url":"<m3u地址>"}`），
内置 3 条线路（jsDelivr 主 / Fastly 备 / raw 源站），在 App 的「线路切换」里可切换。

> **为什么不用 proxy 格式**：FongMi 源码 `LiveConfig.initLive()` 把 `lives` 元素解析成 `Live`
> 对象，只读 `name/url/api/ext`，且 `LiveParser.getText()` 要求 `url` 以 http 开头。
> 老配置里的 `proxy://do=live&ext=...` 藏在它不读的层级里，所以直播列表为空。

**更简做法**：FongMi 也支持直接在「设置 → 直播 → 直播源地址」填 m3u 直链（无需走配置 JSON）：

```
https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/iptv.m3u
```

### ② FongMi 点播入口

FongMi「设置 → 点播 → 配置地址」填（只有 `sites`，TVBox / 影视仓 / OK 影视同样通用）：

```
https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/tvbox_vod.json
```

### ③ FongMi 的 EPG 与体验建议

- **EPG 节目单**：本仓库的 `iptv.m3u` 头部已写入 `x-tvg-url`（脚本从各直播源自动提取），FongMi 解析 m3u 时会自动带上节目单；也可在 FongMi「设置 → 直播 → EPG 地址」手动指定。
- **失效源**：FongMi 会自动跳过播放失败的线路，配合本仓库每小时测活，体验比 TVBox 原版更省心。
- **解码**：FongMi 用 EXO 播放器支持软/硬解，若个别频道音画不同步，到「播放设置」切换解码方式即可。

### 备用：TVBoxOSC / 老版本电视盒子

如果家里还有 TVBoxOSC 等只认 `proxy://` 经典格式的设备：

- **TVBoxOSC 直播配置**（proxy 经典格式）：
  ```
  https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/tvbox_live_tvbox.json
  ```
- **TVBoxOSC 合一版**（`sites` + `lives`，一个地址通吃）：
  ```
  https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/tvbox.json
  ```
- pharaoh2012「看电视」等精简版用旧的内嵌格式，需 `m3u_to_tvbox.py --mode embed` 单独生成。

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
