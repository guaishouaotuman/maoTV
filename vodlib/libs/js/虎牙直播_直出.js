/*
 * 虎牙直播（直出播放版）
 * 一级：gameId 直接写死，用 fyclass 替换；同时把每个房间的 hls 地址一并解析好（默认取前 15 个房间）。
 * 播放：地址在一级就给全，点击即播，不经过二级钩子。
 */
var rule = {
    title: '虎牙直播·直出',
    host: 'https://www.huya.com',
    url: '/cache.php?m=LiveList&do=getLiveListByPage&gameId=fyclass&tagAll=0&page=fypage',
    class_name: '娱乐&网游&单机&手游',
    class_url: '2135&1&1732&2336',
    headers: {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    },
    timeout: 15000,
    limit: 15,
    searchable: 0,
    quickSearch: 0,
    filterable: 0,
    play_parse: false,
    一级: `js:
        let d = [];
        let jo = JSON.parse(request(input));
        let list = ((jo && jo.data && jo.data.datas) || []).slice(0, 15);
        list.forEach(function(it){
            let play = '';
            try {
                let pj = JSON.parse(request('https://mp.huya.com/cache.php?m=Live&do=profileRoom&roomid=' + it.profileRoom));
                let st = (pj && pj.data && pj.data.stream) || {};
                let ml = (st.hls && st.hls.multiLine) || [];
                if (ml.length) { play = ml[0].url; }
            } catch (e) { log('huya play err ' + it.profileRoom + ' ' + e); }
            d.push({
                url: play,
                title: it.introduction || it.nick,
                img: it.screenshot || '',
                desc: '👁' + (it.totalCount || '') + '  🆙' + (it.nick || '')
            });
        });
        setResult(d);
    `,
    二级: '*'
}
