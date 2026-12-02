/*
 * 🔐 B站登录中心（drpy2）—— 手机扫码登录 / 粘贴 Cookie / 检查 / 清除
 *
 * 为什么这么设计：电视端 drpy 源没有浏览器控件，不能显示网页登录页。
 * 但 B站 有「扫码登录」接口，于是本源把二维码当成一张海报图显示出来：
 *   1) 进 📱扫码登录 → 生成二维码（180 秒有效）→ 手机 B站 App 扫一扫并确认
 *   2) 扫完再进一次 📱扫码登录（或进 ✅我已扫码）→ 源会去轮询结果
 *   3) 成功即把 SESSDATA / bili_jct / DedeUserID 写入本机，B站点播源下次自动补 buvid3 指纹
 * 同时保留手动粘贴入口（🔑粘贴Cookie），扫码不畅可退回。
 *
 * 写法约定（真机引擎兼容，勿改）：
 *   1) 全文只出现一次规则声明，注释里绝不写那四个字；
 *   2) 不在规则声明之前放任何顶层语句，不依赖 globalThis；
 *   3) 钩子内变量一律 v 前缀；搜索钩子用引擎注入的 KEY（= 搜索框原文）；
 *   4) 列表/播放地址都在一级或搜索里直接返回，二级设为 '*'。
 */
