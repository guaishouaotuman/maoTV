/*
 * 哔哩哔哩点播源 —— 搜索 + 播放站内视频（drpy2）
 * 2026-12-02 云端实测接口（免 SESSDATA Cookie）：
 *   - 搜索: x/web-interface/search/type?search_type=video&keyword=**   → code=0，20条，含 bvid/aid/pic
 *   - 取cid: x/web-interface/view?aid=<aid>  【必须带 buvid3 Cookie，否则 412 风控】 → code=0，得 cid
 *   - 播放: x/player/playurl?bvid=&cid=&qn=64&fnval=0 → mp4720（免登录最高画质）
 *   - 更高画质(DASH 1080P+) 需 SESSDATA，免登录不可得；qn=64=720P 是免登录上限。
 * 清晰度：优先 qn=64(720P mp4)，失败退 qn=16(360P)。首页热门用 ranking 接口。
 * drpy2 约定：var rule + 中文勾子 + setResult + 全局 VOD。
 */

var BL_UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36';
var BL_API = 'https://api.bilibili.com';

/* 随机 buvid3 Cookie（绕过 view 接口 412 风控） */
globalThis.blCookie = function () {
    var s = '';
    var hex = '0123456789abcdef';
    for (var i = 0; i < 32; i++) s += hex.charAt(Math.floor(Math.random() * 16));
    return 'buvid3=' + s + 'infoc';
};

/* 搜索结果/排行榜项 → drpy list 项 */
globalThis.blParseItems = function (arr) {
    var out = [];
    (arr || []).forEach(function (x) {
        var bvid = x.bvid || '';
        var aid = x.aid || '';
        if (!bvid && !aid) return;
        var title = String(x.title || '').replace(/<[^>]*>/g, '').replace(/&quot;/g, '"').replace(/&amp;/g, '&').trim();
        var pic = String(x.pic || '');
        if (pic.indexOf('//') === 0) pic = 'https:' + pic;
        var stat = x.stat || {};
        var desc = '▶' + (x.play || stat.view || 0) + '  ⏱' + (x.duration || '');
        out.push({ title: title, img: pic, desc: desc, url: bvid || ('av' + aid) });
    });
    return out;
};

/* 取 cid：用 aid + buvid3 Cookie */
globalThis.blGetCid = function (bvid) {
    try {
        var jo = JSON.parse(request(BL_API + '/x/web-interface/view?bvid=' + bvid, {
            headers: { 'Referer': 'https://www.bilibili.com/', 'Cookie': blCookie(), 'User-Agent': BL_UA }
        }));
        if (jo.code === 0 && jo.data) return jo.data.cid || '';
    } catch (e) { }
    return '';
};

/* 取播放地址：优先 720P */
globalThis.blGetPlay = function (bvid, cid) {
    var tries = [64, 16];
    for (var i = 0; i < tries.length; i++) {
        try {
            var jo = JSON.parse(request(BL_API + '/x/player/playurl?bvid=' + bvid + '&cid=' + cid + '&qn=' + tries[i] + '&fnval=0&fourk=1', {
                headers: { 'Referer': 'https://www.bilibili.com/video/' + bvid, 'Cookie': blCookie(), 'User-Agent': BL_UA }
            }));
            var durl = ((jo.data || {}).durl || []);
            if (durl.length && durl[0].url) {
                return { url: durl[0].url, qn: (jo.data || {}).quality || tries[i] };
            }
        } catch (e) { }
    }
    return { url: '', qn: 0 };
};

var rule = {
    title: '哔哩哔哩·站内视频(720P)',
    host: BL_API,
    headers: { 'User-Agent': BL_UA, 'Referer': 'https://www.bilibili.com/' },
    timeout: 15000,
    searchable: 1,
    quickSearch: 1,
    filterable: 0,
    play_parse: true,

    /* 注：ranking/v2 接口免登录返回 -352 风控，改用 popular 热门接口（code=0，20条） */
    推荐: `js:
        var d = [];
        try {
            var jo = JSON.parse(request('https://api.bilibili.com/x/web-interface/popular?ps=20&pn=1', { headers: { 'User-Agent': BL_UA, 'Referer': 'https://www.bilibili.com/', 'Cookie': blCookie() } }));
            d = blParseItems(((jo.data || {}).list || []));
        } catch (e) { log('B站推荐错误:' + e.message); }
        setResult(d);
    `,

    一级: `js:
        var d = [];
        try {
            var pg = input.split(';')[1] || '1';
            // popular 热门接口翻页（ranking 接口 -352 不可用）
            var jo = JSON.parse(request('https://api.bilibili.com/x/web-interface/popular?ps=20&pn=' + pg, { headers: { 'User-Agent': BL_UA, 'Referer': 'https://www.bilibili.com/', 'Cookie': blCookie() } }));
            d = blParseItems(((jo.data || {}).list || []));
        } catch (e) { log('B站一级错误:' + e.message); }
        setResult(d);
    `,

    二级: `js:
        try {
            var bvid = String(input).replace(/^av/, '');
            var cid = blGetCid(bvid);
            var play = blGetPlay(bvid, cid);
            var jo = {};
            try { jo = JSON.parse(request(BL_API + '/x/web-interface/view?bvid=' + bvid, { headers: { 'Cookie': blCookie(), 'User-Agent': BL_UA } })).data || {}; } catch (e) {}
            VOD = {
                vod_id: bvid,
                vod_name: jo.title || bvid,
                vod_pic: String(jo.pic || '').replace(/^\\/\\//, 'https://'),
                vod_content: jo.desc || '',
                vod_play_from: 'B站·' + (play.qn >= 64 ? '720P' : '360P'),
                vod_play_url: '播放$' + play.url
            };
        } catch (e) { log('B站二级错误:' + e.message); }
    `,

    搜索: `js:
        var d = [];
        try {
            var kw = input.split(';')[0] || '';
            var pg = input.split(';')[1] || '1';
            var jo = JSON.parse(request('https://api.bilibili.com/x/web-interface/search/type?search_type=video&page=' + pg + '&keyword=' + encodeURIComponent(kw), {
                headers: { 'User-Agent': BL_UA, 'Referer': 'https://search.bilibili.com/' }
            }));
            d = blParseItems(((jo.data || {}).result || []));
        } catch (e) { log('B站搜索错误:' + e.message); }
        setResult(d);
    `,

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
