/*
 * 虎牙直播（直连版 · 不依赖 filter_url 模板）
 * 分类 gameId 直接写在 class_url 里，用 fyclass 替换。
 * 播放：mp.huya.com 的 profileRoom 接口直接返回带 wsSecret/wsTime 的 hls 地址，实测可直接播。
 */
var rule = {
    title: '虎牙直播·直连',
    host: 'https://www.huya.com',
    url: '/cache.php?m=LiveList&do=getLiveListByPage&gameId=fyclass&tagAll=0&page=fypage',
    class_name: '娱乐&网游&单机&手游',
    class_url: '2135&1&1732&2336',
    headers: {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    },
    timeout: 8000,
    limit: 120,
    searchable: 0,
    quickSearch: 0,
    filterable: 0,
    play_parse: false,
    一级: `js:
        let d = [];
        let jo = JSON.parse(request(input));
        let list = (jo && jo.data && jo.data.datas) || [];
        list.forEach(function(it){
            d.push({
                url: String(it.profileRoom),
                title: it.introduction || it.nick,
                img: it.screenshot || '',
                desc: '👁' + (it.totalCount || '') + '  🆙' + (it.nick || '')
            });
        });
        setResult(d);
    `,
    二级: `js:
        let rid = ('' + input).replace(/[^0-9]/g, '');
        let jo = JSON.parse(request('https://mp.huya.com/cache.php?m=Live&do=profileRoom&roomid=' + rid));
        let st = (jo && jo.data && jo.data.stream) || {};
        let ml = (st.hls && st.hls.multiLine) || [];
        if (!ml.length && st.flv && st.flv.multiLine) { ml = st.flv.multiLine; }
        let lines = [];
        for (let i = 0; i < ml.length; i++) { lines.push('线路' + (i + 1) + '$' + ml[i].url); }
        let name = (jo && jo.data && jo.data.liveData && jo.data.liveData.introduction) || ('虎牙直播-' + rid);
        VOD = {
            vod_id: rid,
            vod_name: name,
            vod_play_from: '虎牙直播',
            vod_play_url: lines.join('#')
        };
    `
}
