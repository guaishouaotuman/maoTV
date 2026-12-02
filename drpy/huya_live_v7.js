/*
 * 虎牙直播 v7 —— 每条 flv 同时给 http 原址与 https 版，让播放器自己选
 * 背景（2026-12-02）：
 *   - profileRoom 的 flv 原始线路全是 http://，请求后 302 到 IP 型 CDN（bytefcdnrd 等）；
 *     v5/v6 把 http 全改写成 https 后，真机出现「播 4 秒左右转圈、随后黑屏」；
 *     B站直播（同为 https m3u8）在同一次真机测试里正常，说明不是播放器不支持 https 本身。
 *   - 现在改为「同一房间：http 原址在前、https 版在后」，真机可在播放器里直接切线路判断。
 *   - 虎牙的 hls（*.hls.huya.com）实测一律 403，故不使用。
 * 写法约定（真机引擎兼容，勿改）：
 *   1) 全文只出现一次规则声明，注释里绝不写那四个字（引擎 replace 只替换第一处，命中注释会导致整源空白）；
 *   2) 不在规则声明之前放任何顶层语句，不依赖 globalThis；
 *   3) 钩子内变量一律 v 前缀，避免与引擎内部 let d 冲突；
 *   4) 播放地址在一级直接给全，二级设为 '*'。
 */
var rule = {
    title: '虎牙直播·HTTP优先多线v7',
    host: 'https://www.huya.com',
    url: '/cache.php?m=LiveList&do=getLiveListByPage&gameId=fyclass&tagAll=0&page=fypage',
    class_name: '娱乐&网游&单机&手游',
    class_url: '2135&1&1732&2336',
    headers: {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Referer': 'https://www.huya.com/'
    },
    timeout: 20000,
    limit: 20,
    searchable: 0,
    quickSearch: 0,
    filterable: 0,
    play_parse: false,
    一级: `js:
        var vd = [];
        function vLines(vmulti) {
            var vparts = [], vseen = {};
            (vmulti || []).forEach(function (vln) {
                var vu = String(vln.url || '');
                if (!vu) return;
                var vcdn = String(vln.cdnType || '线路');
                var vraw = vu;
                var vssl = vu.replace(/^http:\\/\\//, 'https://');
                if (!vseen[vraw] && vparts.length < 6) { vseen[vraw] = 1; vparts.push(vcdn + '-HTTP$' + vraw); }
                if (!vseen[vssl] && vparts.length < 6) { vseen[vssl] = 1; vparts.push(vcdn + '-SSL$' + vssl); }
            });
            return vparts.join('#');
        }
        try {
            var vjo = JSON.parse(request(input));
            var vlist = ((vjo && vjo.data && vjo.data.datas) || []).slice(0, 15);
            vlist.forEach(function (vit) {
                var vplay = '';
                try {
                    var vt = request('https://mp.huya.com/cache.php?m=Live&do=profileRoom&roomid=' + vit.profileRoom,
                        { headers: { 'Referer': 'https://www.huya.com/' } });
                    var vst = ((JSON.parse(vt) || {}).data || {}).stream || {};
                    vplay = vLines((vst.flv && vst.flv.multiLine) || []);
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
        setResult(vd);
    `,
    二级: '*'
}
