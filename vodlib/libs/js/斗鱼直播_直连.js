/*
 * 斗鱼直播（直出播放版）
 * 一级：分类 ID 直接写死，用 fyclass 替换（不依赖 {{fl.cateId}} 模板，真机才不会 type= 为空）
 * 播放：JustLive(live.yj1211.work) 已 NXDOMAIN 停服；改用 epg.112114.xyz 房间代理，且地址在一级直接给出，
 *       点击即播，不经过二级钩子。
 */
var rule = {
    title: '斗鱼直播·直出',
    host: 'https://m.douyu.com',
    url: '/api/room/list?page=fypage&type=fyclass',
    class_name: '娱乐天地&网游竞技&单机热游&手游休闲&颜值&科技文化&语音互动&语音直播&正能量',
    class_url: 'yqk&LOL&TVgame&wzry&yz&smkj&yiqiwan&ylkh&znl',
    headers: {
        'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1',
        'Referer': 'https://m.douyu.com/'
    },
    timeout: 8000,
    limit: 20,
    searchable: 0,
    quickSearch: 0,
    filterable: 0,
    play_parse: false,
    一级: `js:
        let d = [];
        let jo = JSON.parse(request(input));
        let list = (jo && jo.data && jo.data.list) || [];
        list.forEach(function(it){
            d.push({
                url: 'https://epg.112114.xyz/douyu/' + it.rid,
                title: it.roomName,
                img: it.roomSrc || it.verticalSrc || '',
                desc: '👁' + (it.hn || '') + '  🆙' + (it.nickname || '')
            });
        });
        setResult(d);
    `,
    二级: '*'
}
