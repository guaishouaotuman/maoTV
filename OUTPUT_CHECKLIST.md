# maoTV 任务完成输出文件清单（OUTPUT CHECKLIST）

> **用途**：每次 maoTV 优化任务完成后，云端 / 本地端**对照本清单逐项产出与核验**。任一必填项缺失 = 任务未完成，不得回复"已处理"。
> **关联**：规则见 `PROJECT_HANDOFF.md` 第 5/7 节；怎么派活见 `PROMPTS.md`；任务认领见 `TASK_BOARD.md`。
> **线上仓库**：`guaishouaotuman/maoTV`（Public，main）。

---

## 一、必产出文件总表（每次任务都要过一遍）

| # | 类别 | 文件 | 位置 | 何时更新 | 内容要求 | 验证方式 |
|---|---|---|---|---|---|---|
| 1 | 线上点播配置 | `vod_fongmi_vN.json`、`vod_tvbox_vN.json` | 仓库 `output/` | 点播有改动时 | 两份内容相同；文件名末尾 N 递增；豆瓣 jar 永久第一且唯一；T1 用 🌀；成人源已内容级审计 | CDN HTTP 200 + 源数/解析数符合预期 |
| 2 | 线上直播 m3u | `iptv2.m3u`（主）、`iptv.m3u`（镜像）、`htv.m3u`（纯净版） | 仓库 `output/` | 直播有改动时 | 全 8 组一台一频道多线路；998 线路零丢失；组内顺序不变、国际后置 | raw + CDN 行数一致（当前 1813 行 / 691 台） |
| 3 | 直播生成脚本 | `merge_iptv.py` | 仓库根目录 | **直播每次改动必改** | 静态产物与脚本同步；含 `quality_score`/`source_rank`/全分组多线路输出 | `python3 merge_iptv.py --no-probe` 验证下次重生成一致 |
| 4 | 版本台账 | `versions.json`（经 `versions.py`） | 本地 `/workspace/maoTV版本管理/` | 点播/直播出新版本时 | `add` 新 SHA → 滚动保留 3 版 → 清超出版本地快照 | `versions.py list` 显示新版本 |
| 5 | 标准版地址报告 | `maoTV订阅地址_最新版.html`、`maoTV订阅地址_最新版.md` | 本地工作区 + 仓库 `output/` | **每次优化后必产出** | 两份同步一致（同一 commit）；工作区**只留这两份**，旧报告删除；HTML 带 no-cache 与一键复制按钮；必含 10 个章节（见 `ADDRESS_OUTPUT.md` 四之二节）；用 `python make_address_docs.py --m3u <产物> --commit <SHA> --cache <缓存> --out-dir .` 生成，**不要手写** | 打开看到的地址 = 当前有效 SHA；两文件逐字节入库校验 |
| 6 | 交接文档 | `PROJECT_HANDOFF.md` | 仓库根目录 + 本地 | **每次任务必回写** | 第 2 节状态快照更新（当前 commit/版本/源数）；规则变更同步；commit 号更新 | 仓库与本地逐字节一致 |
| 7 | 经验库 | `HANDOFF_LEARNINGS.md` | 仓库根目录 + 本地 `.learnings/LEARNINGS.md` | 有新方法/教训时 | 新增 LRN 条目（编号递增），Summary/Details/Suggested Action/Metadata 齐全 | 两份内容一致 |
| 8 | 任务看板 | `TASK_BOARD.md` | 仓库根目录 | 每次任务认领/完成时 | `status` 改 `已完成`；`note` 写结论 + commit + 线上验证结果 | 看板状态与线上一致 |
| 9 | README 入口 | `README.md` | 仓库根目录 | 新增顶层文档时 | 顶部接手指引含 `PROJECT_HANDOFF.md`/`HANDOFF_LEARNINGS.md`/`TASK_BOARD.md`/`PROMPTS.md` 入口 | GitHub 页面可见指引 |

---

## 二、按任务类型的输出差异

### A. 点播迭代（加源 / 排序 / 过滤）
**必产出**：#1 配置（新 vN）、#4 台账、#5 地址报告、#6 交接、#8 看板、#7 经验库（有新方法时）
- 成人源：按第 6.3 节内容级审计，输出只给源名 + 命中数 + 比例。
- 排序：榜单骨架 + 本地实测浮动；新源 host 归一化去重，不动原有源顺序。
- 版本号：只递增文件名末尾 N（v8→v9），**不加 `@SHA`、不加 `@tag`**。

