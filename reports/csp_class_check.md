# csp 类名门禁报告（2026-12-02 22:21:17）

- 配置：`../tmp/v21_with_bad.json`
- 内置 jar spider 类：**183** 个
- csp 站点：**363**（OK 70 / 灰区 18 / 坏源 275）
- 较基线新增坏类：**1**

## 判定依据
`type3 + api=csp_Xxx` 需在 jar 找到 `com.github.catvod.spider.Xxx`；找不到即加载必失败。

## 坏源清单（建议隔离，先隔离不硬删）

| 站点 | api | 搜索 | 原因 |
|---|---|---|---|
| 📦 肥猫APP | `csp_AppQi` | 1 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 金牌影视1 | `csp_Jpys` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 潮流APP | `csp_AppRJ` | 1 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 干饭APP | `csp_AppDrama2` | 1 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 光盘APP | `csp_AppQi` | 1 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 再来APP | `csp_AppDrama2` | 1 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 韩圈APP | `csp_Hxq` | 1 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 一起APP | `csp_AppYQK` | 1 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 咕噜APP | `csp_Gulu` | 1 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 蔬菜APP | `csp_AppGet` | 1 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 火火影视 | `csp_SaoHuo` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 热播影视 | `csp_AppRJ` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 糯米影视 | `csp_Wwys` | 1 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 游戏直播 | `csp_Alllive` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 六月有声 | `csp_TingBook` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 闪电秒播 | `csp_WexAiYueYueGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 樱花动漫1 | `csp_YHDM` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 魔都动漫1 | `csp_DMmoduAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 魔都动漫2 | `csp_AnimeAiMoDuGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 大鹅1080P | `csp_YunDuo` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 高清网jar | `csp_Gaoqing` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 皮皮虾jar | `csp_Ppxzy` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 荐片不卡 | `csp_JPJGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 文采秒播 | `csp_JpysGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 韩剧秒播1 | `csp_WexAiHanXiaoQuanGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 独播秒播 | `csp_WexAiDuBoKuGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 文才秒播 | `csp_WexAiWenCaiGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 贱片秒播 | `csp_WexAiJianPianGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 下饭秒播 | `csp_WexAiJuXiaFanGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 师兄秒播 | `csp_WexAppV7Guard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 粉猪秒播 | `csp_WexAppV7Guard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 伊影秒播 | `csp_WexAiYiYsGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 热播秒播 | `csp_WexAiReBoGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 伯伯秒播 | `csp_WexAiBoBoGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 韩剧秒播2 | `csp_HxqAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 金牌秒播 | `csp_JinPaiAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 秋天秒播 | `csp_NewGrV2Amns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 懂片秒播 | `csp_DongPian` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 苹果IJK | `csp_LiteApple` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 欢视多线 | `csp_AppTT` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 南瓜多线 | `csp_NanGua` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 热播多线 | `csp_AppTTGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 低端外剧 | `csp_Ddrk` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 厂长不卡 | `csp_NewCz` | 1 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 原创不卡 | `csp_YCyz` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 比特不卡 | `csp_BttwooGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 酷看 | `csp_Kkys` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 率率 | `csp_AppLd` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 光影多线 | `csp_AppSxGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 播客多线 | `csp_AppSxGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 奥特多线 | `csp_AueteGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 泥巴墙 | `csp_Nbys` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 爱看采集1 | `csp_WexAiIkanBotGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 漫短小红 | `csp_ManJuAiHongGuoGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 金牌影视2 | `csp_Glod` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 蜻蜓广播 | `csp_QingTing` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 我的天懿 | `csp_MyTianYi` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 星光 | `csp_Xkyk` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 资源中心 | `csp_MyAllAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 经典推荐 | `csp_XxxgAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 下饭推荐 | `csp_XfdhAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 师兄APP | `csp_AppV7Amns` | 1 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 浮舟APP | `csp_AppV7Amns` | 1 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 七味4K | `csp_QiweiAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 逸动4K | `csp_SheQuydAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 蜗牛4K | `csp_SheQuwonAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 橘汁快速 | `csp_JuzhiAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 热播快速 | `csp_RbysAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 杜北快速 | `csp_DubkAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 爱看采集2 | `csp_AiBotAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 爱瓜墙外 | `csp_AiGuaAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 U视墙外 | `csp_YspAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 欧乐墙外 | `csp_OlyyAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 壹帆墙外 | `csp_AiyfAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 应用商店 | `csp_StoreAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 壁纸商店 | `csp_WPbzmAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 金牌APP | `csp_AppMuou` | 1 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 影侠影视 | `csp_DyXia` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 橘子影视 | `csp_AppDramaV5` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 师兄影视 | `csp_DaShiXiong` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 糖豆舞蹈 | `csp_AppTd` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 听风知秋 | `csp_zhiqiu` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 韩圈影视 | `csp_FishHxq` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 影巢jar | `csp_Hdh` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 南瓜jar | `csp_NanGua` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 更新日期:侏罗纪 | `csp_Y360Amns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 共和动漫 | `csp_AnimeAiGongHeGuoGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 次元动漫 | `csp_AnimeCiYuanChengGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 巴士动漫1 | `csp_DmBus` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 嗷嗚动漫 | `csp_DMlmmAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 新帆动漫 | `csp_DMxifanAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 牛来动漫 | `csp_DMoxAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 星绘动漫 | `csp_XingHui` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 番薯动漫 | `csp_FanShu` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 西瓜动漫 | `csp_XgAnime` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 小兔少儿 | `csp_TuXiaoBei` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 小虎少儿 | `csp_BeiLeHu` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 戏曲秒播 | `csp_MusicAiLiYuanGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 易听音乐带歌词 | `csp_MusicGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 八八看球 | `csp_Sir88Guard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 跳舞教学 | `csp_MusicAiTangDouGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 小酷音乐 | `csp_MusicAiKuWoaGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 易听音乐 | `csp_MusicAi163Guard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 酷听音乐1 | `csp_MusicAiKuWoGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 戏曲大全 | `csp_Xiqu` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 说球回放 | `csp_Jzb` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 本地数据库 | `csp_LocalDB` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 糯米秒播 | `csp_Nmyswv` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 漫短小喜 | `csp_ManJuAiXiFanGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 酷听音乐2 | `csp_KuwoAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 HDmolijar | `csp_Moli` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 摸鱼壁纸库 | `csp_Wallpaper` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 可可多线 | `csp_Kekys` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 初心音乐 | `csp_ChuXin` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 音范丝jar | `csp_Gaoqing` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 哔滴jar | `csp_Bdys01` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 橙子音乐 | `csp_CzyyAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 独播影视 | `csp_Duboku` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 冬瓜动漫 | `csp_DMxiguaAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 爱听音乐 | `csp_AiTingMusic` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 电影天堂 | `csp_DyGod` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 无损音乐 | `csp_Music24bit` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 枕霜APP | `csp_AppUn` | 1 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 漫剧小龙 | `csp_ManJuAiHuoLongGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 美剧迷jar | `csp_Meijumi` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 宝宝儿歌 | `csp_ChildrenAiBaoBaoGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 蜻蜓电台1 | `csp_MusicAiQingTingGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 摸鱼媒体库 | `csp_FishDrive` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 漫短小马 | `csp_ManJuAiHeMaGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 卡卡综合 | `csp_SoKaKaGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 轮回舞曲 | `csp_MusicAiLunHuiGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 DJ悠悠 | `csp_Djuu` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 布谷音乐 | `csp_Buguyy` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 巴士动漫2 | `csp_Dm84Guard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 稀饭动漫 | `csp_AnimeXiFanGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 央视综合 | `csp_CntvSpider` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 团长jar | `csp_TZFile` | 1 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 校长jar | `csp_XiaoZhang` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 七妹 | `csp_QnMp4` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 贝贝儿歌 | `csp_ChildrenAiBeiWaGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 库库音乐 | `csp_KuKuMusic` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 唐人街飞 | `csp_Tangrenjie` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 纸鸢动漫 | `csp_AppGhg` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 趣盘搜jar | `csp_Funletu` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 酷狗音乐2 | `csp_KuGouAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 奶酪秒播 | `csp_T4Guard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 原盘4K | `csp_ZhinanAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 兰芷APP | `csp_AppUn` | 1 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 三六影视 | `csp_Kan360` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 蜻蜓电台2 | `csp_QTfmAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 VodDIY | `csp_DiyVodGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 新视觉jar | `csp_Xinshijue` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 追剧jar | `csp_TTian` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 虎牙Live | `csp_HuyaLiveAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 PG百度 | `csp_PgDouban` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 虎牙直播1 | `csp_LiveAiHuYaGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 虎牙直播2 | `csp_Huya` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 板凳4K | `csp_BanDeng` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 花卷4K1 | `csp_AiNewHuaJuanGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 观影4K1 | `csp_AiNewGuanYingGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 七味4K | `csp_AiQwMkvGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 盘库4K | `csp_AiNewPianKuGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 虎斑4K | `csp_AiNewHuBanGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 木偶4K1 | `csp_AiNewMuOuGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 多多4K1 | `csp_AiNewDuoDuoGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 快影4K | `csp_AiNewKuaiYingGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 蜡笔4K | `csp_AiNewLaBiGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 剧透4K1 | `csp_AiNewJuTouGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 原盘4K | `csp_AiNewZhiNan4KGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 蜗牛4K1 | `csp_AiNewWoNiu4KGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 逸动4K | `csp_AiNewYiDong4KGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 Emby4K | `csp_EmbyGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 观影4K2 | `csp_Gying` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 观影4K3 | `csp_GuanYing` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 4KFox | `csp_Wofox` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 4K指南 | `csp_Xxzn` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 简搜4K | `csp_JianSou` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 花卷4K2 | `csp_HjZhenCai` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 剧透4K2 | `csp_Star2` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 木偶4K2 | `csp_FishCloud` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 摆烂4K | `csp_App88` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 晚晴4K | `csp_AppZy` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 秋水4K | `csp_AppZy` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 煮雪4K | `csp_App88` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 青禾4K | `csp_Luck` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 开饭4K | `csp_KaiFan` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 歇会4K | `csp_XieHui` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 上头4K | `csp_ShangTou` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 发呆4K | `csp_FaDai` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 晃悠4K | `csp_HuangYou` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 躺平4K | `csp_TangPing` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 等风4K | `csp_DengFeng` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 流映4K | `csp_KanJu` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 凝光4K | `csp_NiuLai` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 素笺4K | `csp_NiuLai` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 指南4K | `csp_KZN` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 蜗牛4K2 | `csp_WoNiu` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 多多4K2 | `csp_FishCloud` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 双星4K | `csp_ShuangXing` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 云集4K | `csp_DianYingYunJi` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 4KHDRjar | `csp_FourKHDR` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 赖床4K | `csp_LaiChuang` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 移动4K | `csp_Yidong4K` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 Emby0014K | `csp_EmbyDiyGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 小北云视 | `csp_VideoX` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 星星短剧 | `csp_XydjAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 PG豆瓣 | `csp_PgDouban` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 哔哩影视1 | `csp_BiliPGC` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 哔哩Live | `csp_BiliveAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 合集哔哩 | `csp_BiliAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 歌曲哔哩 | `csp_BiliAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 玩偶4kjar | `csp_Wo4k` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 明星MV | `csp_BiliGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 公众号:挺好分享 | `csp_DouDouGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 免费分享 | `csp_NewDouBanGuard` | 1 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 网络数据库合集 | `csp_NetworkDB` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 PG夸克 | `csp_PgDouban` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 PG优熙 | `csp_PgDouban` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 PG123 | `csp_PgDouban` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 PG移动 | `csp_PgDouban` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 网络数据库KTV | `csp_KTV` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 哔哩直播1 | `csp_LiveAiBiLiGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 哔哩戏曲 | `csp_BiliGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 斗鱼直播1 | `csp_LiveAiDouYuGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 斗鱼直播2 | `csp_Douyu` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 吃瓜看球 | `csp_LiveGzGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 短剧好看 | `csp_DuanJuAiHaoKanGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 短剧小猫 | `csp_DuanJuAiQiMiaoGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 短剧星星 | `csp_DuanJuAiXingYaGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 短剧小薇 | `csp_DuanJuAiWeiGuanGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 KTV音乐 | `csp_MusicAiIKtvGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 飞球体育1 | `csp_SportAiFeiQiuGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 球通体育1 | `csp_SportAiKanQiuTongGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 八八体育 | `csp_SportAiKanqiuGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 咖啡体育1 | `csp_SportAiKaFeiGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 WWE体育 | `csp_SportAiWweGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 快手直播 | `csp_KuaiShou` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 短剧2 | `csp_JuheShortDrama` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 盒马短剧 | `csp_HemaAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 短剧推荐 | `csp_HgdhAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 嗷嗚短剧 | `csp_HgggAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 豪堪短剧 | `csp_HHkkAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 拜拜短剧 | `csp_BddjAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 围观短剧 | `csp_WgdjAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 短剧聚合 | `csp_DJHub` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 小枫秒播 | `csp_WexFengYe4KGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 厂长秒播 | `csp_Cz4k` | 1 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 哔哩影视2 | `csp_BiliYsGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 夸克分享jar | `csp_QuarkShare` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 哔哩直播2 | `csp_BiliLive` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 推送 | `csp_Quark` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 短剧AI | `csp_DuanJuCen` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 球通体育2 | `csp_QiutongTY` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 叭叭体育 | `csp_BbkqLiveAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 红红短剧 | `csp_HonHon` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 咖啡体育2 | `csp_KafLiveAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 摔跤体育 | `csp_ShuaiJiao` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 音悦台jar | `csp_Yinyuetai` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 UC分享jar | `csp_UCShare` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 喵喵短剧 | `csp_QmdjAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 919体育 | `csp_C919TY` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 超全体育 | `csp_Sir88` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 飞球体育2 | `csp_FeiqLiveAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 KTVjar | `csp_Iktv` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 有声小说 | `csp_Tingshu275Guard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 听友有声 | `csp_TingYou` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 海盗听书 | `csp_TingChina` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 嗷嗚听书 | `csp_TSaowuAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 富强听书 | `csp_TStyAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 小马听书 | `csp_BookHeMaGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 爱上听书 | `csp_BookAi23TingShuGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 小红听书 | `csp_BookHongGuoGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 文明听书 | `csp_TStzgAmns` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 📦 悦庭听书 | `csp_BookAiYueTingGuard` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |
| 🧪测试坏源 | `csp_ZZZNeverExist999` | 0 | 内置 jar 无此类且无自带 jar → 当前配置下必然加载失败 |

## 灰区（自带外部 jar，待真机核实，**勿自动隔离**）

| 站点 | api | jar |
|---|---|---|
| 📦 秒看 | `csp_AppGet` | https://xiuxiu-pro.meitudata.com/posters/5199d8f8bcbe3c6d6938ded33cb90596.png |
| 📦 美剧影视 | `csp_KmeiJu` | https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/vodlib/libs/jar/Panda.jar |
| 📦 素白影视 | `csp_SuBaiBai` | https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/vodlib/libs/jar/Panda.jar |
| 📦 爱看影视 | `csp_Ikan` | https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/vodlib/libs/jar/Panda.jar |
| 📦 疯狗影视 | `csp_FengGo` | https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/vodlib/libs/jar/Panda.jar |
| 📦 天天影视 | `csp_TTian` | http://tv.nxog.top/m/jar.php?id=ou;md5;59a98ed1869e26027a3ff8d6070003f8 |
| 📦 小窗 | `csp_Huban` | https://gitee.com/zj521jj/little-tiger-spot/raw/master/jar/HubanTC.jar |
| 📦 次元城 | `csp_Cycdm` | https://jihulab.com/zhulr7765/tvbox/-/raw/main/jar/spider.jar |
| 📦 至臻影视 | `csp_Netfixtv` | https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/vodlib/libs/jar/Panda.jar |
| 📦 毛驴影视 | `csp_MaoLv` | https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/vodlib/libs/jar/Panda.jar |
| 📦 Fre影视 | `csp_FreeOK` | https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/vodlib/libs/jar/Panda.jar |
| 📦 圣城影视 | `csp_SC1080` | https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/vodlib/libs/jar/Panda.jar |
| 📦 剧圈影视 | `csp_Juqq` | https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/vodlib/libs/jar/Panda.jar |
| 📦 小学课堂 | `csp_BiliJs` | https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/vodlib/vox.jar |
| 📦 初中课堂 | `csp_BiliJs` | https://raw.githubusercontent.com/guaishouaotuman/maoTV/main/vodlib/vox.jar |
| 📦 柠檬 | `csp_Nmvod` | https://gh-proxy.org/https://raw.githubusercontent.com/maoystv/6/refs/heads/main/jar/fxz250711.jar;md5;9ab53f593c034c2b8 |
| 📦 蝴蝶 | `csp_Xdai` | https://gh-proxy.org/https://raw.githubusercontent.com/maoystv/6/refs/heads/main/jar/fxz250711.jar;md5;9ab53f593c034c2b8 |
| 📦 移动 | `csp_YDjisu` | https://gh-proxy.org/https://raw.githubusercontent.com/maoystv/TV/refs/heads/master/jar/分享者YD.jar |

## ⚠ 新增坏类（相对基线）

- `csp_ZZZNeverExist999`
