# 任务完成后输出新版地址规范（ADDRESS OUTPUT）

> **用途**：每次 maoTV 任务完成后，**必须主动给用户输出新版订阅地址**——这是任务的最后一步交付，不可省略。本地端 / 云端都对照本规范执行。
> **关联**：地址清单见 `PROJECT_HANDOFF.md` 第 3 节；交付文件见 `OUTPUT_CHECKLIST.md`；派活见 `PROMPTS.md`。
> **线上仓库**：`guaishouaotuman/maoTV`（Public，main）。

---

## 一、什么时候必须输出新版地址

| 任务类型 | 地址是否变化 | 是否必须输出 |
|---|---|---|
| **点播改动**（加源/排序/过滤/解析） | 变：文件名 `vN → v(N+1)` | ✅ **必须输出新点播地址** |
| **回滚** | 变：临时换成基准 SHA 地址 | ✅ **必须输出回滚地址**，并注明是临时 |
| **直播改动** | 变：文件名 `live_vN → live_v(N+1)`，指向的 `iptv2_vN.m3u` 同步换名 | ✅ **必须输出新直播地址**并说明电视端需重填（换路径是绕缓存的唯一可靠手段） |
| 纯文档 / 机制变更 | 不变 | ⚠️ 简要说明"本次未改配置/地址"，不必重列全部地址 |

> 核心：**只要点播出了新版本，就必须报新地址**；这是用户明确要求的交付动作。

---

## 二、输出哪几个地址（直播 / 点播分开，勿混填）

```
【FongMi 影视（推荐）】
直播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/fongmi_live_vN.json
点播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_fongmi_vN.json   ← N 为本次新版本

【TVBox / TVBoxOSC 老盒子】
直播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/tvbox_live_vN.json
点播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_tvbox_vN.json    ← N 为本次新版本
```

- **直播只有 `lives`、点播只有 `sites`**，两者格式不同不可互换；FongMi 与 TVBox 的直播格式也不同，不可互换。
- 点播地址**只递增文件名末尾 N**：`v8 → v9`，**不加 `@SHA`、不加 `@tag`**（`@v4` 段已废弃）。
- 换新文件名 = 新路径，可绕开 jsDelivr 顽固缓存。
- 永久回滚基准（仅回滚时用，含长 SHA）：`.../maoTV@9a576f92569ffa4ba109d0f3a63a310e971133c0/...`

---

## 三、回复格式模板（直接复制填写）

```
本次任务：【做了什么】
当前唯一有效订阅地址：
【FongMi 影视（推荐）】
直播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/fongmi_live_vN.json
点播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_fongmi_v【新N】.json
【TVBox / TVBoxOSC】
直播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/tvbox_live_vN.json
点播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_tvbox_v【新N】.json

版本：v【新N】（commit 【短SHA】）
已作废地址：v【旧N】及更早、@73be4835、@125bdf7、@8cf880a、@b82a225 等全部旧地址
验证：CDN HTTP 200，点播 【X】源 / 【Y】解析，直播 1813 行 / 691 台
```

---

## 四、报地址前必须做的 4 件事

1. **验证 CDN 生效**：`curl -s -o /dev/null -w "%{http_code}" "新地址?t=$(date +%s)"` 返回 200；核对源数/解析数、直播行数频道数符合预期。
2. **刷新缓存**（如需）：直播用 `https://purge.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/<file>`（**不带 `cdn.jsdelivr.net` 前缀**）；点播换新文件名即绕缓存。
3. **两份报告同步**：`maoTV订阅地址_最新版.html` 与 `.md` 内容一致（同一 SHA），工作区**只留这两份**，旧报告删除。
4. **回写交接文档**：`PROJECT_HANDOFF.md` 第 2 节快照更新当前版本与 commit，并推仓库。

---

## 四之二、标准版报告文件（每次优化后必须产出）

**文件对**（工作区只留这两份，仓库同步到 `output/`）：

| 文件 | 用途 |
|---|---|
| `maoTV订阅地址_最新版.md` | 纯文本版（浏览器不缓存，作为内容的事实源） |
| `maoTV订阅地址_最新版.html` | 可视版（深色主题 + 一键复制按钮，带 `no-cache` 标签） |

**生成方式**（不要手写，用脚本产出，保证两版一致）：

```bash
python make_address_docs.py \
  --m3u output/iptv2_vN.m3u \
  --commit <本次 commit> \
  --cache line_cache.json \
  --dead <本次剔除的死频道数> \
  --out-dir .
```

脚本已固化在仓库根目录，并已接入 `run_live_pipeline.sh`（第 4b 步）与 CI。

**两份文件必须包含的章节**（缺一不可）：

1. 标题与版本头（点播 vN / 直播 v3 / 日期 / 头像 / commit）
2. **本次变更摘要**（3 条：做了什么、为什么、结果）
3. FongMi 影视表格（直播 / 点播两行）
4. TVBox / TVBoxOSC 表格（直播 / 点播两行）
5. **纯文本地址代码块**（4 个地址，方便整段复制）
6. 本次改动明细（规则层 / 实测核验 / 排序判据，各配数据表）
7. 分组构成表（分组 / 频道 / 线路）
8. 点播现状（源数 / 解析数 / 排序规则）
9. 关于浏览器缓存说明
10. 版本管理表（基准 + 迭代 -2/-1 + 当前点播 + 当前直播）

**直播有变化时**，第 6 节必须写清**可验证的实测结论**（例如「中央六台第一个源实际是中央五台」这类张冠李戴的实测核对结果、线路可用率的量化前后对比），而不是只写"已优化"。

**推仓库**：两份文件同时提交到仓库根目录与 `output/` 下，便于线上直接查阅。

---

## 五、常见错误（务必避开）

| 错误 | 正确 |
|---|---|
| 只报点播、漏报直播 | 直播/点播 **4 个地址都要列** |
| 地址里带 `@SHA` 或 `@tag` | 点播只保留文件名末尾 `vN` |
| 直播地址沿用旧 vN 不迭代 | 直播同样递增 vN，且跳转文件指向的 m3u 必须同步换名，否则内容层仍是旧缓存键 |
| 报地址不说哪个有效、哪些作废 | **明确当前唯一有效 + 作废地址清单** |
| 没验证就报"新地址好了" | 必须 CDN HTTP 200 + 内容数量核对后再报 |
| HTML/MD 只更新一份、留旧报告 | 两份同步一致，工作区只留最新版 |
| 新旧地址混着给 | 只给当前唯一有效地址 |

---

## 六、给本地端的执行要点

- 每次你（本地端）完成优化，最后一步**按第三节模板把新版地址发给用户**，不要等用户来问。
- 若本次未改配置，回复一句"本次未改配置/地址，当前有效地址仍为 VN"即可，不必重列全部 4 个地址。
- 直播每次优化必须迭代 vN（跳转文件 + m3u 同步换名），并明确告知用户电视端需重新填一次直播地址；固定名会导致 CDN/盒子缓存滞留旧内容。
- 报地址时用**仓库 API contents 端点**核对一致性，不要用可能被缓存的 CDN 页面判断。

---

**最后更新**：2026-11-30 22:20（本地端）· 新增「四之二、标准版报告文件」一节，明确每次优化后必须产出 HTML+MD 两份标准文件并用 `make_address_docs.py` 生成
