/*
 * 金牌 —— drpy 脚本（TVBox 主流写法）
 * 源：微信文件 金牌.txt（v2 口令解码后的 JSON）
 * 写法参考：qist/tvbox 仓库 js/ 目录主流源
 * 接口：m.gs4x7nq4.com 的 JSON API，SHA1(MD5(query+key+t)) 签名
 */

var JP_HOST = "https://m.gs4x7nq4.com";
var JP_KEY = "cb808529bae6b6be45ecfab29a4889bc";

globalThis.jpGuid = function () {
    return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function (c) {
        var r = Math.random() * 16 | 0;
        var v = c == 'x' ? r : (r & 0x3 | 0x8);
        return v.toString(16);
    });
};

globalThis.jpSign = function (query) {
    var t = String(new Date().getTime());
    var signkey = query + '&key=' + JP_KEY + '&t=' + t;
    var key = CryptoJS.SHA1(CryptoJS.MD5(signkey).toString()).toString();
    return { t: t, sign: key };
};

globalThis.jpRequest = function (url) {
    var q = url.split('?')[1] || '';
    var s = jpSign(q);
    return JSON.parse(request(url, {
        headers: {
            'Referer': JP_HOST + '/',
            'deviceId': jpGuid(),
            'sign': s.sign,
            't': s.t
        }
    }));
};

globalThis.jpList = function (resp) {
    var d = [];
    var list = (resp && resp.data && resp.data.list) || [];
    list.forEach(function (it) {
        d.push({
            title: it.vodName || '',
            img: it.vodPic || '',
            desc: it.vodVersion || it.vodArea || '',
            url: it.vodId + ''
        });
    });
    return d;
};

var rule = {
    title: '金牌',
    host: JP_HOST,
    desc: '由金牌小程序规则移植，签名接口沿用源文件。',
    homeUrl: JP_HOST + '/api/mw-movie/anonymous/video/list?pageNum=1&pageSize=30&sort=1&sortBy=1&type1=1',
    url: JP_HOST + '/api/mw-movie/anonymous/video/list?pageNum=fypage&pageSize=30&sort=1&sortBy=1&type1=fyclass',
    detailUrl: JP_HOST + '/detail/fyid',
    searchUrl: JP_HOST + '/api/mw-movie/anonymous/video/searchByWordPageable?keyword=**&pageNum=fypage&pageSize=12&type=false',
    searchable: 1,
    quickSearch: 1,
    filterable: 1,
    headers: { 'User-Agent': 'Mozilla/5.0 (Linux; Android 11) AppleWebKit/537.36 Mobile Safari/537.36' },
    timeout: 8000,
    class_name: '电影&电视剧&动漫&综艺',
    class_url: '1&2&4&3',
    play_parse: true,

    lazy: `js:
        // 二级写入的是播放接口 URL，实时签名换取 m3u8 后再播放
        try {
            if (/video\\/episode\\/url/.test(input)) {
                var resp = jpRequest(input);
                var list = (resp && resp.data && resp.data.list) || [];
                if (list.length && list[0].url) {
                    input = { jx: 0, url: list[0].url, parse: 0 };
                }
            } else {
                input = { jx: 0, url: input, parse: 0 };
            }
        } catch (e) {
            log('金牌lazy错误:' + e.message);
        }
    `,

    推荐: `js:
        var d = [];
        try {
            d = jpList(jpRequest(input));
        } catch (e) {
            log('金牌推荐错误:' + e.message);
        }
        setResult(d);
    `,

    一级: `js:
        var d = [];
        try {
            d = jpList(jpRequest(input));
        } catch (e) {
            log('金牌一级错误:' + e.message);
        }
        setResult(d);
    `,

    二级: `js:
        try {
            var vodId = input.split('/').pop();
            // 详情页 HTML 中嵌有转义的 JSON，提取 episodeList 与影片元数据
            var html = request(input);
            var eps = [];
            try {
                var i = html.indexOf('episodeList');
                var s = html.indexOf('[', i);
                var e = html.indexOf(']', s);
                if (i >= 0 && s > i && e > s) {
                    var raw = html.slice(s, e + 1);
                    var clean = raw.replace(/\\\\"/g, '"').replace(/\\\\\\//g, '/');
                    eps = JSON.parse(clean);
                }
            } catch (err) {
                log('金牌剧集解析错误:' + err.message);
            }
            VOD = { vod_id: vodId, vod_name: '金牌 ' + vodId };
            var titles = [];
            var urls = [];
            eps.forEach(function (ep) {
                if (!ep.nid) return;
                var q = 'clientType=3&id=' + vodId + '&nid=' + ep.nid;
                var u = JP_HOST + '/api/mw-movie/anonymous/v2/video/episode/url?' + q;
                // 只写入原始接口地址，签名在 lazy 阶段实时生成，避免过期
                titles.push(ep.name || '播放');
                urls.push(u);
            });
            VOD.vod_play_from = '金牌';
            VOD.vod_play_url = titles.map(function (t, i) { return t + '$' + urls[i]; }).join('#');
        } catch (e) {
            log('金牌二级错误:' + e.message);
        }
    `,

    搜索: `js:
        var d = [];
        try {
            d = jpList(jpRequest(input));
        } catch (e) {
            log('金牌搜索错误:' + e.message);
        }
        setResult(d);
    `
};
