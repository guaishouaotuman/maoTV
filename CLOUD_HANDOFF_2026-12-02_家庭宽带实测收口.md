# 云电脑交接 · 家庭宽带实测收口（2026-12-02）

> 给云电脑 WorkBuddy 拉取后继续优化使用。**接手第一步先读本文，再读 `交接_最新版优化说明_V21_V13_2026-12-02.md`。**
> 本机家庭宽带测试与排序优化环节已完成，当前正式版本为 **点播 v21 / 直播 v13**。

---

## 1. 当前状态

| 项目 | 当前值 |
|---|---|
| 点播正式版 | `output/vod_fongmi_v21.json` / `output/vod_tvbox_v21.json`，751 站，searchable 133 |
| 直播正式版 | `output/fongmi_live_v13.json` / `output/tvbox_live_v13.json` |
| 直播后备 m3u | `output/iptv2_v13.m3u`，335 频道 / 1682 线路 |
| 直播精选源 | `live/iptv_cctv_ws_v13.m3u`，77 条线路，已钉版 commit `4348581c` |
| 壁纸库 | `wallpapers/`，9 张 1920×1080，默认 `05-dark-sea.jpg` |
| 仓库 HEAD | 以 GitHub 仓库为准；发布主体 `4348581c`，钉版 `733e95ca`，报告修正 `3b0b7c94` |

正式订阅地址：

```text
FongMi 直播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/fongmi_live_v13.json
FongMi 点播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_fongmi_v21.json
TVBox  直播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/output/tvbox_live_v13.json
TVBox  点播: https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV/output/vod_tvbox_v21.json
```

**不要再发布 v19/v20/v11/v12 地址。** v20/v12 只保留作回滚锚点。

---

## 2. 家庭宽带三轮实测结论

判据：**3 次中 2 次及以上失败才沉底，单次失败只算抖动**。

| 项目 | R1 | R2 | R3 |
|---|---:|---:|---:|
| 直播出流 | 75/77 | 74/77 | 75/77 |
| EPG 字节 | 128045 | 0 | 9711118 |
| CMS 真搜索 | 16 | 14 | 14 |
| 点播 CMS 可达 | 32/39 | 30/39 | 30/39 |
| 外链 ext 可达 | 270/350 | 269/350 | 268/350 |

稳定失败直播线路：`CCTV5+`、`CCTV-3 (720p)`、`天津卫视`；`福建海峡卫视` 仅 1/3，按抖动降权保留。

EPG 体积波动大，判定为接口限速/超时问题，**不纳入排序依据**。

---

## 3. 本轮已落地改动

### 3.1 排序与配置

- 点播 v21：751 站零丢失，豆瓣固定第一，7 个平台源置顶；快车资源按三轮综合分排到第 8 位。
- 外链 JS/PY 按 ext 三轮稳定性排序；硬失败 ≥2/3 沉底但保留。
- csp 按 jar 类存在性排序，缺失类沉底保留。
- 直播 v13：后备 m3u 按实测可达域名加权，稳定失败线路沉底；精选源 77 条线路重排。
- 名称与图标：清理括号说明、`[NNNNms]` 时延与多余空格，共更名 642 条；统一为 🔍/🏆/⚡/🌀/📦 五类图标。

### 3.2 工程与文档

- 订阅地址报告改为版本号+推送戳：`maoTV订阅地址_V21_12022048.md/.html`；旧“最新版”已删除。
- `make_address_docs.py` 已参数化地址，不再硬编码 v3/v8。
- 新增壁纸库 `wallpapers/` 和清单 `index.json`。
- 已推送并 purge CDN；线上核验 4 份报告不含旧地址。

### 3.3 归档

旧版本文件已按审计建议移入 `archive/`，共 86 个移动 + 1 个删除：

- `archive/vod/`：旧点播 v1–v19（38）
- `archive/live/`：旧直播 v1–v11 跳转配置（22）
- `archive/m3u/`：`iptv2_v4`–`v10.m3u`（7）
- `archive/test-subscriptions/`：历史测试订阅（11）
- `archive/unversioned/`：无版本号旧产物（7）
- 删除重复报告 `reports/vod_fulltest_20261202_broadband.csv`
- `vod_fulltest_..._v3.log` 改名为 `..._r1.log`

保留在 `output/` 的回滚锚点：`vod_*_v20.json`、`fongmi_live_v12.json`、`tvbox_live_v12.json`、`iptv2_v11.m3u`（v13 派生源）。

---

## 4. 未决问题

1. 约 300 个 csp 类名在 jar 中不存在，已沉底但未隔离。
2. type3 平台源（B站/虎牙/KPL/CNFLIX/360/快车/B站直播）搜索与播放尚未真机验证。
3. 4 个假搜索仍在白名单复验中出现：`最大资源`、`茅台资源`、`AI漫剧[豪华·1098部]`、`建安`。
4. EPG 体积 128KB / 0 / 9.7MB 波动原因未定。
5. `PROJECT_HANDOFF.md`、`TASK_BOARD.md`、`OUTPUT_CHECKLIST.md` 的版本快照仍部分停留在 v19/v11，本次已追加收口说明，后续应整体对齐。

---

## 5. 云电脑下一步建议（按优先级）

### P0 — 立即处理

1. **类名门禁**  
   新增 `tools/check_csp_classes.py`，从实际 jar 提取类名，核对每个 csp 的 `api`/`spider`。参考 `niubihu1/tvbox` Rule 7。策略：不存在类的源先写入 `output/csp_quarantine.json`，主配置只保留类名存在者；CI 严格模式发现新增坏类即失败。

2. **type3 三层烟测**  
   新增 `tools/smoke_drpy.mjs`/`.py`：方法契约 → 真实 `drpy2.min.js` 引擎加载 → `probes` 依赖探活。把这 4 个历史 bug 做成断言：注释 `var rule`、钩子 `var d` 冲突、缺 `detailUrl`、常量未挂 `globalThis`。报告需标注“烟测通过 ≠ 真机可播”。

3. **合规拦截**  
   新增 `config/blocklist.json`（dmca/nsfw），接入 CI validate；README/订阅页统一加第三方源风险提示与权利反馈入口。参考 `iptv-org/iptv`。

### P1 — 工程化

4. 把三轮 2/3 判据、超时、并发、图床 BIG/BAD 名单抽到 `config/probe.json`，加入历史快照与连续失败次数。参考 `Guovin/iptv-api`。
5. 发布链路增加“上次成功”兜底：raw 校验 → 产物校验 → `release/latest.json` + 内容指纹 → purge → 失败不覆盖 latest。参考 `azhansy/ds-tvbox`。
6. 生成 `reports/status.json` 与健康快照，在订阅页展示 Top20/状态徽章。参考 `mylazily/ziyuanzhan`、`Lightconer/tvbox-ysc-config`。

### P2 — 体验

7. EPG 主备与超时降级。
8. 图床 BIG/BAD 名单配置化，前 20 席位禁止转圈源。
9. 真机验收矩阵化：分组/搜索/详情/播放/清晰度/登录态/频道身份抓帧。

---

## 6. 必须遵守的铁律

- 豆瓣永远 `sites[0]`。
- 7 个平台源保持 `sites[1..7]` 相对顺序；`tpl_*` ext 钉版不得改 `@main`。
- 点播地址不加 `@main`，只递增末尾版本号；直播用 `@main`。
- 直播静态产物与生成脚本必须同改，否则每小时 `update.yml` 会打回。
- HTTP 200 ≠ 可播；type3 搜索播放必须真机。
- 归档区文件不得作为正式地址发布。
- PAT/凭证不入库。
