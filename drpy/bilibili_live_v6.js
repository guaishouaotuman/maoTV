/*
 * 哔哩直播 v6 —— 优先用真机已验证可播的 HLS，再回退原画 FLV
 * 依据（2026-12-02 本地端实测）：
 *   - room/v1/Room/playUrl?platform=h5 返回的 m3u8 实测 HTTP 200 且为合法 #EXTM3U，
 *     这条通道在真机上已验证「打开即可播放」。
 *   - xlive/.../getRoomPlayInfo 的原画档 base_url 实为 _2500(2500Kbps)，
 *     直链在部分网络下返回 403，只作为 m3u8 取不到时的回退。
 *   - 画质上限由主播推流决定，接口只能拿到主播提供的最高档。
 * 写法约定（真机引擎兼容，勿改）：
 *   1) 全文只出现一次规则声明，注释里绝不写那四个字（引擎 replace 只替换第一处，命中注释会导致整源空白）；
 *   2) 不在 rule 之前放任何顶层语句，不依赖 globalThis；
 *   3) 钩子内变量一律 v 前缀，避免与引擎内 let d 冲突；
 *   4) 播放地址在一级直接给全，二级设为 '*'。
 */
var rule = {
    title: '哔哩直播·HLS优先v6',
    host: 'https://api.live.bilibili.com',
    url: '/room/v1/area/getRoomList?platform=web&parent_area_id=fyclass&cate_id=0&area_id=0&sort_type=online&page=fypage&page_size=15',
    class_name: '生活&网游&手游&单机&娱乐&电台&虚拟主播&知识&赛事',
    class_url: '10&2&3&6&1&5&9&11&13',
    headers: {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Referer': 'https://live.bilibili.com'
    },
    timeout: 12000,
    limit: 15,
    searchable: 0,
    quickSearch: 0,
    filterable: 0,
    play_parse: false,
    一级: `js:
        var vd = [];
        var vua = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36';
        function vHls(vrid) {
            try {
                var vt = request('https://api.live.bilibili.com/room/v1/Room/playUrl?cid=' + vrid + '&platform=h5&quality=0&otype=json',
                    { headers: { 'User-Agent': vua, 'Referer': 'https://live.bilibili.com' } });
                var vj = JSON.parse(vt);
                if (vj && vj.code === 0 && vj.data && vj.data.durl && vj.data.durl.length) return vj.data.durl[0].url || '';
            } catch (e) { log('hls fail ' + vrid); }
            return '';
        }
        function vFlv(vrid) {
            try {
                var vt = request('https://api.live.bilibili.com/xlive/web-room/v2/index/getRoomPlayInfo?room_id=' + vrid +
                    '&protocol=0,1&format=0,1,2&codec=0,1&qn=10000&platform=web&ptype=8',
                    { headers: { 'User-Agent': vua, 'Referer': 'https://live.bilibili.com' } });
                var vj = JSON.parse(vt);
                var vst = (((vj || {}).data || {}).playurl_info || {}).playurl || {};
                var varr = vst.stream || [];
                var vparts = [];
                for (var i = 0; i < varr.length && vparts.length < 4; i++) {
                    var vfmts = varr[i].format || [];
                    for (var j = 0; j < vfmts.length; j++) {
                        var vcds = vfmts[j].codec || [];
                        for (var k = 0; k < vcds.length; k++) {
                            var vui = vcds[k].url_info || [];
                            for (var n = 0; n < vui.length && vparts.length < 4; n++) {
                                var vfull = String(vui[n].host || '') + String(vcds[k].base_url || '') + String(vui[n].extra || '');
                                if (/^https?:/.test(vfull)) vparts.push('线路' + (vparts.length + 1) + '$' + vfull);
                            }
                        }
                    }
                }
                return vparts.join('#');
            } catch (e) { log('flv fail ' + vrid); }
            return '';
        }
        try {
            var vjo = JSON.parse(request(input));
            if (vjo.code !== 0) log('bili list code=' + vjo.code);
            (vjo.data || []).forEach(function (vit) {
                var vplay = vHls(vit.roomid);
                var vtag = '超清';
                if (!vplay) { vplay = vFlv(vit.roomid); vtag = '原画'; }
                if (!vplay) return;
                vd.push({
                    url: vplay,
                    title: vit.title || vit.uname,
                    img: vit.system_cover || vit.user_cover || vit.cover || '',
                    desc: vtag + ' · 👁' + vit.online + ' 🆙' + vit.uname
                });
            });
        } catch (e) { log('bili cate err: ' + e.message); }
        setResult(vd);
    `,
    二级: '*'
}
