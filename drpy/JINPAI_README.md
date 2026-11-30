# 金牌 drpy 源说明（v9 新增）

## 一、来源与结论

- 源文件：`D:\个人资料\WeChat Files\xwechat_files\fj8315_f80a\msg\file\2026-11\金牌.txt`
- 格式：海阔视界 v2 口令（`￥home_rule_v2￥base64://@金牌@<base64>`），解码后为 5,262 字符的 JSON。
- 改造方式：按 qist/tvbox 仓库主流 drpy 写法重写为 `drpy/jinpai.js`，使用 `js:` 字符串模板、`setResult(d)` 与全局 `VOD` 对象。
- **真机验证结果**：用户在 TVBoxOSC 上测试正常，已并入点播源 v9。

## 二、接口链路（可验证事实）

| 环节 | 接口 | 说明 |
|---|---|---|
| 首页/分类 | `/api/mw-movie/anonymous/video/list?pageNum=fypage&pageSize=30&sort=1&sortBy=1&type1=fyclass` | 返回 JSON，实测 30 条/页 |
| 搜索 | `/api/mw-movie/anonymous/video/searchByWordPageable?keyword=**&pageNum=fypage&pageSize=12&type=false` | 同一签名算法 |
| 详情 | `https://m.gs4x7nq4.com/detail/<vodId>` | HTML 内嵌转义 JSON，含 `episodeList` |
| 播放 | `/api/mw-movie/anonymous/v2/video/episode/url?clientType=3&id=<vodId>&nid=<nid>` | 返回 m3u8，实测可取真实地址 |

签名算法：`SHA1(MD5(query + "&key=cb808529bae6b6be45ecfab29a4889bc&t=" + 时间戳))`，通过 `sign` / `t` / `deviceId` / `Referer` 请求头传递。密钥来自源文件，未做改动。

## 三、本机验证记录（2026-11-30）

- 分类列表：返回 30 条真实影片，含标题、封面、备注。
- 详情：从页面 `episodeList` 提取到剧集 nid。
- 播放：lazy 阶段实时签名，取到可播放的 m3u8 地址。
- 用户真机：TVBoxOSC 导入 v9 后金牌站点正常。

## 四、文件与部署

| 文件 | 作用 |
|---|---|
| `drpy/jinpai.js` | drpy 脚本主体 |
| `drpy/drpy2.min.js` | 引擎副本（备用，实际 api 指向仓库已验证的 maoystv 引擎 URL） |
| `drpy/JINPAI_README.md` | 本说明 |
| `output/vod_tvbox_v9.json` | TVBox 点播配置，金牌位于 sites 首位 |
| `output/vod_fongmi_v9.json` | FongMi 点播配置，与 v9 内容相同 |

站点条目：

```json
{
  "key": "drpy_js_jinpai",
  "name": "📦 金牌[drpy]",
  "type": 3,
  "api": "https://gh-proxy.org/https://raw.githubusercontent.com/maoystv/api/refs/heads/main/JS/drpy2.min.js",
  "ext": "https://cdn.jsdelivr.net/gh/guaishouaotuman/maoTV@main/drpy/jinpai.js"
}
```

## 五、未纳入的站点

同批 9 个小程序中，网飞猫因服务端反爬无法获取数据（用户真机确认），其余 7 个依赖海阔视界专有运行时（`hiker://`、`x5_webview`、`evalPrivateJS` 等），不具备移植条件。详见本地工作区 `work/rules/改造报告.md`。

## 六、引用（MLA）

qist. “南瓜影视.js.” *qist/tvbox*, github.com/qist/tvbox/blob/master/js/南瓜影视.js. Accessed 30 Nov. 2026.

maoystv. “drpy2.min.js.” *GitHub*, github.com/maoystv/api/blob/main/JS/drpy2.min.js. Accessed 30 Nov. 2026.
