/*
 * 🔐 B站 Cookie 设置（drpy2）—— 电视端可用的一键保存源
 *
 * 为什么需要它：FongMi / TVBox / 影视仓 的 drpy 源没有网页登录框，也没有通用的「环境变量编辑」页面，
 * 唯一能输入文字的地方就是搜索框。所以本源把搜索框当成输入框：
 *   1) 进入 🔑粘贴Cookie → 按提示在搜索框粘贴整串 Cookie → 搜索 → 保存成功
 *   2) B站点播源从 getItem('bili_cookie') 读取，配一次即永久生效
 *   3) 不配置也能用（免登录 720P），Cookie 只用于解锁 1080P 及以上
 *
 * Cookie 获取：手机/电脑浏览器登录 bilibili.com → F12 → Network → 任一请求 →
 *   Request Headers 里的 Cookie 整串复制（必须包含 SESSDATA）
 *
 * 写法约定（真机引擎兼容，勿改）：
 *   1) 全文只出现一次规则声明，注释里绝不写那四个字（引擎 replace 只替换第一处，命中注释会导致整源空白）；
 *   2) 不在规则声明之前放任何顶层语句，不依赖 globalThis；
 *   3) 钩子内变量一律 v 前缀；搜索钩子可直接用引擎注入的 KEY（= 搜索框原文）；
 *   4) 二级设为 '*'，全部内容在一级/搜索里直接返回。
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
    class_name: '📖使用说明&🔑粘贴Cookie&👀当前Cookie&🗑清除Cookie',
    class_url: 'help&set&show&clear',
    searchable: 1,
    quickSearch: 1,
    changeable: 0,
    filterable: 0,
    play_parse: false,

    /* 推荐：三步说明 */
    推荐: `js:
        setResult([
            { title: '第一步：点 🔑粘贴Cookie 分类', img: '', desc: '进去后按提示在搜索框粘贴整串Cookie', url: '#' },
            { title: '第二步：搜索一下即保存', img: '', desc: '保存后回 B站点播源直接生效，无需重启', url: '#' },
            { title: 'Cookie 从哪来：浏览器登录 bilibili.com → F12 → Network → 任一请求 → Cookie', img: '', desc: '必须包含 SESSDATA 这一段', url: '#' },
            { title: '不配置也能看：B站点播免登录可搜索+720P', img: '', desc: 'Cookie 只用于解锁 1080P 及以上', url: '#' }
        ]);
    `,

    /* 一级：按分类返回提示条目（分类 id 在 class_url 里） */
    一级: `js:
        var vd = [];
        var vpg = 1;
        try { vpg = parseInt(MY_PAGE, 10) || 1; } catch (e) { vpg = 1; }
        if (vpg > 1) { setResult([]); } else {
        var vtid = String(input).replace(/^.*bilibili\\.com\\//, '');
        var vck = '';
        try { vck = String(getItem('bili_cookie', '') || ''); } catch (e) { vck = ''; }
        function vMask(vs) {
            if (!vs) return '';
            if (vs.length <= 18) return vs;
            return vs.slice(0, 8) + '****' + vs.slice(-6);
        }
        if (vtid.indexOf('set') === 0) {
            vd.push({ title: '👉 请用搜索框粘贴整串Cookie，然后按搜索', img: '', desc: '遥控器：菜单键→搜索，粘贴后再确认', url: '#' });
            vd.push({ title: 'Cookie 必须含 SESSDATA，否则仍是免登录 720P', img: '', desc: '整串形如 buvid3=...; SESSDATA=...; bili_jct=...', url: '#' });
            if (vck) vd.push({ title: '当前已保存：' + vMask(vck), img: '', desc: '重新粘贴会覆盖旧值', url: '#' });
        } else if (vtid.indexOf('show') === 0) {
            if (vck) {
                vd.push({ title: '已保存 Cookie：' + vMask(vck), img: '', desc: /SESSDATA=/.test(vck) ? '含 SESSDATA，可解锁 1080P' : '不含 SESSDATA，仅免登录 720P', url: '#' });
            } else {
                vd.push({ title: '尚未保存 Cookie', img: '', desc: '去 🔑粘贴Cookie 分类按提示操作', url: '#' });
            }
        } else if (vtid.indexOf('clear') === 0) {
            try { clearItem('bili_cookie'); } catch (e) {}
            vd.push({ title: '✅ 已清除 B站 Cookie', img: '', desc: '已回到免登录 720P', url: '#' });
        } else {
            vd.push({ title: '① 点 🔑粘贴Cookie 分类', img: '', desc: '电视端没法弹窗登录，只能用搜索框粘贴一次', url: '#' });
            vd.push({ title: '② 浏览器登录 bilibili.com → F12 → Network → 任一请求 → Cookie', img: '', desc: '整串复制，必须含 SESSDATA', url: '#' });
            vd.push({ title: '③ 回 B站点播源即可，线路名会显示 1080P', img: '', desc: '不配置则固定 720P', url: '#' });
            vd.push({ title: '④ 👀当前Cookie 可查看 / 🗑清除Cookie 可还原', img: '', desc: '支持随时改', url: '#' });
        }
        setResult(vd);
        }
    `,

    /* 搜索：把搜索框内容当作 Cookie 存起来（KEY 是引擎注入的搜索框原文） */
    搜索: `js:
        var vd = [];
        var vkey = '';
        try { vkey = String(KEY || ''); } catch (e) { vkey = ''; }
        if (!vkey) vkey = String(input).replace(/^.*kw=/, '').replace(/&.*$/, '');
        try { vkey = decodeURIComponent(vkey); } catch (e) {}
        vkey = vkey.trim();
        if (!vkey) {
            vd.push({ title: '没收到内容：请把整串Cookie粘贴到搜索框再搜索', img: '', desc: '例：buvid3=xxx; SESSDATA=xxx; bili_jct=xxx', url: '#' });
        } else if (vkey === '__clear__' || vkey === '清除') {
            try { clearItem('bili_cookie'); } catch (e) {}
            vd.push({ title: '✅ 已清除 B站 Cookie', img: '', desc: '已回到免登录 720P', url: '#' });
        } else if (!/SESSDATA=/.test(vkey)) {
            vd.push({ title: '⚠ 保存失败：这段内容里没有 SESSDATA', img: '', desc: '请复制完整 Cookie（登录后才有 SESSDATA）', url: '#' });
            vd.push({ title: '收到内容前 60 字：' + vkey.slice(0, 60), img: '', desc: '确认粘贴是否被截断', url: '#' });
        } else {
            try { setItem('bili_cookie', vkey); } catch (e) {}
            var vSave = '';
            try { vSave = String(getItem('bili_cookie', '') || ''); } catch (e) { vSave = ''; }
            if (/SESSDATA=/.test(vSave)) {
                vd.push({ title: '✅ 保存成功，长度 ' + vSave.length + ' 字', img: '', desc: '回 B站点播源，线路名应显示 1080P', url: '#' });
            } else {
                vd.push({ title: '⚠ 写入后读回为空，本机可能不允许持久化', img: '', desc: '可改用免登录 720P，或换 App 再试', url: '#' });
            }
        }
        setResult(vd);
    `,

    二级: '*'
}
