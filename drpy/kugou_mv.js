/*
 * 酷狗 MV 点播源（drpy2）
 * 接口（实测 2026-12-02）：
 *   热门：http://mobilecdn.kugou.com/api/v3/mv/hot?page=N&pagesize=20
 *         → data.info[] 含 filename / singername / hash / imgurl（imgurl 里 {size} 需替换）
 *   搜索：http://msearchcdn.kugou.com/api/v3/search/mv?keyword=**&page=N&pagesize=20
 *   取址：https://m.kugou.com/app/i/mv.php?cmd=100&hash=<完整hash>
 *         → mvdata 下 sq/hd/sd/rq 四档，取第一个有 downurl/backupdownurl 的
 * 说明：v19 里只有「酷狗音乐」（csp 音频），没有 MV 视频，本源补这一块。
 * 写法约定：只出现一次规则声明；规则前无顶层语句；钩子变量 v 前缀；单条只给一个地址。
 */
var rule = {
    title: 'maoTV平台源',
    host: 'http://mobilecdn.kugou.com',
    homeUrl: 'http://mobilecdn.kugou.com/api/v3/mv/hot?page=1&pagesize=20',
    url: 'http://mobilecdn.kugou.com/api/v3/mv/hot?page=fypage&pagesize=20',
    detailUrl: 'https://m.kugou.com/app/i/mv.php?cmd=100&hash=fyid',
    searchUrl: 'http://msearchcdn.kugou.com/api/v3/search/mv?keyword=**&page=fypage&pagesize=20',
    headers: { 'User-Agent': 'Mozilla/5.0 (Linux; Android 11) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36' },
    timeout: 15000,
    class_name: '热门MV',
    class_url: 'hot',
    searchable: 1,
    quickSearch: 1,
    changeable: 0,
    filterable: 0,
    play_parse: false,
    一级: `js:
        var vd = [];
        try {
            var vjo = JSON.parse(request(input));
            var vlist = ((vjo.data || {}).info || []);
            vlist.forEach(function (x) {
                if (!x.hash) return;
                var vimg = String(x.imgurl || '').replace('{size}', '400');
                vd.push({
                    url: String(x.hash),
                    title: (x.filename || '') + (x.singername ? ' - ' + x.singername : ''),
                    img: vimg,
                    desc: x.duration ? ('时长 ' + Math.round(x.duration / 60) + ' 分') : ''
                });
            });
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
                vod_name: '酷狗 MV',
                vod_play_from: '酷狗MV',
                vod_play_url: vurl ? ('播放$' + vurl) : '',
                vod_content: vurl ? '' : '取地址失败：该 MV 可能已下架'
            };
        } catch (e) { log('酷狗二级错误:' + e.message); }
    `,
    搜索: `js:
        var vd = [];
        try {
            var vjo = JSON.parse(request(input));
            var vlist = ((vjo.data || {}).info || []);
            vlist.forEach(function (x) {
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
