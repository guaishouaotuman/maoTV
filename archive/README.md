# maoTV 历史归档区

本目录用于存放**已退出正式轮换**的历史产物。归档文件只供审计、回滚与历史对照，**不能作为当前订阅地址使用**。

## 当前正式版本

| 类型 | 正式版本 | 位置 |
|---|---|---|
| 点播 | v21 | `output/vod_fongmi_v21.json`、`output/vod_tvbox_v21.json` |
| 直播 | v13 | `output/fongmi_live_v13.json`、`output/tvbox_live_v13.json` |
| 直播后备 m3u | v13 | `output/iptv2_v13.m3u` |

上一版回滚锚点仍保留在主目录：`output/vod_*_v20.json`、`output/fongmi_live_v12.json`、`output/tvbox_live_v12.json`。

## 目录结构

| 目录 | 内容 | 说明 |
|---|---|---|
| `vod/` | 点播 v1–v19 | 历史配置，不再对外发布 |
| `live/` | 直播 v1–v11 跳转配置 | 历史配置，不再对外发布 |
| `m3u/` | `iptv2_v4`–`v10.m3u` | v11 仍留在 `output/`，作为 v13 派生源和重建脚本输入 |
| `test-subscriptions/` | `vod_test_*`、`vod_platform_*` | 历史真机测试订阅 |
| `unversioned/` | 无版本号旧产物 | 避免被误认为当前有效地址 |

完整移动清单：`archive/archive_manifest_20261202.json`。

## 使用原则

1. 归档区文件不参与 CI 自动发布，也不写入订阅地址报告。
2. 需要回滚时，先从归档区复制目标文件回 `output/`，同时同步修改订阅地址与文档，**不要直接把归档路径发给用户**。
3. 新增归档时，必须同步更新 `archive_manifest_*.json`。
4. 其他终端的智能体接手时，以根目录 `交接_最新版优化说明_V21_V13_2026-12-02.md` 和 `CLOUD_HANDOFF_2026-12-02_家庭宽带实测收口.md` 为准。
