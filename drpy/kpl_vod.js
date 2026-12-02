/*
 * 王者荣耀 KPL 赛事点播源（drpy2）—— 虎牙(原画) + B站(赛事回放全) 双平台聚合
 * 2026-12-02 云端实测：
 *   - 虎牙搜索 KPL：www.huya.com/search?type=video&keyword=KPL → 20 条 video/play/<vid>.html
 *     详情 streams 含 definition=yuanhua 的 1080x1920 原画档（bitrate~3199）→ 真·原画
 *   - B站搜索 KPL 赛事：search/type?search_type=video&keyword=KPL 赛事 → 20 条，
 *     含 2026 年度总决赛 / 2016 冠军杯 / KPL 十周年等历史回放；免登录 qn=64=720P（音画合一）
 *   - 腾讯视频/王者营地：搜索接口需 ckey 签名(10401) / SPA+签名，无免签接口，本源不收录（见报告）
 * 聚合方式：一个源内按分类前缀判断平台（bili: → B站，其余 → 虎牙），搜索同时搜两平台合并。
 * drpy2 约定：规则对象 + 中文勾子 + setResult(d) + 全局 VOD；勾子内正则 \/ 写 \\/。
 */

globalThis.HY_UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36';
globalThis.HY_HOST = 'https://www.huya.com';
globalThis.BL_UA = HY_UA;
globalThis.BL_API = 'https://api.bilibili.com';
globalThis.BL_ANON_CK = 'buvid3=1A2B3C4D5E6F7890ABCDEF0123456789infoc; b_nut=1700000000';

/* ---------- 通用 ---------- */
globalThis.kplReq = function (url, headers) {
    return request(url, { headers: headers || { 'User-Agent': HY_UA, 'Referer': 'https://www.huya.com/' } });
};
globalThis.kplBiliCk = function () {
    var ck = '';
    try {
        ck = String(getItem('bili_cookie', '') || '');
        if (!ck || ck.indexOf('$') === 0) ck = String(getItem('mao_bili_cookie', '') || '');
    } catch (e) { ck = ''; }
    if (ck && ck.indexOf('$') !== 0 && ck.length > 20) return ck;
    return BL_ANON_CK;
};

