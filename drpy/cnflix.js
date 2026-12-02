/*
 * CNFLIX 点播源（drpy2）—— www.cnflix.tv
 * 站点是苹果CMS伪静态 HTML（不是 JSON 接口），所以走 HTML 解析：
 *   分类：https://www.cnflix.tv/type/{slug}/
 *         slug：movies / tv / anime / varietyshow / documentaries / shortdrama / krdrama
 *   搜索：https://www.cnflix.tv/vodsearch/?wd=**   （中文必须自己 encodeURIComponent，引擎不编码）
 *   详情：https://www.cnflix.tv/detail/{id}/
 *   播放：https://www.cnflix.tv/play/{id}-{集}-{线}/  内嵌
 *         var player_aaaa={"encrypt":2,"url":"<base64>"} → unescape(base64解码(url)) 即 m3u8
 *
 * 关键：URL 里 /play/{id}-{A}-{B}/ 的 **A 是集数、B 是线路**（实测 622622-1-1 与 -2-1 是第1、2集，
 * 而 -1-1 与 -1-2 是同集的不同线路）。所以详情页 275 条链接 = 34 集 × 8 线路。
 * 旧版把 A 当线路，只取 A=1 的 B=1..8，于是永远只有 4 集 —— 这是「只能显示 4 集」的根因。
 *
 * 现在：详情只列集数（1 次请求，全部集数都出来），播放地址点开时由 lazy 现取（每次 1 次请求），
 * 因此列出全部集数也不会变慢。线路给 2 条供切换。
 * 写法约定：只出现一次规则声明；规则前无顶层语句；钩子变量 v 前缀。
 */
