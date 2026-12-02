/*
 * 360资源（360zy.com）—— 苹果CMS JSON 接口，用 drpy 包一层
 * 为什么不用 type:1 直连：该站 51 个分类里「电影/连续剧/综艺/动漫/体育/篮球」等一级分类
 * 实测 total=0（空壳），type:1 又会把全部 51 个分类铺出来，真机点进去大片空白。
 * 这里只保留实测有内容的分类。
 *
 * 接口（实测 2026-12-02）：
 *   分类：?ac=detail&t={type_id}&pg={page}
 *   详情：?ac=detail&ids={vod_id}
 *   搜索：?ac=detail&wd={关键词}&pg=1   （中文需 encodeURIComponent）
 *   播放：m3u8 直链，首集实测 200
 * 写法约定：只出现一次规则声明；规则前无顶层语句；钩子变量 v 前缀；单条只给一个地址。
 */
var rule = {
    title: 'maoTV平台源',
    host: 'https://www.360zy.com',
    homeUrl: 'https://www.360zy.com/api.php/provide/vod/?ac=detail&t=11&pg=1',
    /* 首页推荐：复用一级，进入源就能看到内容 */
    推荐: '*',
    url: 'https://www.360zy.com/api.php/provide/vod/?ac=detail&t=fyclass&pg=fypage',
    detailUrl: 'https://www.360zy.com/api.php/provide/vod/?ac=detail&ids=fyid',
    searchUrl: 'https://www.360zy.com/api.php/provide/vod/?ac=detail&wd=**&pg=1',
    headers: { 'User-Agent': 'Mozilla/5.0 (Linux; Android 11) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36' },
    timeout: 25000,
    /* 只保留实测 total>0 的分类（空的：电影/连续剧/综艺/动漫/体育/篮球…） */
    class_name: '动作片&喜剧片&爱情片&科幻片&剧情片&悬疑片&国产剧&欧美剧&韩国剧&大陆综艺&日韩综艺&国产动漫&日韩动漫&爽文短剧',
    class_url: '6&7&8&9&11&24&13&16&15&34&36&38&40&46',
    searchable: 1,
    quickSearch: 1,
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
        } catch (e) { log('360一级错误:' + e.message); }
        setResult(vd);
    `,
    二级: `js:
        try {
            var vjo = JSON.parse(request(input));
            var v = ((vjo.list) || [])[0];
            if (v) {
                /* 采集站可能给多条线路（$$$ 分隔），只取第一条 */
                var vfroms = String(v.vod_play_from || '').split('$$$');
                var vurls = String(v.vod_play_url || '').split('$$$');
                VOD = {
                    vod_id: v.vod_id,
                    vod_name: v.vod_name,
                    vod_pic: v.vod_pic,
                    vod_year: v.vod_year,
                    vod_area: v.vod_area,
                    vod_content: v.vod_content || v.vod_blurb || '',
                    vod_play_from: vfroms[0] || '360资源',
                    vod_play_url: vurls[0] || ''
                };
            }
        } catch (e) { log('360二级错误:' + e.message); }
    `,
    搜索: `js:
        var vd = [];
        try {
            var vkw = '';
            try { vkw = String(KEY || ''); } catch (e) { vkw = ''; }
            if (!vkw) vkw = String(input).replace(/^.*wd=/, '').replace(/&.*$/, '');
            try { vkw = decodeURIComponent(vkw); } catch (e) {}
            var vjo = JSON.parse(request('https://www.360zy.com/api.php/provide/vod/?ac=detail&wd=' + encodeURIComponent(vkw) + '&pg=1'));
            (((vjo.list) || [])).forEach(function (x) {
                vd.push({
                    url: String(x.vod_id),
                    title: x.vod_name || '',
                    img: x.vod_pic || '',
                    desc: (x.vod_remarks || '') + (x.vod_year ? (' ' + x.vod_year) : '')
                });
            });
        } catch (e) { log('360搜索错误:' + e.message); }
        setResult(vd);
    `
}
