/*
 * 哔哩直播 v5 —— 尽量提升画质 + 多 CDN 回退
 * 背景（2026-12-02 云端实测）：
 *   - 旧接口 room/v1/Room/playUrl 免 Cookie 下 accept_quality=['4']、current_qn=250，
 *     传任何 qn 都只返回 250（超清），强拿原画失败。
 *   - 新接口 xlive/web-room/v2/index/getRoomPlayInfo 免 Cookie 即返回
 *     accept_qn=[10000, 250]（原画+超清）、flv/hls 多格式 + 多条 CDN url_info。
 *   - 但原画 base_url 实为 _2500（2500Kbps），ffprobe 实测该房间 720x1280——
 *     **画质上限由主播推流决定**，接口只能保证拿到主播提供的最高档。
 * 修复/改进：
 *   a. 改用 getRoomPlayInfo，优先 qn=10000（原画），无则退 250（超清）
 *   b. 同一画质把所有 CDN url_info 全量输出为多线路，播放器自动 failover
 *   c. flv(avc) 优先（兼容性最好），m3u8 次选
 *   d. 标题标注在线人数，便于用户挑高码率主播
 * drpy2 约定：规则对象 配置 + 中文勾子 js: 模板 + setResult。
 *
 * 说明：getRoomPlayInfo 返回的 url 需 host + base_url + extra 拼接。
 */

globalThis.BL_UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36';
globalThis.BL_HOST = 'https://api.live.bilibili.com';

/* 按 qn 取该房间的播放线路串：线路名$url#... */
globalThis.blPlayByQn = function (rid, wantQn) {
    var api = BL_HOST + '/xlive/web-room/v2/index/getRoomPlayInfo?room_id=' + rid +
        '&protocol=0,1&format=0,1,2&codec=0,1&qn=' + wantQn + '&platform=web&ptype=8';
    var jo = JSON.parse(request(api, { headers: { 'Referer': 'https://live.bilibili.com', 'User-Agent': BL_UA } }));
    if (!jo || jo.code !== 0) return { qn: 0, url: '' };
    var streams = (((jo.data || {}).playurl_info || {}).playurl || {}).stream || [];

    // 优先 flv + avc，其次任意格式；找含目标 qn 的 codec
    var candidates = [];
    streams.forEach(function (s) {
        (s.format || []).forEach(function (f) {
            (f.codec || []).forEach(function (c) {
                var acc = c.accept_qn || [];
                if (acc.indexOf(wantQn) < 0 && acc.indexOf(250) < 0) return;
                var ui = c.url_info || [];
                ui.forEach(function (u) {
                    var full = String(u.host || '') + String(c.base_url || '') + String(u.extra || '');
                    if (!/^https?:/.test(full)) return;
                    var isFlv = /\.flv/.test(String(c.base_url || ''));
                    var isAvc = /avc/i.test(String(c.codec_name || ''));
                    candidates.push({
                        score: (isFlv ? 2 : 0) + (isAvc ? 1 : 0),
                        label: (isFlv ? 'FLV' : 'HLS') + '-' + (u.host || '').replace(/^https?:\/\//, '').split('.')[0],
                        url: full
                    });
                });
            });
        });
    });
    if (!candidates.length) return { qn: 0, url: '' };
    candidates.sort(function (a, b) { return b.score - a.score; });
    var parts = [], seen = {};
    candidates.forEach(function (x) {
        if (seen[x.url]) return;
        seen[x.url] = 1;
        parts.push(x.label + '$' + x.url);
    });
    return { qn: wantQn, url: parts.join('#') };
};

var rule = {
    title: '哔哩直播·原画优先v5',
    host: BL_HOST,
    url: '/room/v1/area/getRoomList?platform=web&parent_area_id=fyclass&cate_id=0&area_id=0&sort_type=online&page=fypage&page_size=15',
    class_name: '生活&网游&手游&单机&娱乐&电台&虚拟主播&知识&赛事',
    class_url: '10&2&3&6&1&5&9&11&13',
    headers: { 'User-Agent': BL_UA, 'Referer': 'https://live.bilibili.com' },
    timeout: 10000,
    limit: 15,
    searchable: 0,
    quickSearch: 0,
    filterable: 0,
    play_parse: false,

    一级: `js:
        var vd = [];
        try {
            var vjo = JSON.parse(request(input));
            if (vjo.code !== 0) { log('B站接口code=' + vjo.code); setResult(vd); }
            (vjo.data || []).forEach(function (vit) {
                var vrid = vit.roomid;
                var vplay = '', vqnTag = '';
                try {
                    // 先试原画 10000，失败退超清 250
                    var vr = blPlayByQn(vrid, 10000);
                    if (!vr.url) { vr = blPlayByQn(vrid, 250); vqnTag = '超清'; }
                    else { vqnTag = '原画'; }
                    vplay = vr.url;
                } catch (e) { log('B站 v5 room ' + vrid + ' err: ' + e.message); }
                if (!vplay) return;
                vd.push({
                    url: vplay,
                    title: (vit.title || vit.uname) + ' [' + vqnTag + ']',
                    img: vit.system_cover || vit.user_cover || vit.cover || '',
                    desc: '👁' + vit.online + '  🆙' + vit.uname
                });
            });
        } catch (e) { log('B站 v5 一级错误: ' + e.message); }
        setResult(vd);
    `,
    二级: '*'
};
