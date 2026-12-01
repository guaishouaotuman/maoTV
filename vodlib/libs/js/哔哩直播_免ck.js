/*
 * 哔哩直播（免 Cookie 版）
 * 接口：api.live.bilibili.com/room/v1/area/getRoomList  —— 无需 Cookie / 无需登录态
 * 播放：api.live.bilibili.com/room/v1/Room/playUrl      —— 返回 m3u8
 * 说明：不使用 xlive/.../second/getList（无 Cookie 时返回 -352），故本脚本可裸跑。
 */
var rule = {
    title: '哔哩直播·免Cookie',
    host: 'https://api.live.bilibili.com',
    url: '/room/v1/area/getRoomList?platform=web&parent_area_id=fyclass&cate_id=0&area_id=0&sort_type=online&page=fypage&page_size=30',
    class_name: '生活&网游&手游&单机&娱乐&电台&虚拟主播&知识&赛事',
    class_url: '10&2&3&6&1&5&9&11&13',
    headers: {
        'User-Agent': 'PC_UA',
        'Referer': 'https://live.bilibili.com'
    },
    timeout: 6000,
    limit: 30,
    searchable: 0,
    quickSearch: 0,
    filterable: 0,
    play_parse: false,
    一级: `js:
        let d = [];
        let jo = JSON.parse(request(input));
        if (jo.code !== 0) { log('B站接口code=' + jo.code); setResult(d); }
        (jo.data || []).forEach(function(it){
            d.push({
                url: String(it.roomid),
                title: it.title || it.uname,
                img: it.system_cover || it.user_cover || it.cover || '',
                desc: '👁' + it.online + '  🆙' + it.uname
            });
        });
        setResult(d);
    `,
    二级: `js:
        let aid = (input.match(/(\\d+)/) || [])[1];
        let jo = JSON.parse(request('https://api.live.bilibili.com/room/v1/Room/playUrl?cid=' + aid + '&platform=h5&quality=0&otype=json'));
        let url = jo.data.durl[0].url;
        VOD = { vod_id: aid, vod_name: 'B站直播-' + aid, vod_play_from: 'B站直播', vod_play_url: '直播线路$' + url };
    `
}
