/*
 * 🔐 B站 Cookie 设置（drpy2）
 *
 * 电视端没有弹窗登录，只能在 App 的搜索里输入一次。为了少打字，本源接受三种输入：
 *   ① 整串 Cookie（buvid3=...; SESSDATA=...; bili_jct=...）
 *   ② 只贴 SESSDATA=xxxx 这一段
 *   ③ 只贴 SESSDATA 的值（32 位左右、不含等号）
 * 保存前会调 B站 nav 接口真实校验：能拿到用户名才算登录成功，否则明确告诉你「无效/过期」。
 *
 * Cookie 获取：浏览器登录 bilibili.com → F12 → Network → 任一请求 → Request Headers → Cookie
 *
 * 写法约定（真机引擎兼容，勿改）：
 *   1) 全文只出现一次规则声明，注释里绝不写那四个字；
 *   2) 不在规则声明之前放任何顶层语句，不依赖 globalThis；
 *   3) 钩子内变量一律 v 前缀；搜索钩子用引擎注入的 KEY（= 搜索框原文）；
 *   4) 播放地址与列表都在一级/搜索里直接返回，二级设为 '*'。
 */
var rule = {
    title: 'maoTV平台源',
    host: 'https://www.bilibili.com',
    homeUrl: 'https://www.bilibili.com',
    url: 'https://www.bilibili.com/fyclass',
    detailUrl: 'https://www.bilibili.com/fyid',
    searchUrl: 'https://www.bilibili.com/?kw=**',
    headers: { 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36' },
    timeout: 8000,
    class_name: '📖使用说明&🔑粘贴Cookie&👀检查登录&🗑清除Cookie',
    class_url: 'help&set&show&clear',
    searchable: 1,
    quickSearch: 1,
    changeable: 0,
    filterable: 0,
    play_parse: false,

    /* 推荐：三步，尽量短 */
    推荐: `js:
        setResult([
            { title: '① 进 🔑粘贴Cookie，用搜索框粘一次（整串或只粘 SESSDATA 都行）', img: '', desc: '保存后立刻校验，能显示用户名才算成功', url: '#' },
            { title: '② 回 B站点播，线路名从 720P 变 1080P', img: '', desc: '不配置也能看，只是锁 720P', url: '#' },
            { title: '③ 想确认是否生效：进 👀检查登录', img: '', desc: '会直接调 B站接口告诉你用户名', url: '#' }
        ]);
    `,

    /* 一级：四个分类各自的提示页 */
    一级: `js:
        var vd = [];
        var vpg = 1;
        try { vpg = parseInt(MY_PAGE, 10) || 1; } catch (e) { vpg = 1; }
        if (vpg > 1) { setResult([]); } else {
        var vtid = String(input).replace(/^.*bilibili\\.com\\//, '');
        var vck = '';
        try { vck = String(getItem('bili_cookie', '') || ''); } catch (e) { vck = ''; }
        var vua = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36';
        function vMask(vs) {
            if (!vs) return '';
            if (vs.length <= 20) return vs;
            return vs.slice(0, 10) + '****' + vs.slice(-6);
        }
        if (vtid.indexOf('set') === 0) {
            vd.push({ title: '👉 在搜索里粘一次，回车即保存', img: '', desc: '整串Cookie，或只粘 SESSDATA=xxx 这一小段', url: '#' });
            vd.push({ title: 'SESSDATA 在哪：浏览器登录 bilibili.com → F12 → Network → 任一请求', img: '', desc: 'Request Headers 里 Cookie 那一行，找 SESSDATA=', url: '#' });
            vd.push({ title: '保存时会自动校验，无效会当场告诉你', img: '', desc: '不用回 B站点播去试', url: '#' });
            if (vck) vd.push({ title: '当前已保存：' + vMask(vck), img: '', desc: '再粘一次会覆盖', url: '#' });
        } else if (vtid.indexOf('show') === 0) {
            if (!vck) {
                vd.push({ title: '尚未保存 Cookie', img: '', desc: '去 🔑粘贴Cookie 分类', url: '#' });
            } else {
                var vmsg = 'Cookie 无效或已过期', vname = '';
                try {
                    var vjo = JSON.parse(request('https://api.bilibili.com/x/web-interface/nav',
                        { headers: { 'User-Agent': vua, 'Referer': 'https://www.bilibili.com/', 'Cookie': vck } }));
                    if (vjo && vjo.code === 0 && vjo.data && vjo.data.isLogin) {
                        vname = vjo.data.uname || '';
                        vmsg = '已登录：' + vname;
                    } else if (vjo && vjo.code === -101) {
                        vmsg = 'Cookie 已失效（未登录），请重新粘贴';
                    } else {
                        vmsg = 'Cookie 无效（code=' + (vjo ? vjo.code : '?') + '）';
                    }
                } catch (e) { vmsg = '校验请求失败：' + e.message; }
                vd.push({ title: vmsg, img: '', desc: '本地保存：' + vMask(vck), url: '#' });
                if (vname) vd.push({ title: '✅ 1080P 已解锁', img: '', desc: '回 B站点播，线路名应显示 1080P', url: '#' });
            }
        } else if (vtid.indexOf('clear') === 0) {
            try { clearItem('bili_cookie'); } catch (e) {}
            vd.push({ title: '✅ 已清除 B站 Cookie', img: '', desc: '已回到免登录 720P', url: '#' });
        } else {
            vd.push({ title: '① 电视端没有登录框，只能在搜索里粘一次 Cookie', img: '', desc: '粘完自动保存并校验', url: '#' });
            vd.push({ title: '② 只粘 SESSDATA 那一段也认，不必整串', img: '', desc: '形如 SESSDATA=xxxxxxxx', url: '#' });
            vd.push({ title: '③ 成功标志：👀检查登录 里出现你的B站用户名', img: '', desc: '失败会写明「无效/已过期」', url: '#' });
            vd.push({ title: '④ 不配置也能看：免登录 720P', img: '', desc: '1080P 必须登录', url: '#' });
        }
        setResult(vd);
        }
    `,

    /* 搜索：把搜索内容当 Cookie 存（支持整串 / SESSDATA=xxx / 只贴值） */
    搜索: `js:
        var vd = [];
        var vkey = '';
        var vFromInput = false;
        try { vkey = String(KEY || ''); } catch (e) { vkey = ''; }
        if (!vkey) { vkey = String(input).replace(/^.*kw=/, '').replace(/&.*$/, ''); vFromInput = true; }
        /* 关键：SESSDATA 本身含 %2C 这类转义，直接从搜索框拿到时绝不能 decode，否则 Cookie 被改坏 */
        if (vFromInput) { try { vkey = decodeURIComponent(vkey); } catch (e) {} }
        vkey = vkey.trim();
        var vua = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36';
        if (!vkey) {
            vd.push({ title: '没收到内容：把 Cookie 粘到搜索框再回车', img: '', desc: '整串或 SESSDATA 片段都行', url: '#' });
        } else if (vkey === '__clear__' || vkey === '清除') {
            try { clearItem('bili_cookie'); } catch (e) {}
            vd.push({ title: '✅ 已清除 B站 Cookie', img: '', desc: '已回到免登录 720P', url: '#' });
        } else {
            /* 归一化：整串 / 带 KEY= / 只贴值 三种都转成合法 Cookie */
            var vck = vkey;
            if (vck.indexOf('=') < 0) {
                vck = 'SESSDATA=' + vck;
            } else if (vck.indexOf('SESSDATA=') < 0) {
                vck = 'SESSDATA=' + vck.replace(/^SESSDATA\\s*=?\\s*/, '');
            }
            var vname = '', vcode = '?';
            var vShort = false, vLen = vck.length;
            if (vLen < 60) { vShort = true; vck = ''; }
            if (vck) {
            function vTry(vcandidate) {
                try {
                    var vjo = JSON.parse(request('https://api.bilibili.com/x/web-interface/nav',
                        { headers: { 'User-Agent': vua, 'Referer': 'https://www.bilibili.com/', 'Cookie': vcandidate } }));
                    vcode = vjo ? vjo.code : '?';
                    if (vjo && vjo.code === 0 && vjo.data && vjo.data.isLogin) { vname = vjo.data.uname || '已登录'; return vcandidate; }
                } catch (e) { vcode = 'ERR'; }
                return '';
            }
            var vok = vTry(vck);
            if (!vok && vck.indexOf('%') >= 0) {
                /* 少数 App 会把输入二次编码，解码后再验一次 */
                try { var vck2 = 'SESSDATA=' + vck.replace(/^SESSDATA=/, ''); } catch (e) { var vck2 = vck; }
                try { vck2 = decodeURIComponent(vck2); } catch (e) {}
                vok = vTry(vck2);
                if (vok) vck = vck2;
            }
            if (vok) vck = vok;
            }
            if (vShort) {
                vd.push({ title: '⚠ 内容只有 ' + vLen + ' 字，疑似被截断', img: '', desc: 'SESSDATA 一般 100 字以上，请重新完整复制', url: '#' });
            } else if (vname) {
                try { setItem('bili_cookie', vck); } catch (e) {}
                vd.push({ title: '✅ 保存成功，已登录：' + vname, img: '', desc: '回 B站点播，线路名应显示 1080P', url: '#' });
                vd.push({ title: '如仍显示 720P，进 👀检查登录 再核对一次', img: '', desc: '保存长度 ' + vck.length + ' 字', url: '#' });
            } else if (vcode === -101) {
                vd.push({ title: '⚠ 这段 Cookie 未登录（B站返回未登录）', img: '', desc: '请确认复制的是登录后的 Cookie，且含 SESSDATA', url: '#' });
                vd.push({ title: '收到内容前 40 字：' + vck.slice(0, 40), img: '', desc: '若明显被截断，请重新复制', url: '#' });
            } else {
                vd.push({ title: '⚠ 校验失败，未保存（code=' + vcode + '）', img: '', desc: '可稍后重试，或先确认 Cookie 是否完整', url: '#' });
            }
        }
        setResult(vd);
    `,

    二级: '*'
}
