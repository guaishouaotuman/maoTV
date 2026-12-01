/*
 * 虎牙直播（FLV 直出版）
 * 背景：hls 主播放列表内层地址为 http://113.x.x.x 且实测 403；flv 线路实测 302 后 200 正常出流，
 *       maoTV 旧版虎牙脚本也是把 hls 改写成 flv 播放，与此一致。
 * 一级：gameId 直写 + fyclass 替换，同时解析好每个房间的 flv 地址（每类前 20 间）；二级 '*'
 */
var rule = {
    title: '虎牙直播·FLV',
    host: 'https://www.huya.com',
    url: '/cache.php?m=LiveList&do=getLiveListByPage&gameId=fyclass&tagAll=0&page=fypage',
    class_name: '娱乐&网游&单机&手游',
    class_url: '2135&1&1732&2336',
    headers: {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    },
    timeout: 20000,
    limit: 20,
    searchable: 0,
    quickSearch: 0,
    filterable: 0,
    play_parse: false,
    一级: `js:
        let d = [];
        let jo = JSON.parse(request(input));
        let list = ((jo && jo.data && jo.data.datas) || []).slice(0, 20);
        list.forEach(function(it){
            let play = '';
            try {
                let pj = JSON.parse(request('https://mp.huya.com/cache.php?m=Live&do=profileRoom&roomid=' + it.profileRoom));
                let st = (pj && pj.data && pj.data.stream) || {};
                let ml = (st.flv && st.flv.multiLine) || [];
                if (ml.length) { play = ml[0].url; }
            } catch (e) { log('huya flv err ' + it.profileRoom + ' ' + e); }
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
