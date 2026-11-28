# 点播源聚合器（TVBox / 影视仓 / OK影视）

自动从多个点播配置源拉取 JSON → 清洗注释 → 展开多仓订阅 → 站点去重合并 → 输出两个订阅地址。
配合 GitHub Actions 定时运行，低配电视只需装一个轻量 App + 填一个配置地址。

**适用设备**：荣耀X1 等 2GB 内存电视。TVBox 类 App 本身很小（约 10~15MB），不吃内存；
点播源是纯文本配置，不占电视存储。

## 一、推荐 App（低配电视）

| App | 说明 | 下载地址 |
|---|---|---|
| **TVBoxOSC**（推荐） | 开源纯净壳，无广告，10~15MB，遥控器适配好，2GB 电视无压力 | https://github.com/j4Uq/TVBoxOSC/releases |
| 影视仓 | TVBox 衍生版，界面相近，同样轻量 | 见 youhunwl/TVAPP 聚合 |

> App 只是"壳"，本身不含片源。片源靠下面填的配置地址。装一个即可。

## 二、在 App 里填配置地址

App 安装后：设置 → 配置地址（或"点播地址"）→ 粘贴下面其中一个 → 确定。

**单仓聚合（推荐，开箱即用，966 个站点已合并）：**
```
https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/vod/output/单仓聚合.json
```

**多仓订阅（可在 App 内切换各源）：**
```
https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/vod/output/多仓订阅.json
```

国内 raw 慢或不通时用加速（二选一）：
```
https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/vod/output/单仓聚合.json
https://gh-proxy.com/https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/vod/output/单仓聚合.json
```

## 三、自动更新机制

- 工作流：`.github/workflows/update_vod.yml`，每天北京时间 **08:30 / 20:30** 自动跑
- 每次：拉取所有源（主/备地址回退）→ 剔除 `//` 注释 → `strict=False` 解析非法字符 → 中文域名自动 punycode → 展开多仓 → 站点按 key 去重 → 提交产物
- **测活以"源可达 + 可解析 + 站点数>0"为准**：点播站点 API 形态各异且依赖 spider jar，无法统一逐个探测；失效源自动回退到上次成功的缓存
- 手动触发：仓库 Actions → "更新点播聚合源" → Run workflow

## 四、加新源 / 停用源

用同步工具（需令牌，同直播工具）：
```bash
python sync_vod.py add "新源" "https://example.com/config.json" --note "备注"
python sync_vod.py add-multi "多仓源" "https://example.com/multi.json"   # 多仓订阅
python sync_vod.py remove "源名字"
python sync_vod.py list
python sync_vod.py status
python sync_vod.py sync
```
`add` 默认会同步到仓库并立即触发一次更新。

也可以直接编辑 `vod_sources.json`，在 `sources` 数组追加：
```json
{
  "id": "唯一英文id",
  "name": "显示名称",
  "enabled": true,
  "urls": ["主地址", "备用地址"]
}
```
`urls` 按顺序尝试，第一个能解析的生效。`enabled: false` 可临时停用。

## 五、文件说明

| 文件 | 作用 |
|---|---|
| `merge_vod.py` | 聚合主脚本（纯标准库） |
| `vod_sources.json` | **源清单 —— 加源只改这个** |
| `sync_vod.py` | 加源同步工具 |
| `../.github/workflows/update_vod.yml` | 定时工作流 |
| `output/单仓聚合.json` | 合并后的单仓配置（电视订阅这个） |
| `output/多仓订阅.json` | 多仓订阅（App 内可切换） |
| `output/vod/*.json` | 各源独立配置 |
| `output/vod/cache/*.json` | 失效回退缓存 |
| `output/vod_report.md` | 统计报告 |

## 六、本地手动运行

```bash
python merge_vod.py --config vod_sources.json --out-dir output --workers 10 --timeout 25
```

## 七、注意事项

- GitHub Actions 在境外运行，拉取结果与国内网络可能不同（部分源仅境外可访问）。
- 点播源均为互联网公开分享，版权归原作者，**仅供学习交流，请勿商用**；可用性和合法性请自行评估。
- 站点数量多不代表都能播放，个别站点失效属正常，App 内换源即可。
