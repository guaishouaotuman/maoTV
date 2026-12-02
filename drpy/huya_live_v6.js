/*
 * 虎牙直播 v6 —— 全部 flv 线路转 https 多线输出（修「只播4秒 / 进画面无法播放」）
 * 依据（实测）：
 *   1. profileRoom 返回的 flv/hls 原始线路都是 http://，最终 302 到 IP 直连；
 *      App 在 https 环境下拦截混合内容 → 表现为进画面立刻失败。
 *   2. 旧脚本只取 multiLine[0]（常是坏线），首线失效即播不了。
 * 做法：
 *   a. flv 地址统一 http:// → https://（实测 200 且持续出流）；
 *   b. 该房间全部 flv 线路都转 https 输出为多条播放线路，播放器自动切换；
 *   c. 不用 hls（直链实测 403）。
 * 写法约定（真机引擎兼容，勿改）：
 *   1) 全文只出现一次规则声明，注释里绝不写那四个字（引擎 replace 只替换第一处，命中注释会导致整源空白）；
 *   2) 不在规则声明之前放任何顶层语句，不依赖 globalThis；
 *   3) 钩子内变量一律 v 前缀，避免与引擎内部 let d 冲突；
 *   4) 播放地址在一级直接给全，二级设为 '*'。
 */
var rule = {
    title: '虎牙直播·HTTPS多线v6',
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
                vu = vu.replace(/^http:\\/\\//, 'https://');
                if (vseen[vu]) return;
                vseen[vu] = 1;
                var vname = String(vln.cdnType || ('线路' + (vparts.length + 1)));
                vparts.push(vname + '$' + vu);
            });
            return vparts.join('#');
        }
        try {
            var vjo = JSON.parse(request(input));
            var vlist = ((vjo && vjo.data && vjo.data.datas) || []).slice(0, 20);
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