var rule = {
    title: 'maoTV平台源',
    host: 'https://www.bilibili.com',
    homeUrl: 'https://www.bilibili.com',
    url: 'https://www.bilibili.com/fyclass',
    detailUrl: 'https://www.bilibili.com/fyid',
    searchUrl: 'https://www.bilibili.com/?kw=**',
    headers: { 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36' },
    timeout: 10000,
    class_name: '📱扫码登录&✅我已扫码&🔑粘贴Cookie&👀检查登录&🗑清除Cookie',
    class_url: 'qr&check&set&show&clear',
    searchable: 1,
    quickSearch: 1,
    changeable: 0,
    filterable: 0,
    play_parse: false,

    推荐: `js:
        setResult([
            { title: '① 进 📱扫码登录，用手机 B站 App 扫屏幕上的二维码', img: '', desc: '二维码 180 秒有效，扫完在手机上点确认', url: '#' },
            { title: '② 扫完再进一次 📱扫码登录 自动完成，会显示你的昵称', img: '', desc: '也可进 ✅我已扫码 查询', url: '#' },
            { title: '③ 不想扫码可退回 🔑粘贴Cookie 手动贴 SESSDATA', img: '', desc: '两种方式任选', url: '#' }
        ]);
    `,

    一级: `js:
        var vd = [];
        var vpg = 1;
        try { vpg = parseInt(MY_PAGE, 10) || 1; } catch (e) { vpg = 1; }
        if (vpg > 1) { setResult([]); } else {
        var vua = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36';
        var vtid = String(input).replace(/^.*bilibili\\.com\\//, '');
        function vGet(vk) { try { var v = getItem(vk, ''); return (v === undefined || v === null) ? '' : String(v); } catch (e) { return ''; } }
        function vMask(vs) { if (!vs) return ''; if (vs.length <= 20) return vs; return vs.slice(0, 10) + '****' + vs.slice(-6); }
        var vck = vGet('bili_cookie');

        if (vtid.indexOf('qr') === 0) {
            try {
                var vg = JSON.parse(request('https://passport.bilibili.com/x/passport-login/web/qrcode/generate',
                    { headers: { 'User-Agent': vua, 'Referer': 'https://www.bilibili.com/' } }));
                var vgd = (vg && vg.data) || {};
                if (vgd.qrcode_key && vgd.url) {
                    try { setItem('bili_qrkey', String(vgd.qrcode_key)); } catch (e) {}
                    var venc = encodeURIComponent(vgd.url);
                    /* 卡片底部有标题遮罩，所以二维码要「缩小 + 下方留白」，避免扫不全：
                       先在 600x600 里留 50px 静区，再由 weserv 撑成 600x800 竖版画布 */
                    /* margin=30 + ecc=L：静区够用、纠错降一级让格子变少变粗，电视上更好扫 */
                    var vplain = 'https://api.qrserver.com/v1/create-qr-code/?size=600x600&margin=30&ecc=L&data=' + venc;
                    var vplainEnc = encodeURIComponent(vplain);
                    vd.push({
                        title: '👉 用手机 B站 App 扫这张码',
                        img: 'https://images.weserv.nl/?url=' + vplainEnc + '&w=600&h=800&fit=contain&cbg=white',
                        desc: '扫完在手机上点「确认登录」，然后退回本分类再进一次',
                        url: '#'
                    });
                    /* 备用：不走图片代理，直接方形码（万一上图加载不出来时用） */
                    vd.push({
                        title: '备用二维码（上图显示不出来时用这张）',
                        img: vplain,
                        desc: '两张码内容一样，扫任一张都行',
                        url: '#'
                    });
                } else {
                    vd.push({ title: '二维码生成失败，可改用 🔑粘贴Cookie', img: '', desc: '接口返回异常', url: '#' });
                }
            } catch (e) {
                vd.push({ title: '二维码生成失败：' + e.message, img: '', desc: '可改用 🔑粘贴Cookie', url: '#' });
            }
        } else if (vtid.indexOf('check') === 0) {
            var vkey = vGet('bili_qrkey');
            if (!vkey) {
                vd.push({ title: '还没有二维码，先进 📱扫码登录', img: '', desc: '二维码 180 秒内有效', url: '#' });
            } else {
                try {
                    var vp = JSON.parse(request('https://passport.bilibili.com/x/passport-login/web/qrcode/poll?qrcode_key=' + vkey,
                        { headers: { 'User-Agent': vua, 'Referer': 'https://www.bilibili.com/' } }));
                    var vpd = (vp && vp.data) || {};
                    var vcode = vpd.code;
                    if (vcode === 0) {
                        var vurl = String(vpd.url || '');
                        function vPick(vn) {
                            var vm = vurl.match(new RegExp('[?&]' + vn + '=([^&]+)'));
                            return vm ? vm[1] : '';
                        }
                        var vparts = [];
                        var vnames = ['SESSDATA', 'bili_jct', 'DedeUserID', 'DedeUserID__ckMd5', 'sid'];
                        for (var vi = 0; vi < vnames.length; vi++) {
                            var vv = vPick(vnames[vi]);
                            if (vv) vparts.push(vnames[vi] + '=' + vv);
                        }
                        if (!vparts.length) {
                            vd.push({ title: '扫码成功但没拿到 Cookie', img: '', desc: '请改用 🔑粘贴Cookie', url: '#' });
                        } else {
                            var vnewck = vparts.join('; ');
                            try { setItem('bili_cookie', vnewck); } catch (e) {}
                            try { clearItem('bili_qrkey'); } catch (e) {}
                            try { clearItem('bili_buvid'); } catch (e) {}
                            var vname = '';
                            try {
                                var vnj = JSON.parse(request('https://api.bilibili.com/x/web-interface/nav',
                                    { headers: { 'User-Agent': vua, 'Referer': 'https://www.bilibili.com/', 'Cookie': vnewck } }));
                                if (vnj && vnj.code === 0 && vnj.data && vnj.data.isLogin) vname = vnj.data.uname || '';
                            } catch (e) {}
                            vd.push({ title: vname ? ('✅ 登录成功：' + vname) : '✅ Cookie 已保存', img: '', desc: '回 B站点播看线路名', url: '#' });
                        }
                    } else if (vcode === 86090) {
                        vd.push({ title: '已扫码，请在手机上点「确认登录」', img: '', desc: '确认后再进本分类一次', url: '#' });
                    } else if (vcode === 86101) {
                        vd.push({ title: '还没扫码', img: '', desc: '回 📱扫码登录 重新生成二维码', url: '#' });
                    } else if (vcode === 86038) {
                        try { clearItem('bili_qrkey'); } catch (e) {}
                        vd.push({ title: '二维码已过期', img: '', desc: '回 📱扫码登录 重新生成', url: '#' });
                    } else {
                        vd.push({ title: '轮询返回 code=' + vcode, img: '', desc: String(vpd.message || ''), url: '#' });
                    }
                } catch (e) {
                    vd.push({ title: '查询登录状态失败：' + e.message, img: '', desc: '可稍后重试', url: '#' });
                }
            }
        } else if (vtid.indexOf('set') === 0) {
            vd.push({ title: '👉 在搜索里粘一次 Cookie，回车即保存', img: '', desc: '整串，或只粘 SESSDATA 那一段', url: '#' });
            vd.push({ title: '更省事的办法：进 📱扫码登录 用手机扫', img: '', desc: '不用打字', url: '#' });
            if (vck) vd.push({ title: '当前已保存：' + vMask(vck), img: '', desc: '再粘一次会覆盖', url: '#' });
        } else if (vtid.indexOf('show') === 0) {
            if (!vck) {
                vd.push({ title: '尚未登录', img: '', desc: '去 📱扫码登录 或 🔑粘贴Cookie', url: '#' });
            } else {
                var vmsg = 'Cookie 无效或已过期', vuname = '';
                try {
                    var vjo = JSON.parse(request('https://api.bilibili.com/x/web-interface/nav',
                        { headers: { 'User-Agent': vua, 'Referer': 'https://www.bilibili.com/', 'Cookie': vck } }));
                    if (vjo && vjo.code === 0 && vjo.data && vjo.data.isLogin) {
                        vuname = vjo.data.uname || '';
                        vmsg = '已登录：' + vuname;
                    } else if (vjo && vjo.code === -101) {
                        vmsg = 'Cookie 已失效，请重新扫码或粘贴';
                    }
                } catch (e) { vmsg = '校验失败：' + e.message; }
                vd.push({ title: vmsg, img: '', desc: '本地保存：' + vMask(vck), url: '#' });
                if (vuname) vd.push({ title: '账号状态正常', img: '', desc: '若画质仍 720P，是 B站 单文件 mp4 的限制', url: '#' });
            }
        } else if (vtid.indexOf('clear') === 0) {
            try { clearItem('bili_cookie'); } catch (e) {}
            try { clearItem('bili_buvid'); } catch (e) {}
            try { clearItem('bili_qrkey'); } catch (e) {}
            vd.push({ title: '✅ 已清除 B站 登录信息', img: '', desc: '已回到免登录 720P', url: '#' });
        }
        setResult(vd);
        }
    `,

    搜索: `js:
        var vd = [];
        var vkey = '';
        var vFromInput = false;
        try { vkey = String(KEY || ''); } catch (e) { vkey = ''; }
        if (!vkey) { vkey = String(input).replace(/^.*kw=/, '').replace(/&.*$/, ''); vFromInput = true; }
        if (vFromInput) { try { vkey = decodeURIComponent(vkey); } catch (e) {} }
        vkey = vkey.trim();
        var vua = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36';
        if (!vkey) {
            vd.push({ title: '没收到内容：把 Cookie 粘到搜索框再回车', img: '', desc: '或直接去 📱扫码登录', url: '#' });
        } else if (vkey === '__clear__' || vkey === '清除') {
            try { clearItem('bili_cookie'); } catch (e) {}
            vd.push({ title: '✅ 已清除 B站 登录信息', img: '', desc: '已回到免登录 720P', url: '#' });
        } else {
            var vck = vkey;
            if (vck.indexOf('=') < 0) vck = 'SESSDATA=' + vck;
            else if (vck.indexOf('SESSDATA=') < 0) vck = 'SESSDATA=' + vck.replace(/^SESSDATA\\s*=?\\s*/, '');
            var vShort = false, vLen = vck.length;
            if (vLen < 60) { vShort = true; }
            var vname = '', vcode = '?';
            if (!vShort) {
                try {
                    var vjo = JSON.parse(request('https://api.bilibili.com/x/web-interface/nav',
                        { headers: { 'User-Agent': vua, 'Referer': 'https://www.bilibili.com/', 'Cookie': vck } }));
                    vcode = vjo ? vjo.code : '?';
                    if (vjo && vjo.code === 0 && vjo.data && vjo.data.isLogin) vname = vjo.data.uname || '已登录';
                } catch (e) { vcode = 'ERR'; }
            }
            if (vShort) {
                vd.push({ title: '⚠ 内容只有 ' + vLen + ' 字，疑似被截断', img: '', desc: '建议直接去 📱扫码登录', url: '#' });
            } else if (vname) {
                try { setItem('bili_cookie', vck); } catch (e) {}
                try { clearItem('bili_buvid'); } catch (e) {}
                vd.push({ title: '✅ 保存成功，已登录：' + vname, img: '', desc: '回 B站点播看线路名', url: '#' });
            } else if (vcode === -101) {
                vd.push({ title: '⚠ 这段 Cookie 未登录', img: '', desc: '建议改用 📱扫码登录', url: '#' });
            } else {
                vd.push({ title: '⚠ 校验失败，未保存（code=' + vcode + '）', img: '', desc: '可改用 📱扫码登录', url: '#' });
            }
        }
        setResult(vd);
    `,

    二级: '*'
}
