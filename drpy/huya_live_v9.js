/*
 * 虎牙直播 v9 —— 每个房间只给一条地址（真机验证：多线路会被当成分集）
 *
 * 2026-12-02 真机截图结论（TVBoxOSC）：
 *   vod_play_url 里用 '#' 拼多线路时，App 会把它当「分集」解析，出现两种坏现象：
 *     ① 切到第 2 条时「播放地址」直接显示成线路名（如 TX-SSL），播不了；
 *     ② 地址尾部多出 '#AL-SSL' 之类残串，播放器报「视频播放出错」。
 *   所以本源每条只输出一个地址，不再拼 '#'。
 * 另外：HS 系线路实测 403，优先跳过，只有在没有其它线路时才回退使用。
 *
 * 写法约定（真机引擎兼容，勿改）：
 *   1) 全文只出现一次规则声明，注释里绝不写那四个字；
 *   2) 不在规则声明之前放任何顶层语句，不依赖 globalThis；
 *   3) 钩子内变量一律 v 前缀；
 *   4) 播放地址在一级直接给全，二级设为 '*'。
 */
var rule = {
    title: 'maoTV平台源',
    host: 'https://www.huya.com',
    url: '/cache.php?m=LiveList&do=getLiveListByPage&gameId=fyclass&tagAll=0&page=fypage',
    class_name: '娱乐&网游&单机&手游',
    class_url: '2135&1&1732&2336',
    headers: {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Referer': 'https://www.huya.com/'
    },
    timeout: 20000,
    limit: 12,
    searchable: 0,
    quickSearch: 0,
    filterable: 0,
    play_parse: false,
    一级: `js:
        var vd = [];
        var vpg = 1;
        try { vpg = parseInt(MY_PAGE, 10) || 1; } catch (e) { vpg = 1; }
        if (vpg > 1) { setResult([]); } else {
        try {
            var vjo = JSON.parse(request(input));
            var vlist = ((vjo && vjo.data && vjo.data.datas) || []).slice(0, 30);
            vlist.sort(function (a, b) { return (parseInt(b.totalCount, 10) || 0) - (parseInt(a.totalCount, 10) || 0); });
            vlist.slice(0, 12).forEach(function (vit) {
                var vplay = '';
                try {
                    var vt = request('https://mp.huya.com/cache.php?m=Live&do=profileRoom&roomid=' + vit.profileRoom,
                        { headers: { 'Referer': 'https://www.huya.com/' } });
                    var vst = ((JSON.parse(vt) || {}).data || {}).stream || {};
                    var vml = (vst.flv && vst.flv.multiLine) || [];
                    for (var vi = 0; vi < vml.length && !vplay; vi++) {
                        var vu = String(vml[vi].url || '');
                        var vcdn = String(vml[vi].cdnType || '');
                        if (vu && vcdn.indexOf('HS') !== 0) vplay = vu;
                    }
                    if (!vplay) {
                        for (var vk = 0; vk < vml.length && !vplay; vk++) {
                            if (vml[vk].url) vplay = String(vml[vk].url);
                        }
                    }
                } catch (e) { log('huya room ' + vit.profileRoom + ' err'); }
                if (!vplay) return;
                vd.push({
                    url: vplay,
                    title: vit.introduction || vit.nick,
                    img: vit.screenshot || '',
                    desc: '👁' + (vit.totalCount || '') + ' 🆙' + (vit.nick || '')
                });
            });
        } catch (e) { log('huya cate err: ' + e.message); }
        }
        setResult(vd);
    `,
    二级: '*'
}
