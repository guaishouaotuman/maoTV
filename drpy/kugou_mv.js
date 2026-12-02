/*
 * 酷狗 MV 点播源（drpy2）
 * 接口（实测 2026-12-02）：
 *   热门：http://mobilecdn.kugou.com/api/v3/mv/hot?page=N&pagesize=20   （总量 50，三页）
 *   精选：http://mobilecdn.kugou.com/api/v3/mv/list?tag=all&page=1&pagesize=20 （仅 6 条）
 *   推荐分组：http://mobilecdn.kugou.com/api/v3/mv/recommend
 *        → 顶层直接是分组对象：mainland / hktw / japan / korea / west / new / live / hot，每组 4 条
 *   搜索：http://msearchcdn.kugou.com/api/v3/search/mv?keyword=**&page=N&pagesize=20
 *   取址：https://m.kugou.com/app/i/mv.php?cmd=100&hash=<完整hash>
 *         → mvdata 下 sq/hd/sd/rq 四档，取第一个有 downurl/backupdownurl 的
 * 说明：酷狗的 mv/rank、mv/class、mv/tag 等接口一律 "Access Deny"，所以板块只能取到上面这几类。
 * 写法约定：只出现一次规则声明；规则前无顶层语句；钩子变量 v 前缀；单条只给一个地址。
 */
var rule = {
    title: 'maoTV平台源',
    host: 'http://mobilecdn.kugou.com',
    homeUrl: 'http://mobilecdn.kugou.com/api/v3/mv/hot?page=1&pagesize=20',
    /* 首页推荐：复用一级，进入源就能看到内容 */
    推荐: '*',
    url: 'http://mobilecdn.kugou.com/api/v3/mv/hot?page=fypage&pagesize=20&c=fyclass',
    detailUrl: 'https://m.kugou.com/app/i/mv.php?cmd=100&hash=fyid',
    searchUrl: 'http://msearchcdn.kugou.com/api/v3/search/mv?keyword=**&page=fypage&pagesize=20',
    headers: { 'User-Agent': 'Mozilla/5.0 (Linux; Android 11) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36' },
    timeout: 15000,
    class_name: '🔥热门MV(50)&内地(4)&港台(4)&日韩(4)&韩国(4)&欧美(4)&新歌(4)&现场(4)&精选MV(6)',
    class_url: 'hot&mainland&hktw&japan&korea&west&new&live&choice',
    searchable: 1,
    quickSearch: 1,
    changeable: 0,
    filterable: 0,
    play_parse: false,
    一级: `js:
        var vd = [];
        function vPush(vlist) {
            (vlist || []).forEach(function (x) {
                if (!x.hash) return;
                var vdsc = '';
                if (x.playcount) vdsc = '播放 ' + Math.round(x.playcount / 10000) + ' 万';
                else if (x.duration) vdsc = '时长 ' + Math.round(x.duration / 60) + ' 分';
                vd.push({
                    url: String(x.hash),
                    title: (x.filename || '') + (x.singername ? ' - ' + x.singername : ''),
                    img: String(x.imgurl || '').replace('{size}', '400'),
                    desc: vdsc
                });
            });
        }
        try {
            var vs = String(input);
            var vcls = (vs.match(/[?&]c=([a-z]+)/) || [])[1] || 'hot';
            var vpg = parseInt((vs.match(/[?&]page=(\\d+)/) || [])[1] || '1', 10);
            if (vcls === 'hot') {
                if (vpg <= 3) vPush((((JSON.parse(request('http://mobilecdn.kugou.com/api/v3/mv/hot?page=' + vpg + '&pagesize=20'))).data) || {}).info);
            } else if (vcls === 'choice') {
                if (vpg <= 1) vPush((((JSON.parse(request('http://mobilecdn.kugou.com/api/v3/mv/list?tag=all&page=1&pagesize=20'))).data) || {}).info);
            } else {
                if (vpg <= 1) {
                    var vrec = JSON.parse(request('http://mobilecdn.kugou.com/api/v3/mv/recommend'));
                    vPush(vrec[vcls]);
                }
            }
        } catch (e) { log('酷狗一级错误:' + e.message); }
        setResult(vd);
    `,
    二级: `js:
        try {
            var vh = String(input).replace(/^.*hash=/, '').replace(/&.*$/, '');
            var vjo = JSON.parse(request('https://m.kugou.com/app/i/mv.php?cmd=100&hash=' + vh));
            var vmd = vjo.mvdata || {};
            var vurl = '';
            ['sq', 'hd', 'sd', 'rq'].forEach(function (k) {
                if (vurl) return;
                var v = vmd[k] || {};
                var u = v.downurl || ((v.backupdownurl || [])[0]) || '';
                if (u) vurl = u;
            });
            VOD = {
                vod_id: vh,
                vod_name: '',
                vod_play_from: '酷狗MV',
                vod_play_url: vurl ? ('播放$' + vurl) : '',
                vod_content: vurl ? '' : '取地址失败：该 MV 可能已下架'
            };
        } catch (e) { log('酷狗二级错误:' + e.message); }
    `,
    搜索: `js:
        var vd = [];
        try {
            var vkw = '';
            try { vkw = String(KEY || ''); } catch (e) { vkw = ''; }
            if (!vkw) vkw = String(input).replace(/^.*keyword=/, '').replace(/&.*$/, '');
            try { vkw = decodeURIComponent(vkw); } catch (e) {}
            var vjo = JSON.parse(request('http://msearchcdn.kugou.com/api/v3/search/mv?keyword=' + encodeURIComponent(vkw) + '&page=1&pagesize=20'));
            (((vjo.data) || {}).info || []).forEach(function (x) {
                if (!x.hash) return;
                vd.push({
                    url: String(x.hash),
                    title: (x.filename || '') + (x.singername ? ' - ' + x.singername : ''),
                    img: String(x.imgurl || '').replace('{size}', '400'),
                    desc: x.duration ? ('时长 ' + Math.round(x.duration / 60) + ' 分') : ''
                });
            });
        } catch (e) { log('酷狗搜索错误:' + e.message); }
        setResult(vd);
    `
}
