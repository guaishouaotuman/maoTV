/*
 * CNFLIX 点播源（drpy2）—— www.cnflix.tv
 * 站点是苹果CMS伪静态 HTML（不是 JSON 接口），所以走 HTML 解析：
 *   分类：https://www.cnflix.tv/type/{slug}/
 *         slug：movies / tv / anime / varietyshow / documentaries / shortdrama / krdrama
 *   搜索：https://www.cnflix.tv/vodsearch/?wd=**   （中文必须自己 encodeURIComponent）
 *   详情：https://www.cnflix.tv/detail/{id}/  → 内含 /play/{id}-{sid}-{nid}/ 分集链接
 *   播放：https://www.cnflix.tv/play/{id}-{sid}-{nid}/ 内嵌
 *         var player_aaaa={"encrypt":2,"url":"<base64>"} → unescape(base64解码(url)) 即 m3u8
 * 说明：详情页里没有直链，必须逐集打开播放页取；为控制耗时，二级只解析第一线路的前 4 集。
 * 卡片有两种排版：分类页标题在 <a title="...">，搜索结果标题在后面的 <div class="thumb-txt">。
 * 写法约定：只出现一次规则声明；规则前无顶层语句；钩子变量 v 前缀。
 */
var rule = {
    title: 'maoTV平台源',
    host: 'https://www.cnflix.tv',
    homeUrl: 'https://www.cnflix.tv/type/movies/',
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
    play_parse: false,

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

    /* 二级：详情取分集链接 → 逐集打开播放页 → 解出 m3u8 */
    二级: `js:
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
        function vUnesc(vs) {
            return String(vs || '').replace(/%([0-9A-Fa-f]{2})/g, function (m, h) {
                return String.fromCharCode(parseInt(h, 16));
            });
        }
        function vDecode(vs, venc) {
            var vraw = String(vs || '');
            if (String(venc) === '2') vraw = vB64(vraw);
            return vUnesc(vraw);
        }
        try {
            var vmm = String(input).match(/detail\\/(\\d+)/);
            var vid = vmm ? vmm[1] : String(input).replace(/[^0-9]/g, '');
            var vdh = request('https://www.cnflix.tv/detail/' + vid + '/');
            var vre = /\\/play\\/\\d+-(\\d+)-(\\d+)\\//g;
            var vm, vsid = '', vnids = [], vseen = {};
            while ((vm = vre.exec(vdh)) !== null) {
                if (!vsid) vsid = vm[1];
                if (vm[1] !== vsid) continue;
                if (vseen[vm[2]]) continue;
                vseen[vm[2]] = 1;
                vnids.push(vm[2]);
            }
            var vname = (vdh.match(/og:title" content="([^"]*)"/) || [])[1] || (vdh.match(/<h1[^>]*>([^<]*)<\\/h1>/) || [])[1] || ('CNFLIX ' + vid);
            var vbn = String(vname).match(/《([^》]+)》/);
            if (vbn) vname = vbn[1];
            vname = String(vname).replace(/\\s*\\|\\s*CNFLIX\\s*$/, '').replace(/线上看[\\s\\S]*$/, '').trim();
            var vpic = (vdh.match(/og:image" content="([^"]*)"/) || [])[1] || '';
            var vlines = [];
            for (var vi2 = 0; vi2 < vnids.length && vi2 < 4; vi2++) {
                try {
                    var vph = request('https://www.cnflix.tv/play/' + vid + '-' + vsid + '-' + vnids[vi2] + '/');
                    var vpm = vph.match(/var\\s+player_aaaa\\s*=\\s*(\\{[\\s\\S]*?\\})\\s*<\\/script>/);
                    if (!vpm) continue;
                    var vpj = JSON.parse(vpm[1]);
                    var vurl = vDecode(vpj.url, vpj.encrypt);
                    if (vurl && vurl.indexOf('http') === 0) {
                        vlines.push((vnids.length > 1 ? ('第' + (vi2 + 1) + '集') : '播放') + '$' + vurl);
                    }
                } catch (e) { log('cnflix 第' + (vi2 + 1) + '集取址失败'); }
            }
            VOD = {
                vod_id: vid,
                vod_name: vname,
                vod_pic: vpic,
                vod_play_from: 'CNFLIX',
                vod_play_url: vlines.join('#'),
                vod_content: vlines.length ? '' : ('解析失败：未取到地址（id=' + vid + ' sid=' + vsid + ' 集=' + vnids.length + '）')
            };
        } catch (e) { log('cnflix二级错误:' + e.message); }
    `
}
