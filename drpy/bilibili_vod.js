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
 *   - playurl：fnval=0 & qn=64 & platform=html5 → mp4 720P（免登录上限，音画合一，TVBox 兼容最好）
 *     【2026-12-02 本地端实测】默认 pc 平台返回的边车域名（*.edge.mountaintoys.cn）**不带 Referer 必 403**，
 *     而 platform=html5&high_quality=1 返回 upos-sz-mirror*.bilivideo.com，**无 Referer 直接 200 可下载**
 *     （分段请求实测拿到 ftypisom 真实数据），故改用 html5 平台，播放器无需任何请求头。
 *
 * drpy2 约定：规则对象 + 中文勾子 + setResult(d) + 全局 VOD；勾子内正则 \/ 要写 \\/。
 */

/* 常量挂全局：勾子是 eval 进引擎函数体，须能经全局作用域访问这些顶层常量 */
globalThis.BL_UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36';
globalThis.BL_API = 'https://api.bilibili.com';
/* 免登录 buvid3：云端实测可绕开 search 412 风控（固定值即可，无需每次随机） */
globalThis.BL_ANON_CK = 'buvid3=1A2B3C4D5E6F7890ABCDEF0123456789infoc; b_nut=1700000000';

/* 读取登录 Cookie（对齐热门 TVBox 源：App 环境变量 / getItem 注入，电视端无需输入）：
 * 顺序：① getItem('bili_cookie')（FongMi/影视仓把 App 环境变量注入到这里）
 *       ② getItem('mao_bili_cookie')（旧键兼容）
 *       ③ 内置 buvid3 免登录兜底（未配置也能搜索+720P）
 * 用户在手机 App「设置→变量/环境变量」填 bili_cookie=完整Cookie 即可，电视端零操作。 */
/* 取/缓存设备指纹：只发 SESSDATA 不带 buvid3 时，B站会按「可疑登录」降画质到 720P */
globalThis.blBuvid = function () {
    var v = '';
    try { v = String(getItem('bili_buvid', '') || ''); } catch (e) { v = ''; }
    if (v) return v;
    try {
        var jo = JSON.parse(request('https://api.bilibili.com/x/frontend/finger/spi',
            { headers: { 'User-Agent': BL_UA, 'Referer': 'https://www.bilibili.com/' } }));
        var d = (jo && jo.data) || {};
        if (d.b_3) {
            v = 'buvid3=' + d.b_3 + '; buvid4=' + (d.b_4 || '') + '; b_nut=1700000000';
            try { setItem('bili_buvid', v); } catch (e) {}
            return v;
        }
    } catch (e) { log('取buvid失败:' + e.message); }
    return '';
};

