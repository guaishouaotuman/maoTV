/*
 * 红果短剧 —— drpy 脚本（严格对齐「金牌」真机验证写法）
 * 源站：hongguoguo.tv（MACCMS 架构，纯 REST + HTML，可移植）
 * 改造自：海阔视界 v2 口令「红果果短剧AI」（作者 WorkBuddy&火恋神父）
 * 改造人：WorkBuddy · 2026-12-01
 *
 * ============ 写法依据 ============
 * 完全参照仓库 drpy/jinpai.js（本机实测 + TVBoxOSC 真机验证通过）：
 *   1) var rule 配置 + 中文勾子 js: 模板 + setResult(d) + 全局 VOD；
 *   2) rule 里写 homeUrl/url/searchUrl 模板，由引擎替换 fypage/fyclass/** 后驱动勾子；
 *   3) 列表项 title/img/desc/url 四字段，url 为绝对播放页 URL；
 *   4) lazy 阶段把播放页换成 m3u8 后，必须返回对象 {jx:0, url, parse:0} 告诉引擎停止解析 ——
 *      这是真机能否播放的关键，只返回字符串在 TVBoxOSC 上会解析失败。
 *
 * ============ 改造判断（两个小程序有没有参考价值）============
 * 【规则A：红果果短剧AI】→ 有参考价值，已采用。hongguoguo.tv 是标准 MACCMS，
 *   首页/分类/搜索/详情全是 HTML + var player_aaaa JSON，纯 REST 无 hiker 依赖。
 *   原规则的多入口回退保留在 hgBestHost；配置卡/DNS提示在 drpy 无对应 UI，舍弃。
 * 【规则B：红果短剧 v277】→ 无移植价值，未采用。字节 fqnovel 官方 API，
 *   FQ.audioPlay + 设备注册 + spade/argus 签名 + gitee 外链 eval，作者真机都
 *   因权限无法播放，复刻拿不到可播直链，经验已记入经验库。
 *
 * ============ 已知限制 ============
 *   视频直链 CDN（vodcnd*.tix8opu.cn / uvjtih.cn）在云端及公共 DNS 无解析，
 *   是源站 CDN 问题；本地网络若能解析即可播放，需用户本地实测。
 */

/* 2026-12-01 修复：www.hongguoguo.tv 本机实测 HTTP 000（不通），
   改用实测可达的裸域 + m 域作入口；www 留作末位回退。 */
var HG_HOST = 'https://hongguoguo.tv';
/* 钩子函数运行在独立作用域，需把常量挂到全局才能在二/三级勾子里引用 */
globalThis.HG_HOST = HG_HOST;
var HG_UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36';
var HG_HOSTS = ['https://hongguoguo.tv', 'https://m.hongguoguo.tv', 'https://www.hongguoguo.tv'];

/* 选可用入口（缓存优先，逐个探测）；模板里写主域名，运行时自动替换成可用入口 */
globalThis.hgBestHost = function () {
    var cached = '';
    try { cached = String(getItem('hg_host_ok', '') || ''); } catch (e) { cached = ''; }
    /* 缓存命中也要复测，避免真机缓存了已失效的 www 入口导致全站空数据 */
    if (/^https?:\/\//.test(cached)) {
        var c = cached.replace(/\/+$/, '');
        try {
            var ch = String(request(c + '/', { headers: { 'User-Agent': HG_UA }, timeout: 5000 }) || '');
            if (ch.indexOf('l-list-box') >= 0 || ch.indexOf('<html') >= 0) return c;
        } catch (e0) { }
        try { setItem('hg_host_ok', ''); } catch (e1) { }
    }
    for (var i = 0; i < HG_HOSTS.length; i++) {
        try {
            var h = String(request(HG_HOSTS[i] + '/', { headers: { 'User-Agent': HG_UA }, timeout: 5000 }) || '');
            if (h.indexOf('l-list-box') >= 0 || h.indexOf('<html') >= 0) {
                try { setItem('hg_host_ok', HG_HOSTS[i]); } catch (e2) { }
                return HG_HOSTS[i];
            }
        } catch (e3) { }
    }
    return HG_HOST;
};

