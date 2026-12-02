/*
 * 虎牙点播源 v2 —— 搜索 + 播放虎牙站内视频（drpy2）
 * 2026-12-02 云端实测并修复：
 *   【根因 空白/无分组】v1 缺 class_name/class_url/homeUrl/url/searchUrl 模板。v2 用虎牙 /video/g/<slug>
 *                     分类做分组，模板驱动 input 注入（对齐金牌/红果真机写法）。
 *   【原画】虎牙详情页 streams.value[] 带 definition=yuanhua 的 1080x1920 原画档（bitrate~3199），
 *                     v2 识别 definition 字段，线路名显式标注「原画/超清/高清/标清」，原画排首位。
 *   - 搜索: www.huya.com/search?type=video&keyword=** → HTML，含 video/play/<vid>.html
 *   - 分类: www.huya.com/video/g/<slug>[_页码] → HTML，含 data-vid + title + img
 *   - 详情: www.huya.com/video/play/<vid>.html → 内嵌 streams.value[]（mp4 + m3u8，http→https）
 * drpy2 约定：规则对象 + 中文勾子 + setResult(d) + 全局 VOD；勾子内正则 \/ 要写 \\/。
 */

globalThis.HY_UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36';
globalThis.HY_HOST = 'https://www.huya.com';

/* 分类 slug → 中文名（云端实测 /video/g/ 导航 JSON 提取，共 20 个） */
globalThis.HY_CATS = [
    ['all', '🔥推荐'], ['jingpinduanjv', '🎬短剧'], ['vhuyawzry', '王者荣耀'],
    ['vhuyalol', '英雄联盟'], ['cjzc', '和平精英'], ['vhuyajdqs', '绝地求生'],
    ['consolegame', '主机游戏'], ['dlyx', '独立游戏'], ['nostalgicgame', '怀旧游戏'],
    ['donghua', '动画'], ['cosplay', 'Cosplay'], ['survival', '探险挑战'],
    ['huwiayeshi', '户外野食'], ['vhuyamc', '我的世界'], ['vhuyadnf', '地下城与勇士'],
    ['vhuyablizzard', '守望先锋'], ['vhuyacf', '穿越火线'], ['hyld', '荒野乱斗'],
    ['cfm', 'CF手游'], ['vhuyaqpxx', '棋牌休闲']
];

globalThis.hyRequest = function (url) {
    return request(url, { headers: { 'User-Agent': HY_UA, 'Referer': HY_HOST + '/' } });
};

/* 解析搜索/分类页 HTML 视频列表（兼容两种结构） */
globalThis.hyParseList = function (html) {
    var out = [], seen = {};
    var re = /<a[^>]*href="([^"]*video\/play\/(\d+)\.html[^"]*)"[^>]*title="([^"]*)"[^>]*>([\s\S]*?)<\/a>/g;
    var m;
    while ((m = re.exec(html || '')) !== null) {
        var vid = m[2];
        if (seen[vid]) continue;
        seen[vid] = 1;
        var title = String(m[3] || '').replace(/&amp;/g, '&').replace(/&quot;/g, '"');
        var pic = (m[4].match(/<img[^>]*src="([^"]+)"/) || [])[1] || '';
        pic = pic.replace(/&amp;/g, '&');
        if (pic.indexOf('//') === 0) pic = 'https:' + pic;
        else if (pic.indexOf('http://') === 0) pic = 'https://' + pic.slice(7);
        out.push({ title: title, img: pic, desc: '虎牙视频 ' + vid, url: vid });
    }
    if (!out.length) {
        var re2 = /<li[^>]*data-vid="(\d+)"[^>]*>[\s\S]*?title="([^"]*)"[\s\S]*?background-image:url\(([^)]+)\)/g;
        while ((m = re2.exec(html || '')) !== null) {
            var v2 = m[1];
            if (seen[v2]) continue;
            seen[v2] = 1;
            var pic2 = m[3].indexOf('//') === 0 ? 'https:' + m[3] : m[3];
            out.push({ title: m[2], img: pic2, desc: '虎牙视频 ' + v2, url: v2 });
        }
    }
    /* 第三兜底：data-vid 与 title 分离的结构 */
    if (!out.length) {
        var re3 = /data-vid="(\d+)"[^>]*>[\s\S]{0,600}?title="([^"]*)"/g;
        while ((m = re3.exec(html || '')) !== null) {
            if (seen[m[1]]) continue;
            seen[m[1]] = 1;
            out.push({ title: m[2], img: '', desc: '虎牙视频 ' + m[1], url: m[1] });
        }
    }
    return out;
};

/* definition 档位 → 中文画质名 */
globalThis.hyQnName = function (def, w, h) {
    if (def === 'yuanhua' || def === '原画') return '原画' + (h || '');
    if (def === '1300' || (h && h >= 720)) return '超清' + (h || '');
    if (def === '350' || (h && h >= 480)) return '高清' + (h || '');
    return (w && h ? w + 'x' + h : '标清');
};

