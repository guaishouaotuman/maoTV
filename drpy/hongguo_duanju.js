/*
 * 红果短剧 —— drpy2 改造版
 * 源站：hongguoguo.tv（MACCMS 架构，纯 REST + HTML，可移植）
 * 改造自：海阔视界 v2 口令「红果果短剧AI」（作者 WorkBuddy&火恋神父）
 * 改造人：WorkBuddy · 2026-12-01
 *
 * ============ 改造判断（回应"这两个小程序有没有参考价值"）============
 * 【规则A：红果果短剧AI】→ 有参考价值，已采用
 *   - 它抓的是 hongguoguo.tv（第三方 MACCMS 短剧站），首页/分类/搜索/详情
 *     全是标准 HTML + var player_aaaa JSON，纯 REST，无 hiker 专有依赖 → 可移植。
 *   - 原规则里的多入口回退、DNS 失败提示、配置卡等功能设计是"健壮性经验"，
 *     本脚本保留了多入口回退；配置卡/DNS提示在 drpy 无对应 UI，舍弃。
 *   - 唯一遗留问题：视频直链 CDN（vodcnd*.tix8opu.cn / uvjtih.cn）在云端及
 *     公共 DNS 无法解析——这是源站 CDN 问题，本地网络若能解析即可播放。
 *
 * 【规则B：红果短剧 v277】→ 无移植价值，未采用（经验已记入经验库）
 *   - 它抓的是字节官方 fqnovel API，播放靠 FQ.audioPlay() + 设备注册 +
 *     spade/argus 签名 + registerkey 解密，且 6 个页面全靠 gitee 外链 eval。
 *   - 依赖 hiker://page/、eval 外链、设备指纹签名，TVBox drpy 无对应能力。
 *   - 关键：该规则在作者自己的海阔真机上都"因权限无法播放"——说明即便签名
 *     正确，官方也因版权/区域限制不给直链。复刻它拿不到可播 m3u8，故放弃。
 *
 * drpy2 约定（qist/tvbox 主流写法）：var rule 配置 + 中文勾子 js: 模板 +
 * setResult(d) + 全局 VOD；全局函数挂 globalThis。
 */

var HG_HOSTS = [
    'https://www.hongguoguo.tv',
    'https://hongguoguo.tv',
    'https://m.hongguoguo.tv'
];
var HG_UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36';
var HG_CLS_NAME = '🔥精选短剧&穿越短剧&古装短剧&逆袭短剧&都市短剧&福利短剧';
var HG_CLS_URL = 'jingxuanduanju&chuanyueduanju&guzhuangduanju&nixiduanju&dushiduanju&fuliduanju';

