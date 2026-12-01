/*
 * 哔哩直播（免 Cookie · 一级直出版）
 * 与「免ck」版的唯一区别：播放地址在一级里直接取好，点击即播，不依赖二级钩子。
 * 用于定位「一级有内容、点进去 没找到数据」到底出在二级还是播放器。
 */
var rule = {
    title: '哔哩直播·一级直出',
    host: 'https://api.live.bilibili.com',
    url: '/room/v1/area/getRoomList?platform=web&parent_area_id=fyclass&cate_id=0&area_id=0&sort_type=online&page=fypage&page_size=15',
    class_name: '生活&网游&手游&单机&娱乐&电台&虚拟主播&知识&赛事',
    class_url: '10&2&3&6&1&5&9&11&13',
    headers: {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Referer': 'https://live.bilibili.com'
    },
    timeout: 8000,
    limit: 15,
    searchable: 0,
    quickSearch: 0,
    filterable: 0,
    play_parse: false,
    一级: `js:
        let d = [];
        let jo = JSON.parse(request(input));
        if (jo.code !== 0) { log('B站接口code=' + jo.code); setResult(d); }
        (jo.data || []).forEach(function(it){
            let url = '';
            try {
                let pj = JSON.parse(request('https://api.live.bilibili.com/room/v1/Room/playUrl?cid=' + it.roomid + '&platform=h5&quality=0&otype=json'));
                if (pj && pj.code === 0 && pj.data && pj.data.durl && pj.data.durl.length) {
                    url = pj.data.durl[0].url;
                }
            } catch (e) { log('playUrl err ' + it.roomid + ' ' + e); }
            d.push({
                url: url,
                title: it.title || it.uname,
                img: it.system_cover || it.user_cover || it.cover || '',
                desc: '👁' + it.online + '  🆙' + it.uname
            });
        });
        setResult(d);
    `,
    二级: '*'
}
