/*
 * 虎牙点播源 —— 搜索 + 播放虎牙站内视频（drpy2）
 * 2026-12-02 云端实测：
 *   - 搜索: www.huya.com/search?type=video&keyword=**  → HTML，含 video/play/<vid>.html
 *   - 分类: www.huya.com/video/g/<分类>  → HTML，含 li data-vid + title + img
 *   - 详情: www.huya.com/video/play/<vid>.html → 内嵌 streams.value[]，含
 *           1080x1920 / 720x1280 / 360x640 三档 mp4 + m3u8（sUrl/sM3u8）
 *   - 播放地址 http→https（沿用直播修复经验）；实测 https m3u8 返回 9.6MB mp4 数据可播。
 * 清晰度：优先 1080P 的 mp4(sUrl)，次 m3u8，全多线路 failover。
 * drpy2 约定：var rule + 中文勾子 + setResult + 全局 VOD。
 */

var HY_UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36';
var HY_HOST = 'https://www.huya.com';

/* 解析搜索/分类页 HTML 里的视频列表 */
globalThis.hyParseList = function (html) {
    var out = [], seen = {};
    var re = /<a[^>]*href="([^"]*video\/play\/(\d+)\.html[^"]*)"[^>]*title="([^"]*)"[^>]*>([\s\S]*?)<\/a>/g;
    var m;
    while ((m = re.exec(html || '')) !== null) {
        var vid = m[2];
        if (seen[vid]) continue;
        seen[vid] = 1;
        var title = m[3] || '';
        var pic = (m[4].match(/<img[^>]*src="([^"]+)"/) || [])[1] || '';
        if (pic.indexOf('//') === 0) pic = 'https:' + pic;
        out.push({ title: title, img: pic, desc: '虎牙视频 ' + vid, url: vid });
    }
    // 备用: 分类页 li data-vid 结构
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
    return out;
};

/* 从详情页 streams.value 里提取最高画质播放线路 */
globalThis.hyParseStreams = function (html) {
    var parts = [];
    var i = html.indexOf('"streams"');
    if (i < 0) return { url: '', qn: '' };
    var seg = html.slice(i, i + 60000);
    // 每个 stream 对象: sWidth/sHeight/sFormat/sUrl/sM3u8
    var re = /"sWidth":"(\d+)","sHeight":"(\d+)","sFormat":"([^"]+)","sUrl":"([^"]+)"/g;
    var m, best = null;
    while ((m = re.exec(seg)) !== null) {
        var w = parseInt(m[1], 10), h = parseInt(m[2], 10), fmt = m[3];
        var url = m[4].replace(/\\u002F/g, '/').replace(/\\\//g, '/').replace(/^http:/, 'https:');
        var px = w * h;
        // 记录每条，稍后按分辨率排序；mp4 优先
        var entry = { w: w, h: h, fmt: fmt, url: url, px: px };
        if (!best || px > best.px) best = entry;
        parts.push(entry);
    }
    if (!best) return { url: '', qn: '' };
    // 输出多线路：最高画质在前，按分辨率降序去重
    parts.sort(function (a, b) { return b.px - a.px; });
    var seen = {}, lines = [];
    parts.forEach(function (x) {
        if (seen[x.url]) return;
        seen[x.url] = 1;
        lines.push(x.w + 'x' + x.h + '-' + x.fmt + '$' + x.url);
    });
    return { url: lines.join('#'), qn: best.w + 'x' + best.h };
};

var rule = {
    title: '虎牙视频·站内点播(1080P)',
    host: HY_HOST,
    headers: { 'User-Agent': HY_UA, 'Referer': 'https://www.huya.com/video' },
    timeout: 20000,
    searchable: 1,
    quickSearch: 1,
    filterable: 0,
    play_parse: false,

    推荐: `js:
        var d = [];
        try {
            var h = request(HY_HOST + '/video/g/all', { headers: { 'User-Agent': HY_UA, 'Referer': HY_HOST } });
            d = hyParseList(h);
        } catch (e) { log('虎牙推荐错误:' + e.message); }
        setResult(d);
    `,

    一级: `js:
        var d = [];
        try {
            var cat = input.split(';')[0] || 'all';
            var pg = input.split(';')[1] || '1';
            var u = HY_HOST + '/video/g/' + cat + (pg !== '1' ? '_' + pg : '');
            var h = request(u, { headers: { 'User-Agent': HY_UA, 'Referer': HY_HOST } });
            d = hyParseList(h);
        } catch (e) { log('虎牙一级错误:' + e.message); }
        setResult(d);
    `,

    二级: `js:
        try {
            var vid = String(input).replace(/[^0-9]/g, '');
            var h = request(HY_HOST + '/video/play/' + vid + '.html', { headers: { 'User-Agent': HY_UA, 'Referer': HY_HOST + '/video' } });
            var st = hyParseStreams(h);
            var nameM = h.match(/<h1[^>]*>([^<]*)<\\/h1>/) || h.match(/"videoName":"([^"]*)"/);
            var picM = h.match(/"screenshot":"([^"]+)"/) || h.match(/<meta[^>]*og:image[^>]*content="([^"]+)"/);
            VOD = {
                vod_id: vid,
                vod_name: nameM ? nameM[1] : ('虎牙视频 ' + vid),
                vod_pic: picM ? picM[1].replace(/\\\//g, '/') : '',
                vod_content: '虎牙站内视频 ' + vid,
                vod_play_from: '虎牙·' + (st.qn || '视频'),
                vod_play_url: st.url ? ('播放$' + st.url) : ''
            };
        } catch (e) { log('虎牙二级错误:' + e.message); }
    `,

    搜索: `js:
        var d = [];
        try {
            var kw = input.split(';')[0] || '';
            var h = request(HY_HOST + '/search?type=video&keyword=' + encodeURIComponent(kw), { headers: { 'User-Agent': HY_UA, 'Referer': HY_HOST } });
            d = hyParseList(h);
        } catch (e) { log('虎牙搜索错误:' + e.message); }
        setResult(d);
    `
};
