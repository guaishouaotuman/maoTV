/*
 * 虎牙直播 v8 —— 只挑人气房间 + 收紧线路数，减少「4 秒后自动切线路再卡死」
 * 实测依据（2026-12-02）：
 *   1. 房间列表里不少房间是「假在线」：flv 返回 200 但 0 字节即刻 EOF（例如官方赛事房 660000 的 5 条线路，
 *      AL/TX 都是 200/0 字节，HS/TX15/HS24 直接 403）。线路越多，播放器越容易在坏线之间来回切。
 *   2. 虎牙 HLS（*.hls.huya.com）实测一律 403，官方字段拼出来也是 403，不能用。
 *   3. 能出流的房间，https 跟随 302 后 8 秒可稳定读 1MB 以上，说明不是协议问题，是房间/线路本身坏。
 * 策略：
 *   - 只取人气前 12 的房间（totalCount 降序），坏房间概率更低；
 *   - 每个房间最多 3 条线路：TX 原址(http) → TX https → AL https，不再输出一堆 HS 死线；
 *   - 线路名带 CDN 前缀，真机可手动切。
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
        function vPick(vmulti) {
            var vparts = [], vseen = {};
            (vmulti || []).forEach(function (vln) {
                var vu = String(vln.url || '');
                if (!vu || vparts.length >= 3) return;
                var vcdn = String(vln.cdnType || '');
                if (vcdn.indexOf('HS') === 0) return;          /* HS 系实测 403，直接丢弃 */
                var vraw = vu;
                var vssl = vu.replace(/^http:\\/\\//, 'https://');
                if (!vseen[vraw]) { vseen[vraw] = 1; vparts.push(vcdn + '-HTTP$' + vraw); }
                if (vparts.length < 3 && !vseen[vssl]) { vseen[vssl] = 1; vparts.push(vcdn + '-SSL$' + vssl); }
            });
            return vparts.join('#');
        }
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
                    vplay = vPick((vst.flv && vst.flv.multiLine) || []);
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
