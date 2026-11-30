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
| **直播改动** | 不变：固定 `@main .../fongmi_live_v3.json` | ⚠️ 地址不变，但**汇报时仍要列出 4 个地址**供你确认，并说明直播地址未变 |
| 纯文档 / 机制变更 | 不变 | ⚠️ 简要说明"本次未改配置/地址"，不必重列全部地址 |

> 核心：**只要点播出了新版本，就必须报新地址**；这是用户明确要求的交付动作。

---

## 二、输出哪几个地址（直播 / 点播分开，勿混填）

```
【FongMi 影视（推荐）】
直播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/fongmi_live_v3.json
点播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_fongmi_vN.json   ← N 为本次新版本

【TVBox / TVBoxOSC 老盒子】
直播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/tvbox_live_v3.json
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
直播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/fongmi_live_v3.json
点播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_fongmi_v【新N】.json
【TVBox / TVBoxOSC】
直播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/tvbox_live_v3.json
点播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_tvbox_v【新N】.json

版本：v【新N】（commit 【短SHA】）
已作废地址：v【旧N】及更早、@73be4835、@125bdf7、@8cf880a、@b82a225 等全部旧地址
验证：CDN HTTP 200，点播 【X】源 / 【Y】解析，直播 1813 行 / 691 台
```

---

## 四、报地址前必须做的 4 件事

1. **验证 CDN 生效**：`curl -s -o /dev/null -w "%{http_code}" "新地址?t=$(date +%s)"` 返回 200；核对源数/解析数、直播行数频道数符合预期。
2. **刷新缓存**（如需）：直播用 `https://purge.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/<file>`（**不带 `cdn.jsdelivr.net` 前缀**）；点播换新文件名即绕缓存。
3. **两份报告同步**：`/workspace/maoTV订阅地址_最新版.html` 与 `.md` 内容一致（同一 SHA），工作区**只留这两份**，旧报告删除。
4. **回写交接文档**：`PROJECT_HANDOFF.md` 第 2 节快照更新当前版本与 commit，并推仓库。

---

## 五、常见错误（务必避开）

| 错误 | 正确 |
|---|---|
| 只报点播、漏报直播 | 直播/点播 **4 个地址都要列** |
| 地址里带 `@SHA` 或 `@tag` | 点播只保留文件名末尾 `vN` |
| 直播地址也改成 `vN.json` 格式 | 直播固定 `@main .../fongmi_live_v3.json` |
| 报地址不说哪个有效、哪些作废 | **明确当前唯一有效 + 作废地址清单** |
| 没验证就报"新地址好了" | 必须 CDN HTTP 200 + 内容数量核对后再报 |
| HTML/MD 只更新一份、留旧报告 | 两份同步一致，工作区只留最新版 |
| 新旧地址混着给 | 只给当前唯一有效地址 |

---

## 六、给本地端的执行要点

- 每次你（本地端）完成优化，最后一步**按第三节模板把新版地址发给用户**，不要等用户来问。
- 若本次未改配置，回复一句"本次未改配置/地址，当前有效地址仍为 VN"即可，不必重列全部 4 个地址。
- 直播地址长期不变，用户电视端已填好则无需改动；仅在用户要求核对时列出。
- 报地址时用**仓库 API contents 端点**核对一致性，不要用可能被缓存的 CDN 页面判断。

---

**最后更新**：2026-11-30 12:17（云端）· 维护者：云电脑与本地电脑 WorkBuddy 共同维护
