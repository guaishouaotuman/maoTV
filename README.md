# IPTV 源聚合器

自动从多个直播源库拉取 m3u → 按频道名去重合并 → 并发测活剔除失效源 → 输出一个总 m3u。
配合 GitHub Actions 定时运行，电视/盒子上只需订阅一个链接。

## 文件说明

| 文件 | 作用 |
|---|---|
| `merge_iptv.py` | 主脚本（纯标准库，Python 3.8+） |
| `sources.json` | **源清单 —— 以后加新源只改这个文件** |
| `.github/workflows/update.yml` | 定时工作流（每天 4 次，北京时间 06/12/18/23 点） |
| `output/iptv.m3u` | 生成的合并源（电视订阅这个） |
| `output/report.md` | 每次生成的统计报告 |

## 一、部署信息（已部署）

- 仓库：`https://github.com/guaishouaotuman/maoTV`（Public）
- 工作流：`.github/workflows/update.yml`，每天北京时间 06/12/18/23 点自动运行
- 已声明 `permissions: contents: write`，提交产物无需额外改仓库设置
- 如需手动验证：进入仓库 **Actions** 标签 → "更新 IPTV 合并源" → **Run workflow**

## 二、电视上订阅

在 HTV 的「设置 → 自定义直播源」填入：

```
https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/output/iptv.m3u
```

如果想加速访问，可套 GitHub 代理前缀（视网络情况选用）：

```
https://gh-proxy.com/https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/output/iptv.m3u
```

> 提示：raw.githubusercontent.com 在国内偶尔被污染或变慢。若电视上打不开，可改用 jsDelivr：
> `https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/iptv.m3u`

### 只显示自定义源（屏蔽 HTV 自带频道）

HTV 的自定义源是**追加**到内置源后面的，只填自定义地址不会屏蔽内置频道。正确做法：

1. 打开 HTV → **设置 → 直播源 → 默认源服务**
2. 把默认源服务**清空 / 选择无**（不要选内置源）
3. 在 **设置 → 自定义直播源** 填入上面的订阅地址
4. 退出并重新打开 HTV 生效

如果之前开通过内置增值源，也要在这里关掉；否则列表里仍会混有内置频道。

## 三、加新源 / 停用源（推荐用同步工具）

仓库里附带了 `sync_sources.py`，**加源一条命令搞定**：改本地清单 → 自动同步到仓库 → 立即触发定时任务 → 等待运行完成。

先配置令牌（一次即可，二选一）：
- 设环境变量 `GITHUB_PAT` 为你的 PAT；或
- 在脚本同目录放一个 `.pat` 文件，里面只写一行令牌（**不要提交到仓库**）

然后：
```bash
# 加一个新源（自动同步 + 立即触发运行）
python sync_sources.py add "新源名字" "https://example.com/playlist.m3u" --note "备注"

# 停用某源（按 name 匹配）：先 remove 再用 --disabled 加回
python sync_sources.py remove "源名字"
python sync_sources.py add "源名字" "原URL" --disabled

# 其它命令
python sync_sources.py list          # 列出所有源及开关状态
python sync_sources.py status        # 对比本地与仓库是否一致
python sync_sources.py sync          # 手动同步（内容一致时自动跳过）
python sync_sources.py sync --no-trigger  # 只同步文件，不触发运行
```

`add` / `remove` 默认会同步 + 触发；加 `--no-sync` 可只改本地、稍后统一 `sync`。

也可以直接编辑 `sources.json`，在 `sources` 数组里追加一条：

```json
{
  "name": "新源名字",
  "url": "https://example.com/playlist.m3u",
  "enabled": true,
  "note": "备注"
}
```

- `name`：随便起，用于报告里识别
- `url`：m3u / m3u8 订阅地址（txt 格式需先转 m3u）
- `enabled`：设为 `false` 可临时停用，不想删就改这个
- 改完用 `python sync_sources.py sync` 推上去，下次定时任务自动纳入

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
| `--workers` | 40 | 测活并发线程数，机器好可调到 60~80 |
| `--timeout` | 8 | 单个频道测活超时（秒） |
| `--source-timeout` | 25 | 拉取单个源的超时（秒） |
| `--max-urls` | 3 | 每个频道最多保留几个源 URL（低配电视建议 2~3） |
| `--no-probe` | 关 | 跳过测活，纯合并（最快，但可能含失效源） |
| `--exclude-groups` | 读取 sources.json | 排除点播类分组，避免点播内容混进直播列表；设为空字符串则不排除 |

## 五、实现逻辑

1. **拉取**：并发读取 `sources.json` 中所有启用的源（支持 m3u/m3u8 文本）
2. **解析**：提取 `#EXTINF` 的 tvg-name/id/logo/group-title 和下一行 URL
3. **去重**：按频道名归一化（去空格、去 4K/HD 后缀）分组；同名频道合并多个 URL 作为备份源
4. **测活**：并发对每个 URL 发 GET 请求读前 512 字节，能读到数据即视为存活（兼容 m3u8 和 ts/flv 二进制流）
5. **输出**：只保留有存活 URL 的频道，按固定顺序 **中央台 → 4K源 → 卫视 → 地方台 → 影视 → 港澳台 → 国际 → 其他** 写入总 m3u（组内按频道号自然排序，CCTV-2 在 CCTV-10 前）；同时生成 `report.md` 统计报告

分组顺序和排除规则都在 `sources.json` 的 `category_order` / `exclude_groups` 里，改完同步即可生效，不用动脚本。

## 六、注意事项

- **GitHub Actions 在境外运行**，测活结果与国内电视实际网络可能不同：有些源在境外能通、国内不通，反之亦然。若发现个别频道在电视上播不了但报告显示存活，属正常现象，可手动在 App 里换源或换库。
- GitHub 定时任务是**尽力而为**，高峰期可能延迟几分钟；要更稳可以加第三方 cron 服务去触发 workflow_dispatch。
- 测活会真实访问各直播流，频道多时耗时较久（几千 URL × 8s 超时 ÷ 40 并发 ≈ 几分钟），工作流的 30 分钟超时通常足够。
- 所有直播源均由第三方提供，本项目不保证其可用性、稳定性和合法性；请自行评估合规风险。
