var rule = {
    title: '巨量资源',
    host: 'https://api.juliang.live',
    homeUrl: '/api/provide/vod/?ac=videolist&pg=1',
    url: '/api/provide/vod/?ac=videolist&t=fyclass&pg=fypage',
    searchUrl: '/api/provide/vod/?ac=detail&wd=**&pg=fypage',
    detailUrl: '/api/provide/vod/?ac=detail&ids=fyid',
    headers: {
        'User-Agent': 'Mozilla/5.0 (Linux; Android 9) AppleWebKit/537.36 Mobile Safari/537.36'
    },
    timeout: 12000,
    class_name: '电影&电视剧&动漫&综艺&短剧&体育赛事&AI制作&动作片&喜剧片&爱情片&科幻片&恐怖片&剧情片&悬疑片&惊悚片&犯罪片&奇幻片&冒险片&战争片&历史片&灾难片&纪录片&动画片&家庭片&音乐片&西部片&电视电影&伦理片&影视解说&预告片&其他电影&写真热舞&4K电影&内地剧&香港剧&台湾剧&韩剧&日剧&欧美剧&东南亚剧&其他剧集&纪录剧集&中国动漫&日本动漫&欧美动漫&韩国动漫&少儿动漫&动画电影&漫剧&其他动漫&大陆综艺&香港综艺&台湾综艺&韩国综艺&日本综艺&欧美综艺&演唱会&其他综艺&古装仙侠短剧&年代穿越短剧&脑洞悬疑短剧&现代都市短剧&女频恋爱短剧&反转爽剧&其他短剧&擦边短剧&足球&篮球&台球&其他赛事&网球&AI漫剧',
    class_url: '1&2&3&4&5&6&7&101&102&103&104&105&106&107&108&109&110&111&112&113&114&115&116&117&118&119&120&190&121&122&199&191&192&201&202&203&204&205&206&207&299&208&301&302&303&304&305&306&307&399&401&402&403&404&405&406&407&499&501&502&503&504&505&506&599&590&601&602&603&604&605&701',
    limit: 6,
    play_parse: false,
    double: false,
    推荐: 'js:let q=String.fromCharCode(34);let t=fetch(input,fetch_params);t=t.replace(/("vod_id"\\s*:\\s*)(\\d{15,})/g,function(m,a,b){return a+q+b+q});let d=JSON.parse(t);let l=d.list||[];VODS=l.map(function(v){return {vod_id:v.vod_id,vod_name:v.vod_name,vod_pic:v.vod_pic,vod_remarks:v.vod_remarks,vod_content:v.vod_content}});',
    一级: 'js:let q=String.fromCharCode(34);let t=fetch(input,fetch_params);t=t.replace(/("vod_id"\\s*:\\s*)(\\d{15,})/g,function(m,a,b){return a+q+b+q});let d=JSON.parse(t);let l=d.list||[];VODS=l.map(function(v){return {vod_id:v.vod_id,vod_name:v.vod_name,vod_pic:v.vod_pic,vod_remarks:v.vod_remarks,vod_content:v.vod_content}});',
    搜索: 'js:let q=String.fromCharCode(34);let t=fetch(input,fetch_params);t=t.replace(/("vod_id"\\s*:\\s*)(\\d{15,})/g,function(m,a,b){return a+q+b+q});let d=JSON.parse(t);let l=d.list||[];VODS=l.map(function(v){return {vod_id:v.vod_id,vod_name:v.vod_name,vod_pic:v.vod_pic,vod_remarks:v.vod_remarks,vod_content:v.vod_content}});',
    二级: 'js:let q=String.fromCharCode(34);let t=fetch(input,fetch_params);t=t.replace(/("vod_id"\\s*:\\s*)(\\d{15,})/g,function(m,a,b){return a+q+b+q});let d=JSON.parse(t);let l=d.list||[];let v=(d.list&&d.list[0])?d.list[0]:{};VOD={vod_id:v.vod_id,vod_name:v.vod_name,vod_pic:v.vod_pic,vod_content:v.vod_content,vod_remarks:v.vod_remarks,vod_year:v.vod_year,vod_area:v.vod_area,type_name:v.type_name,vod_actor:v.vod_actor,vod_director:v.vod_director,vod_play_from:v.vod_play_from,vod_play_url:v.vod_play_url};'
}