/* 从详情页 streams.value 提取全部画质线路，原画优先 */
globalThis.hyParseStreams = function (html) {
    var seg = String(html || '');
    var i = seg.indexOf('"streams"');
    if (i < 0) return { url: '', qn: '' };
    seg = seg.slice(i, i + 80000);
    /* 每个 stream 对象前的 definition 字段：... "definition":"yuanhua",...,"streams":{..."value":[{sWidth,sHeight,sFormat,sUrl ...}]} */
    var blocks = seg.split('"streams"');
    var entries = [];
    for (var b = 0; b < blocks.length; b++) {
        var blk = blocks[b];
        var dm = blk.match(/"definition":"([^"]*)"/);
        var def = dm ? dm[1] : '';
        var re = /"sWidth":"(\d+)","sHeight":"(\d+)","sFormat":"([^"]+)","sUrl":"([^"]+)"/g;
        var m, guard = 0;
        while ((m = re.exec(blk)) !== null && guard++ < 8) {
            var w = parseInt(m[1], 10), h = parseInt(m[2], 10), fmt = m[3];
            var url = m[4].replace(/\\u002F/g, '/').replace(/\\\//g, '/').replace(/^http:/, 'https:');
            var rank = def === 'yuanhua' ? 9999 : (parseInt(def, 10) || h || 0);
            entries.push({ w: w, h: h, fmt: fmt, url: url, def: def, rank: rank, qn: hyQnName(def, w, h) });
        }
    }
    entries.sort(function (a, b) { return b.rank - a.rank; });
    var seen = {}, lines = [], best = '';
    entries.forEach(function (x) {
        if (!x.url || seen[x.url]) return;
        seen[x.url] = 1;
        if (!best) best = x.qn;
        lines.push(x.qn + '-' + x.fmt + '$' + x.url);
    });
    return { url: lines.join('#'), qn: best };
};

var rule = {
    title: '虎牙视频·站内点播(原画)',
    host: HY_HOST,
    /* 模板：一级按 fyclass(slug)/fypage(页码)，搜索按 ** 关键词 */
    homeUrl: HY_HOST + '/video/g/all',
    url: HY_HOST + '/video/g/fyclass_fypage',
    detailUrl: HY_HOST + '/video/play/fyid.html',
    searchUrl: HY_HOST + '/search?type=video&keyword=**&page=fypage',
    headers: { 'User-Agent': HY_UA, 'Referer': HY_HOST + '/video' },
    timeout: 20000,
    class_name: HY_CATS.map(function (c) { return c[1]; }).join('&'),
    class_url: HY_CATS.map(function (c) { return c[0]; }).join('&'),
    searchable: 1,
    quickSearch: 1,
    changeable: 1,
    filterable: 0,
    play_parse: false,

    /* 推荐：input = homeUrl(/video/g/all) */
    推荐: `js:
        var vd = [];
        try { vd = hyParseList(hyRequest(input)); } catch (e) { log('虎牙推荐错误:' + e.message); }
        setResult(vd);
    `,

    /* 一级：input 是引擎按 url 模板替换后的分类 URL；页码1时 _1 也返回首页，兼容 */
    一级: `js:
        var vd = [];
        try {
            var vu = input;
            if (/_1$/.test(vu)) vu = vu.replace(/_1$/, '');
            vd = hyParseList(hyRequest(vu));
        } catch (e) { log('虎牙一级错误:' + e.message); }
        setResult(vd);
    `,

    /* 二级：input = vid，取详情 streams，写 VOD（原画线路排首位） */
    二级: `js:
        try {
            var vvid = String(input).replace(/[^0-9]/g, '');
            var vh = hyRequest(HY_HOST + '/video/play/' + vvid + '.html');
            var vst = hyParseStreams(vh);
            var vnameM = vh.match(/<h1[^>]*>([^<]*)<\\/h1>/) || vh.match(/"videoName":"([^"]*)"/) || vh.match(/class="video-title"[^>]*>([^<]*)/);
            var vpicM = vh.match(/"screenshot":"([^"]+)"/) || vh.match(/og:image[^>]*content="([^"]+)"/);
            VOD = {
                vod_id: vvid,
                vod_name: vnameM ? String(vnameM[1]).replace(/\\u002F/g, '/') : ('虎牙视频 ' + vvid),
                vod_pic: vpicM ? vpicM[1].replace(/\\\//g, '/') : '',
                vod_content: '虎牙站内视频 ' + vvid + ' · 原画质可选',
                vod_play_from: '虎牙·' + (vst.qn || '视频'),
                /* 只给第一条（原画）；用 # 拼多线路会被 TVBoxOSC 当分集，第 2 条起地址变成线路名 */
                vod_play_url: vst.url ? ('播放$' + (vst.url.split('#')[0].split('$').pop())) : ''
            };
        } catch (e) { log('虎牙二级错误:' + e.message); }
    `,

    /* 搜索：input 是引擎按 searchUrl 替换关键词/页码后的 URL */
    搜索: `js:
        var vd = [];
        try { vd = hyParseList(hyRequest(input)); } catch (e) { log('虎牙搜索错误:' + e.message); }
        setResult(vd);
    `
};
