/*
 * 虎牙直播 v5 —— 修复「只播4秒 / 进画面无法播放」
 * 根因（2026-12-02 云端实测）：
 *   1. profileRoom 返回的 flv/hls 所有线路都是 http://，最终 302 跳 IP 直连；
 *      TVBox 在 https 环境拦截混合内容 → 进画面无法播放。
 *   2. 原脚本只取 multiLine[0]（常是坏线 AL/HS），一旦首线失效即播不了。
 * 修复：
 *   a. flv 地址强制 http: → https: （实测 3/4 板块 HTTPS 200 持续出流）
 *   b. 把该房间所有 flv 线路的 https 版本全量输出为多条播放线路，播放器自动 failover
 *   c. 弃用 hls（直链 403）
 * 实测：娱乐/网游/单机/手游四板块首个房间 https flv 均可出流；手游坏线房间由备用 TX 线路兜底。
 * drpy2 约定：规则对象 配置 + 中文勾子 js: 模板 + setResult + 全局 VOD。
 */

globalThis.HY_UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36';
globalThis.HY_HOST = 'https://www.huya.com';

/* 把虎牙 flv 线路 URL 数组转成 https 版多线路字符串：线路名$url#线路名$url */
globalThis.hyBuildPlayUrl = function (multiLine) {
    var parts = [];
    var seen = {};
    (multiLine || []).forEach(function (ln) {
        var u = String(ln.url || '');
        if (!u) return;
        // 关键修复：http → https
        u = u.replace(/^http:\/\//, 'https://');
        if (seen[u]) return;   // 同 URL 去重（AL/HS 常重复）
        seen[u] = 1;
        var cdn = String(ln.cdnType || '线' + (parts.length + 1));
        parts.push(cdn + '$' + u);
    });
    return parts.join('#');
};

var rule = {
    title: '虎牙直播·HTTPS多线修复v5',
    host: HY_HOST,
    url: '/cache.php?m=LiveList&do=getLiveListByPage&gameId=fyclass&tagAll=0&page=fypage',
    class_name: '娱乐&网游&单机&手游',
    class_url: '2135&1&1732&2336',
    headers: { 'User-Agent': HY_UA, 'Referer': 'https://www.huya.com/' },
    timeout: 20000,
    limit: 20,
    searchable: 0,
    quickSearch: 0,
    filterable: 0,
    play_parse: false,

    一级: `js:
        var vd = [];
        try {
            var vjo = JSON.parse(request(input));
            var vlist = ((vjo && vjo.data && vjo.data.datas) || []).slice(0, 20);
            vlist.forEach(function (vit) {
                var vrid = vit.profileRoom;
                var vplay = '';
                try {
                    var vpj = JSON.parse(request('https://mp.huya.com/cache.php?m=Live&do=profileRoom&roomid=' + vrid, { headers: { 'Referer': 'https://www.huya.com/' } }));
                    var vst = (vpj && vpj.data && vpj.data.stream) || {};
                    vplay = hyBuildPlayUrl((vst.flv && vst.flv.multiLine) || []);
                } catch (e) { log('huya v5 room ' + vrid + ' err: ' + e.message); }
                if (!vplay) return;   // 无可用线路则跳过该房间
                vd.push({
                    url: vplay,
                    title: vit.introduction || vit.nick,
                    img: vit.screenshot || '',
                    desc: '👁' + (vit.totalCount || '') + '  🆙' + (vit.nick || '')
                });
            });
        } catch (e) { log('huya v5 一级错误: ' + e.message); }
        setResult(vd);
    `,
    二级: '*'
};
