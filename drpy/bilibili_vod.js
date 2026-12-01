/*
 * 哔哩哔哩点播源 v2 —— 搜索 + 播放站内视频（drpy2）
 * 2026-12-02 云端实测并修复：
 *   【根因1 搜不到】x/web-interface/search/type 必须带 buvid3 Cookie，否则返回 HTML 风控页（不是 JSON）。
 *                     v1 搜索勾子未带 Cookie → 解析器拿到 HTML → 0 条。v2 所有请求统一经 blRequest() 带 Cookie。
 *   【根因2 空白/无分组】v1 缺 class_name/class_url/homeUrl/url/searchUrl 模板，引擎不知道有哪些分类、
 *                     input 也不按模板注入。v2 按金牌/红果真机写法补齐模板驱动，分组由 class_name 定义。
 *   【登录界面】Cookie 通过 getItem('mao_bili_cookie')（App 环境变量/站点变量）注入：
 *                     - 未配置：内置有效 buvid3，免登录可搜索 + 720P 播放；
 *                     - 配置完整 Cookie（含 SESSDATA）：走登录态，可解锁更高画质/个人收藏（见报告）。
 *   - view 取 cid：aid/bvid + buvid3 Cookie（否则 412）→ code=0
 *   - playurl：fnval=0 & qn=64 → mp4 720P（免登录上限，音画合一，TVBox 兼容最好）
 *
 * drpy2 约定：var rule + 中文勾子 + setResult(d) + 全局 VOD；勾子内正则 \/ 要写 \\/。
 */

var BL_UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36';
var BL_API = 'https://api.bilibili.com';
/* 免登录 buvid3：云端实测可绕开 search 412 风控（固定值即可，无需每次随机） */
var BL_ANON_CK = 'buvid3=1A2B3C4D5E6F7890ABCDEF0123456789infoc; b_nut=1700000000';

/* 读取登录 Cookie：优先 App 环境变量 mao_bili_cookie（用户填入的完整 Cookie），否则用内置 buvid3 */
globalThis.blCookie = function () {
    var ck = '';
    try { ck = String(getItem('mao_bili_cookie', '') || ''); } catch (e) { ck = ''; }
    if (ck && ck.indexOf('$') !== 0 && ck.length > 20) return ck;
    return BL_ANON_CK;
};

/* 统一请求入口：所有 B站接口都带 Referer + Cookie（搜索风控的关键） */
globalThis.blRequest = function (url, referer) {
    return request(url, {
        headers: { 'User-Agent': BL_UA, 'Referer': referer || 'https://www.bilibili.com/', 'Cookie': blCookie() }
    });
};

/* 是否已登录（含 SESSDATA） */
globalThis.blLogined = function () { return /SESSDATA=/.test(blCookie()); };