globalThis.blCookie = function () {
    var ck = '';
    try {
        ck = String(getItem('bili_cookie', '') || '');
        if (!ck || ck.indexOf('$') === 0) ck = String(getItem('mao_bili_cookie', '') || '');
    } catch (e) { ck = ''; }
    /* 脏值保护：含空格/换行/引号的 Cookie 会让请求头非法，直接当没配，避免整源点不开 */
    if (!(ck && ck.indexOf('$') !== 0 && ck.length > 20 && !/[\s"']/.test(ck))) return BL_ANON_CK;
    /* 登录态但缺设备指纹时自动补上，否则画质会被风控压到 720P */
    if (/SESSDATA=/.test(ck) && ck.indexOf('buvid3=') < 0) {
        var vfp = blBuvid();
        if (vfp) ck = ck.replace(/;\s*$/, '') + '; ' + vfp;
    }
    return ck;
};

/* 统一请求入口：所有 B站接口都带 Referer + Cookie（搜索风控的关键） */
globalThis.blRequest = function (url, referer, ck) {
    return request(url, {
        headers: { 'User-Agent': BL_UA, 'Referer': referer || 'https://www.bilibili.com/', 'Cookie': ck || blCookie() }
    });
};

/* 带兜底的请求：登录 Cookie 失效（code -101/412 或空响应）时自动退回免登录 Cookie，
   避免「存了一个过期 Cookie 导致所有视频都点不开」 */
globalThis.blRequestSafe = function (url, referer) {
    var vck = blCookie();
    var vt = '';
    try { vt = blRequest(url, referer, vck); } catch (e) { vt = ''; }
    var vBad = !vt || /"code":\s*(-101|412)/.test(vt) || vt.indexOf('<html') === 0;
    if (vBad && vck !== BL_ANON_CK) {
        log('B站登录Cookie失效，改用免登录Cookie');
        try { clearItem('bili_cookie'); } catch (e) {}
        try { vt = blRequest(url, referer, BL_ANON_CK); } catch (e) { vt = ''; }
    }
    return vt;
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
        var text = blRequestSafe(BL_API + '/x/web-interface/view?bvid=' + bvid);
        var jo = JSON.parse(text);
        if (jo.code === 0 && jo.data) return jo.data.cid || '';
    } catch (e) { log('取cid失败:' + e.message); }
    return '';
};

/* 取播放地址：配置了 bili_cookie（含 SESSDATA）先试 1080P(qn=80)，否则 720P(qn=64) 起退 */
globalThis.blGetPlay = function (bvid, cid) {
    /* 阶梯：
       ① 登录态 html5 + qn=80：host 为 upos-*.bilivideo.com，播放器无需任何请求头；
       ② 登录态 pc + qn=80：可能给 1080P，但 host 多为 edge.*，不带 Referer 会 403，
          故额外产出一条「带Referer」变体线路给播放器试；
       ③ 兜底 html5 720P。
       每个候选都记录真实 quality，标签按实际值写，不虚标。 */
    var vErr = '';
    function vAsk(qn, plat) {
        try {
            var vt = blRequest(BL_API + '/x/player/playurl?bvid=' + bvid + '&cid=' + cid + '&qn=' + qn +
                '&fnval=0&platform=' + plat + '&high_quality=1&fourk=1',
                'https://www.bilibili.com/video/' + bvid, blCookie());
            var jo = JSON.parse(vt);
            vErr = 'code=' + (jo ? jo.code : '?');
            var dt = jo.data || {};
            var durl = dt.durl || [];
            if (durl.length && durl[0].url) {
                return { url: durl[0].url, qn: dt.quality || qn, plat: plat };
            }
        } catch (e) { vErr = 'err:' + e.message; }
        return null;
    }
    if (!cid) return { url: '', qn: 0, err: 'cid为空' };
    var vLogin = blLogined();
    var vOrder = vLogin
        ? [['80', 'html5'], ['80', 'pc'], ['64', 'html5'], ['16', 'html5']]
        : [['64', 'html5'], ['16', 'html5']];
    var vBest = null;
    for (var i = 0; i < vOrder.length; i++) {
        var v = vAsk(vOrder[i][0], vOrder[i][1]);
        if (!v) continue;
        if (!vBest || (parseInt(v.qn, 10) || 0) > (parseInt(vBest.qn, 10) || 0)) vBest = v;
        if ((parseInt(v.qn, 10) || 0) >= 80) break;
    }
    if (vBest) return vBest;
    /* 登录 Cookie 可能失效，最后再用免登录跑一轮 */
    try { clearItem('bili_cookie'); } catch (e) {}
    var v2 = vAsk('64', 'html5');
    return v2 ? v2 : { url: '', qn: 0, err: vErr };
};

var rule = {
    title: 'maoTV平台源',
    host: BL_API,
    /* 引擎按这些模板替换 fyclass/fypage/** 后，把 URL 作为 input 传给对应勾子 */
    homeUrl: BL_API + '/x/web-interface/popular?ps=20&pn=1',
    url: BL_API + '/x/web-interface/search/type?search_type=video&keyword=fyclass&page=fypage',
    detailUrl: BL_API + '/x/web-interface/view?bvid=fyid',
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
    play_parse: false,

    /* 推荐：input 是 homeUrl（popular 热门），解析 data.list */
    推荐: `js:
        var vd = [];
        try {
            var vjo = JSON.parse(blRequest(input));
            vd = blParseItems(((vjo.data || {}).list || []));
        } catch (e) { log('B站推荐错误:' + e.message); }
        setResult(vd);
    `,

    /* 一级：input 是引擎按 url 模板替换后的搜索 URL，解析 data.result */
    一级: `js:
        var vd = [];
        try {
            var vjo = JSON.parse(blRequest(input));
            vd = blParseItems(((vjo.data || {}).result || []));
        } catch (e) { log('B站一级错误:' + e.message); }
        setResult(vd);
    `,

    /* 二级：input 是 bvid（或 av号），取 cid + 播放地址写 VOD */
    二级: `js:
        function vBuildLines(vu, vplat) {
            var vref = '|{"Referer":"https://www.bilibili.com/"}';
            if (vplat !== 'pc') return '播放$' + vu;
            /* edge.* / mountaintoys 这类边车域名不带 Referer 必 403，只给带 Referer 的线路 */
            if (/edge\.|mountaintoys/.test(vu)) return '1080P(需Referer)$' + vu + vref;
            return '直连$' + vu + '#需Referer$' + vu + vref;
        }
        try {
            var vbvid = String(input);
            var vm = vbvid.match(/[?&]bvid=([^&]+)/);
            if (vm) vbvid = decodeURIComponent(vm[1]);
            vbvid = vbvid.replace(/^av/, '').replace(/[^0-9A-Za-z].*$/, '');
            var vcid = blGetCid(vbvid);
            var vplay = blGetPlay(vbvid, vcid);
            var vjo = {};
            try { vjo = (JSON.parse(blRequest(BL_API + '/x/web-interface/view?bvid=' + vbvid)).data || {}); } catch (e) {}
            VOD = {
                vod_id: vbvid,
                vod_name: vjo.title || vbvid,
                vod_pic: String(vjo.pic || '').replace(/^\\/\\//, 'https://'),
                vod_content: (vjo.desc || '').slice(0, 300),
                vod_play_from: 'B站·' + (vplay.qn >= 80 ? '1080P' : (vplay.qn >= 64 ? '720P' : '360P')),
                vod_play_url: vplay.url ? vBuildLines(vplay.url, vplay.plat) : '',
                vod_content: vplay.url ? (vjo.desc || '').slice(0, 300) : ('取播放地址失败：' + (vplay.err || '未知'))
            };
        } catch (e) { log('B站二级错误:' + e.message); }
    `,

    /* 搜索：①若搜索框里粘贴的是 Cookie（含 SESSDATA）→ 直接保存并提示；
             ②否则按正常关键词搜索 */
    搜索: `js:
        var vd = [];
        var vkey = '';
        var vFromInput = false;
        try { vkey = String(KEY || ''); } catch (e) { vkey = ''; }
        if (!vkey) { vkey = String(input).replace(/^.*keyword=/, '').replace(/&.*$/, ''); vFromInput = true; }
        if (vFromInput) { try { vkey = decodeURIComponent(vkey); } catch (e) {} }
        vkey = vkey.trim();
        if (/SESSDATA=/.test(vkey)) {
            try { setItem('bili_cookie', vkey); } catch (e) {}
            var vck2 = '';
            try { vck2 = String(getItem('bili_cookie', '') || ''); } catch (e) {}
            vd = [{ title: (/SESSDATA=/.test(vck2) ? '✅ 登录Cookie已保存' : '⚠ 保存后读回为空'), desc: '重新进一次本分类，线路名应显示 1080P', url: '#' }];
        } else {
            try {
                var vjo = JSON.parse(blRequest(input, 'https://search.bilibili.com/'));
                vd = blParseItems(((vjo.data || {}).result || []));
            } catch (e) { log('B站搜索错误:' + e.message); }
        }
        setResult(vd);
    `,

    /* lazy：直链透传；bvid 则实时取播放地址，返回对象 {jx,url,parse,header} */
    lazy: `js:
        try {
            if (/^https?:\\/\\//.test(input)) {
                input = { jx: 0, url: input, parse: 0 };
            } else {
                var vbvid = String(input).replace(/^av/, '');
                var vcid = blGetCid(vbvid);
                var vplay = blGetPlay(vbvid, vcid);
                input = { jx: 0, url: vplay.url, parse: 0, header: JSON.stringify({ 'user-agent': BL_UA, 'referer': 'https://www.bilibili.com/' }) };
            }
        } catch (e) { log('B站lazy错误:' + e.message); }
    `
};
