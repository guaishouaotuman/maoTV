/*
 * 快车资源（kuaichezy.com）—— 苹果CMS JSON 接口，用 drpy 包一层
 * 为什么不用 type:1 直连：type:1 的分类完全由接口 ac=list 的 class 决定，
 * 而该站 59 个分类里「电影/电视剧/综艺/动漫」等一级分类实测 total=0（空壳），
 * 真机点进去就是空白。这里改成 drpy 后可以自己挑分类，只留实测有内容的。
 *
 * 接口（实测 2026-12-02）：
 *   分类：?ac=detail&t={type_id}&pg={page}   → list[]，total
 *   详情：?ac=detail&ids={vod_id}            → list[0].vod_play_from / vod_play_url
 *   播放：m3u8 直链，200 可拉（vod_play_url 本身就是 名称$地址#名称$地址 格式）
 *   搜索：该站返回「暂不支持搜索」→ searchable 置 0
 * 写法约定：只出现一次规则声明；规则前无顶层语句；钩子变量 v 前缀；单条只给一个地址。
 */
var rule = {
    title: 'maoTV平台源',
    host: 'https://www.kuaichezy.com',
    homeUrl: 'https://www.kuaichezy.com/api.php/provide/vod/?ac=detail&t=11&pg=1',
    /* 首页推荐：复用一级，进入源就能看到内容 */
    推荐: '*',
    url: 'https://www.kuaichezy.com/api.php/provide/vod/?ac=detail&t=fyclass&pg=fypage',
    detailUrl: 'https://www.kuaichezy.com/api.php/provide/vod/?ac=detail&ids=fyid',
    headers: { 'User-Agent': 'Mozilla/5.0 (Linux; Android 11) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36' },
    timeout: 25000,
    /* 只保留实测 total>0 的分类（空的：电影/电视剧/综艺/动漫/科幻片/恐怖片/日剧/港剧/台剧/纪录片…） */
    class_name: '动作片&喜剧片&爱情片&剧情片&4K电影&战争片&国产剧&欧美剧&韩剧&泰剧&日韩综艺&国产动漫&日韩动漫&反转爽剧',
    class_url: '6&7&8&11&62&12&13&14&15&19&26&29&30&65',
    searchable: 0,
    quickSearch: 0,
    changeable: 0,
    filterable: 0,
    play_parse: false,
    一级: `js:
        var vd = [];
        try {
            var vjo = JSON.parse(request(input));
            (((vjo.list) || [])).forEach(function (x) {
                vd.push({
                    url: String(x.vod_id),
                    title: x.vod_name || '',
                    img: x.vod_pic || '',
                    desc: (x.vod_remarks || '') + (x.vod_year ? (' ' + x.vod_year) : '')
                });
            });
        } catch (e) { log('快车一级错误:' + e.message); }
        setResult(vd);
    `,
    二级: `js:
        try {
            var vjo = JSON.parse(request(input));
            var v = ((vjo.list) || [])[0];
            if (v) {
                var vfroms = String(v.vod_play_from || '').split('$$$');
                var vurls = String(v.vod_play_url || '').split('$$$');
                /* 多线路兜底：前三条里挑第一个 m3u8 真能拉起来的，全不行就用第一条 */
                var vpick = 0;
                for (var vi = 0; vi < vurls.length && vi < 3; vi++) {
                    var vfirst = String(vurls[vi] || '').split('#')[0].split('$').pop();
                    if (!vfirst) continue;
                    if (vfirst.indexOf('.m3u8') < 0) { vpick = vi; break; }
                    try {
                        var vtxt = request(vfirst);
                        if (vtxt && vtxt.indexOf('#EXTM3U') === 0) { vpick = vi; break; }
                    } catch (e2) { }
                }
                VOD = {
                    vod_id: v.vod_id,
                    vod_name: v.vod_name,
                    vod_pic: v.vod_pic,
                    vod_year: v.vod_year,
                    vod_area: v.vod_area,
                    vod_content: v.vod_content || v.vod_blurb || '',
                    vod_play_from: vfroms[vpick] || '快车资源',
                    vod_play_url: vurls[vpick] || ''
                };
            }
        } catch (e) { log('快车二级错误:' + e.message); }
    `
}