/* 选可用入口：缓存优先，逐个探测 */
globalThis.hgBestHost = function () {
    var cached = '';
    try { cached = String(getItem('hg_host_ok', '') || ''); } catch (e) { cached = ''; }
    if (/^https?:\/\//.test(cached)) return cached.replace(/\/+$/, '');
    for (var i = 0; i < HG_HOSTS.length; i++) {
        try {
            var h = String(request(HG_HOSTS[i] + '/', { headers: { 'User-Agent': HG_UA }, timeout: 8000 }) || '');
            if (h.indexOf('l-list-box') >= 0 || h.indexOf('<html') >= 0) {
                try { setItem('hg_host_ok', HG_HOSTS[i]); } catch (e2) { }
                return HG_HOSTS[i];
            }
        } catch (e3) { }
    }
    return HG_HOSTS[0];
};

/* 统一取网页 */
globalThis.hgFetch = function (path) {
    var host = hgBestHost();
    var url = /^https?:\/\//.test(path) ? path : host + (path.charAt(0) === '/' ? '' : '/') + path;
    return String(request(url, {
        headers: { 'User-Agent': HG_UA, 'Referer': host + '/' },
        timeout: 12000
    }) || '');
};

/* HTML 实体解码 */
globalThis.hgDecode = function (txt) {
    var s = String(txt || '');
    s = s.replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&').replace(/&lt;/g, '<')
        .replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'");
    s = s.replace(/&#(\d+);/g, function (a, n) { return String.fromCharCode(parseInt(n, 10)); });
    s = s.replace(/&#x([0-9a-f]+);/gi, function (a, n) { return String.fromCharCode(parseInt(n, 16)); });
    return s.replace(/&#\w+;/g, '').trim();
};

/* 列表解析：<li class="l-list-box rel"> ... </li> → drpy list 数组 */
globalThis.hgParseList = function (html) {
    var out = [];
    var re = /<li class="[^"]*\bl-list-box\b[^"]*">([\s\S]*?)<\/li>/g;
    var m;
    while ((m = re.exec(String(html || ''))) !== null) {
        var b = m[1];
        var href = (b.match(/<a href="([^"]+)" class="tim-link"/) || [])[1] || '';
        var title = (b.match(/<h2 class="tim-title">([^<]*)<\/h2>/) || [])[1] || '';
        var pic = (b.match(/data-original="([^"]+)"/) || b.match(/\ssrc="([^"]+)"/) || [])[1] || '';
        var score = (b.match(/<span class="f">([^<]*)<\/span>/) || [])[1] || '';
        var state = (b.match(/<span class="b">([^<]*)<\/span>/) || [])[1] || '';
        if (!href || !title) continue;
        out.push({
            title: hgDecode(title),
            img: pic,
            desc: (score ? score + ' · ' : '') + hgDecode(state),
            url: href
        });
    }
    return out;
};

/* 括号平衡提取 var player_aaaa={...} */
globalThis.hgPlayerCfg = function (html) {
    var i = String(html || '').indexOf('var player_aaaa=');
    if (i < 0) return {};
    var seg = String(html).slice(i + 'var player_aaaa='.length);
    var depth = 0, st = null, ins = false, esc = false;
    for (var j = 0; j < seg.length; j++) {
        var c = seg.charAt(j);
        if (st === null) { if (c === '{') { st = j; depth = 1; } continue; }
        if (esc) { esc = false; continue; }
        if (c === '\\') { esc = true; continue; }
        if (c === '"') { ins = !ins; continue; }
        if (ins) continue;
        if (c === '{') depth++;
        else if (c === '}') {
            depth--;
            if (depth === 0) {
                try { return JSON.parse(seg.slice(st, j + 1)) || {}; } catch (e) { return {}; }
            }
        }
    }
    return {};
};

var rule = {
    title: '红果果短剧',
    host: 'https://www.hongguoguo.tv',
    headers: { 'User-Agent': HG_UA },
    timeout: 12000,
    class_name: HG_CLS_NAME,
    class_url: HG_CLS_URL,
    searchable: 1,
    quickSearch: 1,
    changeable: 1,
    play_parse: true,

    /* 首页推荐：取精选短剧第 1 页 */
    推荐: `js:
        var d = [];
        try {
            d = hgParseList(hgFetch('/vod/show/id/jingxuanduanju/page/1.html'));
        } catch (e) { log('红果果推荐错误:' + e.message); }
        setResult(d);
    `,

    /* 一级：分类列表（fyclass 为 class_url 值，fypage 为页码） */
    一级: `js:
        var d = [];
        try {
            var cls = input.split(';')[0] || 'jingxuanduanju';
            var pg = input.split(';')[1] || '1';
            d = hgParseList(hgFetch('/vod/show/id/' + cls + '/page/' + pg + '.html'));
        } catch (e) { log('红果果一级错误:' + e.message); }
        setResult(d);
    `,

    /* 二级：详情页 → 剧集列表。每集 url 为 /vod/play/... 相对路径，lazy 阶段换成 m3u8 */
    二级: `js:
        try {
            var html = hgFetch(input);
            var cfg = hgPlayerCfg(html);
            var vd = cfg.vod_data || {};
            var name = vd.vod_name || (html.match(/<h1 class="tim-title">([^<]*)<\/h1>/) || [])[1] || '短剧';
            var picM = html.match(/<meta property="og:image" content="([^"]+)"/) || html.match(/"thumbnailUrl":"([^"]+)"/);
            var pic = picM ? picM[1] : '';
            var descM = html.match(/<meta property="og:description" content="([^"]*)"/);
            var desc = descM ? hgDecode(descM[1]) : '';

            /* 直接 m3u8（单集/全集完结） */
            var playUrl = cfg.url || '';
            var titles = [], urls = [];
            if (playUrl) { titles.push('全集播放'); urls.push(playUrl); }

            /* 选集列表 */
            var eps = [];
            var s = html.indexOf('anthology-list');
            if (s >= 0) {
                var e = html.indexOf('vod-report-box', s);
                var seg = html.slice(s, e > s ? e : s + 300000);
                var re = /<a href="(\\/vod\\/play\\/[^"]+)" class="tim-link">[\\s\\S]*?<\\/i>([^<]*?)<\\/div>/g;
                var m, seen = {};
                while ((m = re.exec(seg)) !== null) {
                    if (seen[m[1]]) continue;
                    seen[m[1]] = 1;
                    var en = hgDecode((m[2] || '').replace(/<[^>]*>/g, '').trim()) || ('第' + (eps.length + 1) + '集');
                    eps.push({ u: m[1], n: en });
                }
            }
            if (eps.length > 0) {
                titles = []; urls = [];
                for (var i = 0; i < eps.length; i++) {
                    titles.push(eps[i].n);
                    urls.push(eps[i].u);   /* 相对路径交给 lazy 解析 */
                }
            }

            VOD = {
                vod_id: input,
                vod_name: hgDecode(String(name).replace(/-全集完结.*$/, '')),
                vod_pic: pic,
                vod_content: desc,
                vod_play_from: '红果果',
                vod_play_url: titles.map(function (t, i) { return t + '$' + urls[i]; }).join('#')
            };
        } catch (e) { log('红果果二级错误:' + e.message); }
    `,

    /* 搜索 */
    搜索: `js:
        var d = [];
        try {
            var kw = input.split(';')[0] || '';
            var pg = input.split(';')[1] || '1';
            d = hgParseList(hgFetch('/vod/search/page/' + pg + '/wd/' + encodeURIComponent(kw) + '.html'));
        } catch (e) { log('红果果搜索错误:' + e.message); }
        setResult(d);
    `,

    /* lazy：把 /vod/play/... 相对路径换成真实 m3u8；已是 http 直链则透传 */
    lazy: `js:
        try {
            if (/^https?:\\/\\//.test(input)) {
                /* 已是直链，原样播放 */
            } else {
                var html = hgFetch(input);
                var cfg = hgPlayerCfg(html);
                if (cfg.url) input = cfg.url;
            }
        } catch (e) { log('红果果lazy错误:' + e.message); }
    `
};