### B. 直播改动（合并 / 排序 / 加频道）
**必产出**：#2 m3u（三份）、#3 `merge_iptv.py`、**#5 标准版地址报告（HTML+MD，用 `make_address_docs.py` 生成）**、#6 交接、#8 看板、#7 经验库
- **静态产物 + 生成脚本必须同时改**，否则每小时 Actions 重生成会打回原形。
- 端到端验证：`python3 merge_iptv.py --no-probe` 确认下次重生成仍是"全分组一频道多线路、零丢失、顺序不变"。
- CDN 刷新：`purge.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/<file>`（不带 `cdn.jsdelivr.net` 前缀）。
- 直播地址不变（v3），报告中加说明即可。

### C. 回滚
**必产出**：#5 地址报告（临时地址）、#6 交接（注明回滚状态）、#8 看板
- `versions.py rollback 基准` → 取基准 SHA 完整地址（`@.../output/...`）→ 临时替换订阅地址。基准 `9a576f9256` 永久可用。

### D. 纯文档 / 机制变更（如本次）
**必产出**：#6 交接、#7 经验库、#8 看板，以及本次新增的顶层文档（如 `PROMPTS.md`）+ #9 README 入口。
- 线上配置与订阅地址**不动**，报告中注明"本次未改配置"。

---

## 三、命名与路径规范（易错点）

| 项目 | 正确写法 | 错误写法 |
|---|---|---|
| 点播地址 | `.../maoTV/output/vod_fongmi_v8.json`（只递增末尾 N） | `.../maoTV@main/output/vod_fongmi_v8.json`、`..._v8@tag.json`、长 SHA |
| 直播地址 | `.../maoTV@main/output/fongmi_live_v3.json` | 用点播文件名格式填直播 |
| CDN purge | `https://purge.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/iptv2.m3u` | 带 `cdn.jsdelivr.net` 前缀 |
| 版本台账 | `versions.py add <40位SHA> "描述" <源数>` | 手写台账、跳过 add |
| 工作区报告 | 只留 `_最新版.html` + `_最新版.md` | 保留历史报告副本 |

---

## 四、完成定义（DoD）勾选清单 —— 回复"完成"前逐项打勾

- [ ] 线上配置已推送并 CDN 验证 HTTP 200（点播源数/解析数、直播行数/频道数符合预期）
- [ ] 直播改动：静态产物 + `merge_iptv.py` 同时改，端到端验证下次重生成一致
- [ ] `versions.py` 台账已 add 新版本并滚动清理
- [ ] 标准版 HTML + MD 两份地址报告已用 `make_address_docs.py` 生成，同步一致，旧报告已删除，仓库 `output/` 也已同步
- [ ] `PROJECT_HANDOFF.md` 第 2 节状态快照已回写（commit/版本/源数）
- [ ] `HANDOFF_LEARNINGS.md` 与 `.learnings/LEARNINGS.md` 两份一致（有新方法时已加 LRN）
- [ ] `TASK_BOARD.md` 任务状态改 `已完成`，`note` 含结论 + commit + 验证结果
- [ ] 仓库与本地文件逐字节核对一致（API contents 端点，非 CDN 缓存）
- [ ] 回复用户时明确：当前唯一有效地址、作废地址、验证结果

---

## 五、验证方法（对照执行）

```bash
# 1) 线上验证（加时间戳绕缓存）
curl -s -o /dev/null -w "%{http_code}\n" "https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_fongmi_vN.json?t=$(date +%s)"
curl -s "https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/iptv2.m3u?t=$(date +%s)" | grep -c '^#EXTINF'

# 2) 直播脚本端到端（确认下次自动更新不回退）
python3 merge_iptv.py --no-probe

# 3) 仓库与本地一致性（GitHub API contents 端点，不用 CDN）
# 用 Git Data API 拉取文件 SHA/内容与本地逐字节比对
```

---

## 六、常见漏项（务必避开）

1. **只推静态、没改 `merge_iptv.py`** → 下个小时被 Actions 覆盖回退。
2. **地址报告只更新一份** → HTML/MD 必须同步一致，工作区只留这两份。
3. **忘了回写交接文档** → 另一端接手时信息滞后，违反双端协同定律守则 2。
4. **成人源只按名称过滤** → 必须内容级审计（第 6.3 节）。
5. **版本号加了 `@tag` 或长 SHA** → 只递增文件名末尾 N。
6. **未验证就宣称"已处理"** → 必须实际执行 + 线上验证 + 回写文档才可回复完成。

---

**最后更新**：2026-11-30 12:14（云端）· 维护者：云电脑与本地电脑 WorkBuddy 共同维护