var rule = {
    title: 'maoTV平台源',
    host: 'https://www.cnflix.tv',
    homeUrl: 'https://www.cnflix.tv/type/movies/',
    /* 首页推荐：复用一级，进入源就能看到内容 */
    推荐: '*',
    url: 'https://www.cnflix.tv/type/fyclass/',
    detailUrl: 'https://www.cnflix.tv/detail/fyid/',
    searchUrl: 'https://www.cnflix.tv/vodsearch/?wd=**',
    headers: {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Referer': 'https://www.cnflix.tv/'
    },
    timeout: 25000,
    class_name: '电影&剧集&动漫&综艺&纪录片&短剧&韩剧',
    class_url: 'movies&tv&anime&varietyshow&documentaries&shortdrama&krdrama',
    searchable: 1,
    quickSearch: 1,
    changeable: 0,
    filterable: 0,
    /* 必须 true，否则引擎不会执行 lazy（playParse 里 `if(!rule.play_parse||!rule.lazy)` 直接跳过） */
    play_parse: true,
    /* 强制把 lazy 的结果当直链播，不走解析器 */
    play_json: [{ re: '*', json: { jx: 0, parse: 0 } }],

    /* 分类列表：站点没有可靠分页，只解析第一页 */
    一级: `js:
        var vd = [];
        var vpg = 1;
        try { vpg = parseInt(MY_PAGE, 10) || 1; } catch (e) { vpg = 1; }
        if (vpg > 1) { setResult([]); } else {
        try {
            var vhtml = request(input);
            var vre = /<a[^>]*href="(?:https?:\\/\\/www\\.cnflix\\.tv)?\\/detail\\/(\\d+)\\/"[^>]*>/g;
            var vm, vseen = {};
            while ((vm = vre.exec(vhtml)) !== null) {
                var vid = vm[1];
                if (vseen[vid]) continue;
                var vwin = vhtml.slice(vm.index, vm.index + 1500);
                var vtitle = (vm[0].match(/title="([^"]*)"/) || [])[1] || (vwin.match(/thumb-txt[^>]*>([^<]{1,60})</) || [])[1] || '';
                if (!vtitle) continue;
                vseen[vid] = 1;
                var vpic = (vwin.match(/data-original="([^"]+)"/) || [])[1] || '';
                vd.push({ url: vid, title: vtitle, img: vpic, desc: '' });
                if (vd.length >= 40) break;
            }
        } catch (e) { log('cnflix一级错误:' + e.message); }
        }
        setResult(vd);
    `,

    /* 搜索：关键词要自己编码，否则站点当无效请求 */
    搜索: `js:
        var vd = [];
        try {
            var vkw = '';
            try { vkw = String(KEY || ''); } catch (e) { vkw = ''; }
            if (!vkw) { vkw = String(input).replace(/^.*wd=/, '').replace(/&.*$/, ''); }
            try { vkw = decodeURIComponent(vkw); } catch (e) {}
            var vhtml = request('https://www.cnflix.tv/vodsearch/?wd=' + encodeURIComponent(vkw));
            var vre = /<a[^>]*href="(?:https?:\\/\\/www\\.cnflix\\.tv)?\\/detail\\/(\\d+)\\/"[^>]*>/g;
            var vm, vseen = {};
            while ((vm = vre.exec(vhtml)) !== null) {
                var vid = vm[1];
                if (vseen[vid]) continue;
                var vwin = vhtml.slice(vm.index, vm.index + 1500);
                var vtitle = (vm[0].match(/title="([^"]*)"/) || [])[1] || (vwin.match(/thumb-txt[^>]*>([^<]{1,60})</) || [])[1] || '';
                if (!vtitle) continue;
                vseen[vid] = 1;
                var vpic = (vwin.match(/data-original="([^"]+)"/) || [])[1] || '';
                vd.push({ url: vid, title: vtitle, img: vpic, desc: '' });
                if (vd.length >= 40) break;
            }
        } catch (e) { log('cnflix搜索错误:' + e.message); }
        setResult(vd);
    `,

    /* 二级：只解析详情页的分集表（1 次请求），地址留给 lazy 现取 */
    二级: `js:
        try {
            var vmm = String(input).match(/detail\\/(\\d+)/);
            var vid = vmm ? vmm[1] : String(input).replace(/[^0-9]/g, '');
            var vdh = request('https://www.cnflix.tv/detail/' + vid + '/');
            var vre = /\\/play\\/\\d+-(\\d+)-(\\d+)\\//g;
            var vm, vset = {}, vnset = {};
            while ((vm = vre.exec(vdh)) !== null) {
                vset[vm[1]] = 1;
                vnset[vm[2]] = 1;
            }
            var vsids = Object.keys(vset).sort(function (a, b) { return parseInt(a, 10) - parseInt(b, 10); });
            var vnids = Object.keys(vnset).sort(function (a, b) { return parseInt(a, 10) - parseInt(b, 10); });
            var vname = (vdh.match(/og:title" content="([^"]*)"/) || [])[1] || (vdh.match(/<h1[^>]*>([^<]*)<\\/h1>/) || [])[1] || ('CNFLIX ' + vid);
            var vbn = String(vname).match(/《([^》]+)》/);
            if (vbn) vname = vbn[1];
            vname = String(vname).replace(/\\s*\\|\\s*CNFLIX\\s*$/, '').replace(/线上看[\\s\\S]*$/, '').replace(/[_\\-\\s\\|]+$/, '').trim();
            var vpic = (vdh.match(/og:image" content="([^"]*)"/) || [])[1] || '';
            /* 只输出一条线路组；B（线路）的兜底交给 lazy 依次试 1→2→3 */
            var veps = [];
            for (var vi2 = 0; vi2 < vsids.length && vi2 < 120; vi2++) {
                var vsid = vsids[vi2];
                var vlab = vsids.length > 1 ? ('第' + vsid + '集') : '播放';
                veps.push(vlab + '$https://www.cnflix.tv/play/' + vid + '-' + vsid + '-1/');
            }
            var vlines = veps.length ? [veps.join('#')] : [];
            var vfroms = veps.length ? [('CNFLIX·共' + vsids.length + '集')] : [];
            VOD = {
                vod_id: vid,
                vod_name: vname,
                vod_pic: vpic,
                vod_play_from: vfroms.join('$$$'),
                vod_play_url: vlines.join('$$$'),
                vod_content: vlines.length ? ('共 ' + vsids.length + ' 集 / ' + vnids.length + ' 条线路') : ('解析失败：详情页未找到分集链接（id=' + vid + '）')
            };
        } catch (e) { log('cnflix二级错误:' + e.message); }
    `,

    /* lazy：点某一集时才去拉播放页，解出真实 m3u8 */
    lazy: `js:
        function vB64(vs) {
            var vchars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
            var vout = '', vi = 0;
            vs = String(vs || '').replace(/[^A-Za-z0-9+/=]/g, '');
            while (vi < vs.length) {
                var v1 = vchars.indexOf(vs.charAt(vi++));
                var v2 = vchars.indexOf(vs.charAt(vi++));
                var v3 = vchars.indexOf(vs.charAt(vi++));
                var v4 = vchars.indexOf(vs.charAt(vi++));
                if (v1 < 0 || v2 < 0) break;
                vout += String.fromCharCode(((v1 << 2) | (v2 >> 4)) & 255);
                if (v3 >= 0) vout += String.fromCharCode((((v2 & 15) << 4) | (v3 >> 2)) & 255);
                if (v4 >= 0) vout += String.fromCharCode((((v3 & 3) << 6) | v4) & 255);
            }
            return vout;
        }
        function vDec(vs, venc) {
            var vraw = String(vs || '');
            if (String(venc) === '2') vraw = vB64(vraw);
            return vraw.replace(/%([0-9A-Fa-f]{2})/g, function (m, h) { return String.fromCharCode(parseInt(h, 16)); });
        }
        function vGrab(vu) {
            try {
                var vph = request(vu);
                var vpm = vph.match(/var\\s+player_aaaa\\s*=\\s*(\\{[\\s\\S]*?\\})\\s*<\\/script>/);
                if (!vpm) return '';
                var vpj = JSON.parse(vpm[1]);
                var vurl = vDec(vpj.url, vpj.encrypt);
                return (vurl && vurl.indexOf('http') === 0) ? vurl : '';
            } catch (e) { return ''; }
        }
        try {
            var vm2 = String(input).match(/\\/play\\/(\\d+)-(\\d+)-(\\d+)\\//);
            var vgot = '';
            if (vm2) {
                /* 同一集的 B（线路）有 1..N 条，第一条常因 CDN 抽风解不出，依次试前 3 条 */
                for (var vn = 1; vn <= 3 && !vgot; vn++) {
                    vgot = vGrab('https://www.cnflix.tv/play/' + vm2[1] + '-' + vm2[2] + '-' + vn + '/');
                }
            } else {
                vgot = vGrab(String(input));
            }
            if (vgot) input = { jx: 0, parse: 0, url: vgot };
            else log('cnflix lazy: 三条线路都没解出地址');
        } catch (e) { log('cnflix lazy错误:' + e.message); }
    `
}