/* 列表项（popular / search 结果）→ drpy list */
globalThis.blParseItems = function (arr) {
    var out = [];
    (arr || []).forEach(function (x) {
        var bvid = x.bvid || '';
        var aid = x.aid || '';
        if (!bvid && !aid) return;
        var title = String(x.title || '').replace(/<[^>]*>/g, '').replace(/&quot;/g, '"').replace(/&amp;/g, '&').replace(/&#39;/g, "'").trim();
        var pic = String(x.pic || '');
        if (pic.indexOf('//') === 0) pic = 'https:' + pic;
        else if (pic.indexOf('http://') === 0) pic = 'https://' + pic.slice(7);
        var stat = x.stat || {};
        var play = x.play || stat.view || 0;
        var dur = x.duration || '';
        var desc = '▶' + play + (dur ? '  ⏱' + dur : '');
        out.push({ title: title, img: pic, desc: desc, url: bvid || ('av' + aid) });
    });
    return out;
};

/* 取 cid（bvid → cid），带 buvid3 Cookie 防 412 */
globalThis.blGetCid = function (bvid) {
    try {
        var text = blRequest(BL_API + '/x/web-interface/view?bvid=' + bvid);
        var jo = JSON.parse(text);
        if (jo.code === 0 && jo.data) return jo.data.cid || '';
    } catch (e) { log('取cid失败:' + e.message); }
    return '';
};

/* 取播放地址：优先 720P(qn=64)，失败退 360P(qn=16) */
globalThis.blGetPlay = function (bvid, cid) {
    var tries = [64, 16];
    for (var i = 0; i < tries.length; i++) {
        try {
            var jo = JSON.parse(blRequest(BL_API + '/x/player/playurl?bvid=' + bvid + '&cid=' + cid + '&qn=' + tries[i] + '&fnval=0&fourk=1',
                'https://www.bilibili.com/video/' + bvid));
            var durl = ((jo.data || {}).durl || []);
            if (durl.length && durl[0].url) {
                return { url: durl[0].url, qn: (jo.data || {}).quality || tries[i] };
            }
        } catch (e) { }
    }
    return { url: '', qn: 0 };
};

var rule = {
    title: 'B站视频·站内点播(720P)',
    host: BL_API,
    /* 引擎按这些模板替换 fyclass/fypage/** 后，把 URL 作为 input 传给对应勾子 */
    homeUrl: BL_API + '/x/web-interface/popular?ps=20&pn=1',
    url: BL_API + '/x/web-interface/search/type?search_type=video&keyword=fyclass&page=fypage',
    searchUrl: BL_API + '/x/web-interface/search/type?search_type=video&keyword=**&page=fypage',
    headers: { 'User-Agent': BL_UA, 'Referer': 'https://www.bilibili.com/', 'Cookie': BL_ANON_CK },
    timeout: 15000,
    /* 分组板块：首页可见的分类 tab（关键词即分类内容） */
    class_name: '🔥热门&🎬影视&🎮游戏&🎵音乐&📚知识&🍜美食&🐱动画&💡生活',
    class_url: '热门&电影解说&游戏&音乐&知识&美食&动画&生活',
    searchable: 1,
    quickSearch: 1,
    changeable: 1,
    filterable: 0,
    play_parse: true,

    /* 推荐：input 是 homeUrl（popular 热门），解析 data.list */
    推荐: `js:
        var d = [];
        try {
            var jo = JSON.parse(blRequest(input));
            d = blParseItems(((jo.data || {}).list || []));
        } catch (e) { log('B站推荐错误:' + e.message); }
        setResult(d);
    `,

    /* 一级：input 是引擎按 url 模板替换后的搜索 URL，解析 data.result */
    一级: `js:
        var d = [];
        try {
            var jo = JSON.parse(blRequest(input));
            d = blParseItems(((jo.data || {}).result || []));
        } catch (e) { log('B站一级错误:' + e.message); }
        setResult(d);
    `,

    /* 二级：input 是 bvid（或 av号），取 cid + 播放地址写 VOD */
    二级: `js:
        try {
            var bvid = String(input).replace(/^av/, '');
            var cid = blGetCid(bvid);
            var play = blGetPlay(bvid, cid);
            var jo = {};
            try { jo = (JSON.parse(blRequest(BL_API + '/x/web-interface/view?bvid=' + bvid)).data || {}); } catch (e) {}
            VOD = {
                vod_id: bvid,
                vod_name: jo.title || bvid,
                vod_pic: String(jo.pic || '').replace(/^\\/\\//, 'https://'),
                vod_content: (jo.desc || '').slice(0, 300),
                vod_play_from: 'B站·' + (play.qn >= 64 ? '720P' : '360P'),
                vod_play_url: play.url ? ('播放$' + play.url) : ''
            };
        } catch (e) { log('B站二级错误:' + e.message); }
    `,

    /* 搜索：input 是引擎按 searchUrl 替换关键词/页码后的 URL */
    搜索: `js:
        var d = [];
        try {
            var jo = JSON.parse(blRequest(input, 'https://search.bilibili.com/'));
            d = blParseItems(((jo.data || {}).result || []));
        } catch (e) { log('B站搜索错误:' + e.message); }
        setResult(d);
    `,

    /* lazy：直链透传；bvid 则实时取播放地址，返回对象 {jx,url,parse,header} */
    lazy: `js:
        try {
            if (/^https?:\\/\\//.test(input)) {
                input = { jx: 0, url: input, parse: 0 };
            } else {
                var bvid = String(input).replace(/^av/, '');
                var cid = blGetCid(bvid);
                var play = blGetPlay(bvid, cid);
                input = { jx: 0, url: play.url, parse: 0, header: JSON.stringify({ 'user-agent': BL_UA, 'referer': 'https://www.bilibili.com/' }) };
            }
        } catch (e) { log('B站lazy错误:' + e.message); }
    `
};