/* ---------- 虎牙 ---------- */
globalThis.kplHyList = function (html) {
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
        out.push({ title: '🎮 ' + title, img: pic, desc: '虎牙·KPL 原画', url: 'huya_' + vid });
    }
    return out;
};
globalThis.kplHyQn = function (def, h) {
    if (def === 'yuanhua') return '原画' + (h || '');
    if (def === '1300' || (h && h >= 720)) return '超清' + (h || '');
    return '高清' + (h || '');
};
globalThis.kplHyStreams = function (html) {
    var seg = String(html || ''), i = seg.indexOf('"streams"');
    if (i < 0) return { url: '', qn: '' };
    seg = seg.slice(i, i + 80000);
    var blocks = seg.split('"streams"'), entries = [];
    for (var b = 0; b < blocks.length; b++) {
        var blk = blocks[b];
        var dm = blk.match(/"definition":"([^"]*)"/), def = dm ? dm[1] : '';
        var re = /"sWidth":"(\d+)","sHeight":"(\d+)","sFormat":"([^"]+)","sUrl":"([^"]+)"/g;
        var m, guard = 0;
        while ((m = re.exec(blk)) !== null && guard++ < 8) {
            var w = parseInt(m[1], 10), h = parseInt(m[2], 10), fmt = m[3];
            var url = m[4].replace(/\\u002F/g, '/').replace(/\\\//g, '/').replace(/^http:/, 'https:');
            var rank = def === 'yuanhua' ? 9999 : (parseInt(def, 10) || h || 0);
            entries.push({ w: w, h: h, fmt: fmt, url: url, def: def, rank: rank, qn: kplHyQn(def, h) });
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

/* ---------- B站 ---------- */
globalThis.kplBlParse = function (arr) {
    var out = [];
    (arr || []).forEach(function (x) {
        var bvid = x.bvid || '';
        if (!bvid) return;
        var title = String(x.title || '').replace(/<[^>]*>/g, '').replace(/&quot;/g, '"').replace(/&amp;/g, '&').replace(/&#39;/g, "'").trim();
        var pic = String(x.pic || '');
        if (pic.indexOf('//') === 0) pic = 'https:' + pic;
        else if (pic.indexOf('http://') === 0) pic = 'https://' + pic.slice(7);
        out.push({ title: '🅱 ' + title, img: pic, desc: 'B站·KPL回放 ' + (x.duration || ''), url: 'bili_' + bvid });
    });
    return out;
};
globalThis.kplBlReq = function (url) {
    return request(url, { headers: { 'User-Agent': BL_UA, 'Referer': 'https://www.bilibili.com/', 'Cookie': kplBiliCk() } });
};
/* 登录 Cookie 失效时自动退回免登录 Cookie */
globalThis.kplBlReqSafe = function (url) {
    var vck = kplBiliCk();
    var vt = kplBlReq(url);
    if ((!vt || /"code":\s*(-101|412)/.test(vt) || vt.indexOf('<html') === 0) && vck !== BL_ANON_CK) {
        log('KPL登录Cookie失效，改用免登录Cookie');
        try { clearItem('bili_cookie'); } catch (e) {}
        vt = request(url, { headers: { 'User-Agent': BL_UA, 'Referer': 'https://www.bilibili.com/', 'Cookie': BL_ANON_CK } });
    }
    return vt;
};
globalThis.kplBlCid = function (bvid) {
    try {
        var jo = JSON.parse(kplBlReqSafe(BL_API + '/x/web-interface/view?bvid=' + bvid));
        if (jo.code === 0 && jo.data) return jo.data.cid || '';
    } catch (e) { }
    return '';
};
globalThis.kplBlPlay = function (bvid, cid) {
    /* 有 SESSDATA 先试 1080P(qn=80)，否则 720P(64)；platform=html5 返回的地址免 Referer */
    var vLogged = /SESSDATA=/.test(kplBiliCk());
    var tries = vLogged ? [80, 64, 16] : [64, 16];
    for (var i = 0; i < tries.length; i++) {
        try {
            var jo = JSON.parse(kplBlReqSafe(BL_API + '/x/player/playurl?bvid=' + bvid + '&cid=' + cid + '&qn=' + tries[i] + '&fnval=0&platform=html5&high_quality=1'));
            var durl = ((jo.data || {}).durl || []);
            if (durl.length && durl[0].url) return { url: durl[0].url, qn: (jo.data || {}).quality || tries[i] };
        } catch (e) { }
    }
    return { url: '', qn: 0 };
};

/* ---------- 搜索词：按分类取（class_url 里的 bili: 前缀表示走 B站） ---------- */
globalThis.kplSearchUrl = function (kw, pg) {
    if (kw.indexOf('bili:') === 0) {
        return BL_API + '/x/web-interface/search/type?search_type=video&page=' + pg + '&keyword=' + encodeURIComponent(kw.slice(5));
    }
    return HY_HOST + '/search?type=video&keyword=' + encodeURIComponent(kw) + '&page=' + pg;
};
globalThis.kplDoSearch = function (kw, pg) {
    var u = kplSearchUrl(kw, pg);
    if (kw.indexOf('bili:') === 0) {
        try {
            var jo = JSON.parse(kplBlReq(u));
            return kplBlParse((jo.data || {}).result || []);
        } catch (e) { log('KPL B站搜索错:' + e.message); return []; }
    }
    try { return kplHyList(kplReq(u)); } catch (e) { log('KPL 虎牙搜索错:' + e.message); return []; }
};

var rule = {
    title: 'maoTV平台源',
    host: HY_HOST,
    /* url/homeUrl/searchUrl 模板：引擎替换 fyclass/fypage/** 后注入 input；勾子再从 input 解析关键词 */
    homeUrl: HY_HOST + '/search?type=video&keyword=KPL&page=1',
    url: HY_HOST + '/search?type=video&keyword=fyclass&page=fypage',
    detailUrl: HY_HOST + '/video/play/fyid.html',
    searchUrl: HY_HOST + '/search?type=video&keyword=**&page=fypage',
    headers: { 'User-Agent': HY_UA, 'Referer': HY_HOST + '/' },
    timeout: 20000,
    class_name: '🔥KPL综合&🏆2026总决赛&📺经典回顾&🎮虎牙KPL&🅱B站KPL&👑冠军杯',
    class_url: 'KPL&bili:KPL 2026年度总决赛&bili:KPL经典回顾&KPL赛事&bili:KPL&bili:KPL冠军杯',
    searchable: 1,
    quickSearch: 1,
    changeable: 1,
    filterable: 0,
    play_parse: false,

    /* 推荐：B站 KPL 赛事为主（内容精准，含 2026 总决赛/历史回放），虎牙原画作补充 */
    推荐: `js:
        var vd = [];
        try {
            var vjo = JSON.parse(kplBlReq(BL_API + '/x/web-interface/search/type?search_type=video&page=1&keyword=' + encodeURIComponent('KPL 赛事')));
            vd = kplBlParse((vjo.data || {}).result || []);
        } catch (e) { log('KPL推荐错误:' + e.message); }
        setResult(vd);
    `,

    /* 一级：从 input URL 解析 keyword/page，按 bili: 前缀决定平台 */
    一级: `js:
        var vd = [];
        try {
            var vkw = '', vpg = '1';
            var vmk = input.match(/[?&]keyword=([^&]+)/);
            var vmp = input.match(/[?&]page=([^&]+)/);
            if (vmk) vkw = decodeURIComponent(vmk[1]);
            if (vmp) vpg = vmp[1];
            vd = kplDoSearch(vkw, vpg);
        } catch (e) { log('KPL一级错误:' + e.message); }
        setResult(vd);
    `,

    /* 二级：input 可能是裸 id（bili_xxx / huya_123）也可能是引擎拼好的 detailUrl，
       所以用正则从任意位置取前缀，避免「点开提示没有找到数据」 */
    二级: `js:
        try {
            var vs = String(input);
            var vmb = vs.match(/bili_([0-9A-Za-z]+)/);
            var vmh = vs.match(/huya_(\\d+)/);
            if (vmb) {
                var vbvid = vmb[1].replace(/^av/, '');
                var vcid = kplBlCid(vbvid);
                var vplay = kplBlPlay(vbvid, vcid);
                var vjo = {};
                try { vjo = (JSON.parse(kplBlReq(BL_API + '/x/web-interface/view?bvid=' + vbvid)).data || {}); } catch (e) {}
                VOD = {
                    vod_id: input, vod_name: vjo.title || vbvid,
                    vod_pic: String(vjo.pic || '').replace(/^\\/\\//, 'https://'),
                    vod_content: (vjo.desc || '').slice(0, 300),
                    vod_play_from: 'B站KPL·' + (vplay.qn >= 80 ? '1080P' : (vplay.qn >= 64 ? '720P' : '360P')),
                    vod_play_url: vplay.url ? ('播放$' + vplay.url) : ''
                };
            } else {
                var vvid = vmh ? vmh[1] : vs.replace(/[^0-9]/g, '');
                var vh = kplReq(HY_HOST + '/video/play/' + vvid + '.html');
                var vst = kplHyStreams(vh);
                var vnameM = vh.match(/<h1[^>]*>([^<]*)<\\/h1>/) || vh.match(/class="video-title"[^>]*>([^<]*)/) || vh.match(/"videoName":"([^"]*)"/);
                var vpicM = vh.match(/"screenshot":"([^"]+)"/) || vh.match(/og:image[^>]*content="([^"]+)"/);
                VOD = {
                    vod_id: input, vod_name: vnameM ? vnameM[1] : ('KPL视频 ' + vvid),
                    vod_pic: vpicM ? vpicM[1].replace(/\\\//g, '/') : '',
                    vod_content: '虎牙 KPL 赛事回放 · 原画可选',
                    vod_play_from: '虎牙KPL·' + (vst.qn || '视频'),
                    vod_play_url: vst.url ? ('播放$' + (vst.url.split('#')[0].split('$').pop())) : ''
                };
            }
        } catch (e) { log('KPL二级错误:' + e.message); }
    `,

    /* 搜索：同时搜虎牙 + B站，合并（虎牙原画在前） */
    搜索: `js:
        var vd = [];
        try {
            var vkw = '', vpg = '1';
            var vparts = String(input || '').split(';');
            vkw = vparts[0] || ''; if (vparts[1]) vpg = vparts[1];
            var vhy = kplDoSearch(vkw, vpg);
            var vbl = kplDoSearch('bili:' + vkw, vpg);
            vd = vhy.concat(vbl);
        } catch (e) { log('KPL搜索错误:' + e.message); }
        setResult(vd);
    `,

    /* lazy：直链透传；bili_/huya_ 从任意位置取 id 后实时取播放地址 */
    lazy: `js:
        try {
            var vs = String(input);
            var vmb = vs.match(/bili_([0-9A-Za-z]+)/);
            var vmh = vs.match(/huya_(\\d+)/);
            if (/^https?:\\/\\//.test(vs) && !vmb && !vmh) {
                input = { jx: 0, url: vs, parse: 0 };
            } else if (vmb) {
                var vbvid = vmb[1].replace(/^av/, '');
                var vcid = kplBlCid(vbvid);
                var vplay = kplBlPlay(vbvid, vcid);
                input = { jx: 0, url: vplay.url, parse: 0 };
            } else {
                var vvid = vmh ? vmh[1] : vs.replace(/[^0-9]/g, '');
                var vh = kplReq(HY_HOST + '/video/play/' + vvid + '.html');
                var vst = kplHyStreams(vh);
                input = { jx: 0, url: (vst.url || '').split('#')[0].split('$').pop(), parse: 0 };
            }
        } catch (e) { log('KPL lazy错误:' + e.message); }
    `
};
