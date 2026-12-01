/*
 * 🔐 B站登录配置说明（drpy2）—— 参考热门 TVBox/影视仓源的标准做法
 *
 * 电视上无法弹窗登录，也不建议在遥控器搜索栏粘贴长串 Cookie。
 * 主流做法有两种（都在手机/电脑上操作一次，电视端自动生效）：
 *
 * 【方法一：App 环境变量 / 变量配置 —— 推荐】
 *   FongMi / 影视仓 / TVBox 的 drpy2 支持在 App 里配置「环境变量/站点变量」。
 *   在 App 设置里添加一个变量：  bili_cookie  =  你的B站完整Cookie
 *   B站点播源的 headers.Cookie 用 "$bili_cookie" 占位，引擎会自动替换成变量值。
 *   （Cookie 获取：浏览器登录 bilibili.com → F12 → Network → 任一请求 → Request Headers → Cookie，整串复制）
 *
 * 【方法二：远程 Cookie URL】
 *   把 Cookie 存到一个你自己可访问的纯文本 URL（如 GitHub Gist raw / 网盘直链），
 *   在 App 变量里设 bili_cookie_url = https://你的地址/cookie.txt
 *   B站点播源的「预处理」钩子会 fetch 该 URL 内容作为 Cookie。
 *
 * 【网盘登录】
 *   夸克/UC/阿里的扫码登录是 App 原生功能，在 FongMi/影视仓「设置→网盘配置/扫码登录」完成，
 *   不在 drpy 源范围内。
 *
 * 本源本身只是一个「说明页」（推荐/一级列出配置步骤），无需搜索、无需在电视上输入任何内容。
 */

var CK_UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36';

var rule = {
    title: '🔐B站登录说明(手机端配置)',
    host: 'https://www.bilibili.com',
    homeUrl: 'https://www.bilibili.com',
    url: 'https://www.bilibili.com/fyclass',
    detailUrl: 'https://www.bilibili.com/fyid',
    headers: { 'User-Agent': CK_UA },
    timeout: 8000,
    searchable: 0,
    quickSearch: 0,
    changeable: 0,
    filterable: 0,
    play_parse: false,

    /* 推荐：配置步骤说明（url 用 # 占位，点进去不播放） */
    推荐: `js:
        var vd = [
            { title: '【方法一·推荐】App里加变量: bili_cookie = 你的B站Cookie', img: '', desc: '手机App「设置→变量/环境变量」填一次，电视端自动生效', url: '#' },
            { title: 'B站Cookie获取: 浏览器登录bilibili.com→F12→Network→任一请求→Cookie整串复制', img: '', desc: '含 SESSDATA=; bili_jct=; DedeUserID=', url: '#' },
            { title: '【方法二】变量 bili_cookie_url = 你的Cookie文本直链(Gist/网盘)', img: '', desc: '源会 fetch 该URL自动取Cookie', url: '#' },
            { title: '【网盘登录】夸克/UC/阿里在App「设置→网盘配置/扫码登录」完成', img: '', desc: '非drpy源范围，App原生支持', url: '#' },
            { title: '不配置也能用: B站点播源免登录可搜索+720P播放', img: '', desc: 'Cookie只用于解锁1080P+/收藏', url: '#' }
        ];
        setResult(vd);
    `,

    一级: `js:
        setResult([
            { title: 'B站登录: 手机App变量 bili_cookie = 完整Cookie', img: '', desc: '电视端无需输入', url: '#' },
            { title: '网盘登录: App「设置→网盘配置/扫码登录」', img: '', desc: 'App原生功能', url: '#' }
        ]);
    `,

    二级: '*'
};