/* 统一取网页：绝对 URL 也强制替换成当前可用入口，兼顾多入口回退 */
globalThis.hgFetch = function (path) {
    var host = hgBestHost();
    var url;
    if (/^https?:\/\//.test(path)) url = String(path).replace(/^https?:\/\/[^/]+/, host);
    else url = host + (path.charAt(0) === '/' ? '' : '/') + path;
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

/* 列表解析：<li class="l-list-box rel"> ... </li> → drpy list（title/img/desc/url），url 转绝对 */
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
        var absUrl = /^https?:\/\//.test(href) ? href : HG_HOST + (href.charAt(0) === '/' ? '' : '/') + href;
        out.push({
            title: hgDecode(title),
            img: pic,
            desc: (score ? score + ' · ' : '') + hgDecode(state),
            url: absUrl
        });
    }
    return out;
};

/* 括号平衡提取 var player_aaaa={...}（正则会被 JSON 内特殊字符截断） */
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
    host: HG_HOST,
    desc: '由海阔视界「红果果短剧AI」移植；写法对齐金牌（真机验证）。视频CDN域名需本地可解析。',
    /* 引擎按这些模板替换 fyclass/fypage/** 后，把结果作为 input 传给对应勾子 */
    homeUrl: HG_HOST + '/vod/show/id/jingxuanduanju/page/1.html',
    url: HG_HOST + '/vod/show/id/fyclass/page/fypage.html',
    searchUrl: HG_HOST + '/vod/search/page/fypage/wd/**.html',
    headers: { 'User-Agent': HG_UA },
    timeout: 12000,
    class_name: '🔥精选短剧&穿越短剧&古装短剧&逆袭短剧&都市短剧&福利短剧',
    class_url: 'jingxuanduanju&chuanyueduanju&guzhuangduanju&nixiduanju&dushiduanju&fuliduanju',
    searchable: 1,
    quickSearch: 1,
    changeable: 1,
    play_parse: true,

    /* 推荐：input 是引擎按 homeUrl 生成的完整 URL */
    推荐: `js:
        var d = [];
        try {
            d = hgParseList(hgFetch(input));
        } catch (e) { log('红果果推荐错误:' + e.message); }
        setResult(d);
    `,

    /* 一级：input 是引擎按 url 模板替换 fyclass/fypage 后的完整 URL */
    一级: `js:
        var d = [];
        try {
            d = hgParseList(hgFetch(input));
        } catch (e) { log('红果果一级错误:' + e.message); }
        setResult(d);
    `,

    /* 二级：input 是绝对播放页 URL，提取剧集；每集 url 写播放页 URL，lazy 阶段换 m3u8 */
    二级: `js:
        try {
            var html = hgFetch(input);
            var cfg = hgPlayerCfg(html);
            var vd = cfg.vod_data || {};
            var name = vd.vod_name || (html.match(/<h1 class="tim-title">([^<]*)<\\/h1>/) || [])[1] || '短剧';
            var picM = html.match(/<meta property="og:image" content="([^"]+)"/) || html.match(/"thumbnailUrl":"([^"]+)"/);
            var pic = picM ? picM[1] : '';
            var descM = html.match(/<meta property="og:description" content="([^"]*)"/);
            var desc = descM ? hgDecode(descM[1]) : '';

            var titles = [], urls = [];
            /* 单集/全集完结：player_aaaa.url 已是 m3u8 直链 */
            if (cfg.url && /^https?:\\/\\//.test(cfg.url)) {
                titles.push('全集播放'); urls.push(cfg.url);
            }
            /* 多集选集：从 anthology-list 提取播放页相对路径 */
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
                    urls.push(HG_HOST + eps[i].u);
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

    /* 搜索：input 是引擎按 searchUrl 替换 ** 关键词 + fypage 页码后的完整 URL */
    搜索: `js:
        var d = [];
        try {
            d = hgParseList(hgFetch(input));
        } catch (e) { log('红果果搜索错误:' + e.message); }
        setResult(d);
    `,

    /* lazy：播放页 → m3u8；关键必须返回对象 {jx:0,url,parse:0}，否则真机解析失败 */
    lazy: `js:
        try {
            var u = input;
            if (/\\/vod\\/play\\//.test(u)) {
                var cfg = hgPlayerCfg(hgFetch(u));
                if (cfg.url) u = cfg.url;
            }
            input = { jx: 0, url: u, parse: 0 };
        } catch (e) { log('红果果lazy错误:' + e.message); }
    `
};
