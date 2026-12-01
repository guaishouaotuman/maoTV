/*
 * 🔐 Cookie 配置中心（drpy2）—— 在 TVBox / FongMi / 影视仓里给点播源填登录 Cookie
 * 原理：TVBox 上没有网页弹窗登录框，drpy2 源唯一能接收用户输入的地方是「搜索框」。
 *   本源开启 searchable + quickSearch，用户在搜索框粘贴 Cookie（整串），搜索勾子里
 *   setItem 保存到 drpy 全局 KV（key=mao_bili_cookie），B站点播源 blCookie() 读取它。
 * 用法（真机）：
 *   1. 进本源 → 顶部搜索框 → 粘贴 B站完整 Cookie（含 SESSDATA=...），搜索。
 *      格式为 "SESSDATA=xxx; bili_jct=xxx; DedeUserID=xxx"（可直接从浏览器 F12 Network 复制整串）。
 *   2. 返回「✅ 已保存」条目即成功；之后进 B站点播源即为登录态，可看高画质/收藏。
 *   3. 搜索 "__clear__" 清除已保存 Cookie，恢复免登录。
 *   4. 说明： Cookie 只存在电视本地 drpy 存储，不上传；SESSDATA 属个人凭证，请勿外借。
 * 另附「网盘 Cookie」说明： 网盘源（夸克/UC/阿里）在 FongMi/影视仓是通过 App 自带的
 *   「网盘配置/扫码登录」完成的，不在 drpy 源内；本源顶部有分类说明可查。
 */

var CK_UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36';
var CK_KEY = 'mao_bili_cookie';

/* 读取当前已保存 Cookie（打码显示） */
globalThis.ckMasked = function () {
    var ck = '';
    try { ck = String(getItem(CK_KEY, '') || ''); } catch (e) { ck = ''; }
    if (!ck) return '（未设置，当前免登录）';
    var m = ck.match(/SESSDATA=([^;]+)/);
    if (m) return 'SESSDATA=' + m[1].slice(0, 6) + '****' + m[1].slice(-4) + '（已设置）';
    return ck.slice(0, 12) + '****（已设置）';
};

var rule = {
    title: '🔐 Cookie配置中心',
    host: 'https://www.bilibili.com',
    headers: { 'User-Agent': CK_UA },
    timeout: 8000,
    searchable: 1,
    quickSearch: 1,
    changeable: 0,
    filterable: 0,
    play_parse: false,

    /* 推荐页：直接给出操作指引 + 当前状态，item 的 url 用 # 占位（点进去无播放） */
    推荐: `js:
        var s = ckMasked();
        var d = [
            { title: '当前B站Cookie: ' + s, img: '', desc: '下方搜索框粘贴 Cookie 保存', url: '#' },
            { title: '① 保存B站Cookie：搜索框粘贴整串 SESSDATA=xxx; bili_jct=xxx; DedeUserID=xxx', img: '', desc: '保存后进B站点播源即登录态', url: '#' },
            { title: '② 清除Cookie：搜索 __clear__', img: '', desc: '恢复免登录', url: '#' },
            { title: '③ 如何获取Cookie：浏览器登录 bilibili.com → F12 → Network → 任一请求 → Request Headers → Cookie，整串复制', img: '', desc: '只存本地，不上传', url: '#' },
            { title: '④ 网盘登录：夸克/UC/阿里请在App「设置→网盘配置/扫码登录」完成，非本源范围', img: '', desc: 'FongMi/影视仓原生支持', url: '#' }
        ];
        setResult(d);
    `,

    /* 一级：同推荐，保证分类 tab 有内容 */
    一级: `js:
        var s = ckMasked();
        var d = [
            { title: '当前B站Cookie: ' + s, img: '', desc: '搜索框粘贴整串 Cookie 即可保存', url: '#' },
            { title: '清除Cookie → 搜索 __clear__', img: '', desc: '恢复免登录', url: '#' }
        ];
        setResult(d);
    `,

    /* 搜索：关键 —— 用户输入的内容就是 input，写入 KV */
    搜索: `js:
        var kw = String(input || '').split(';')[0].trim();
        var msg = '', ok = false;
        try {
            if (kw === '__clear__' || kw === 'clear' || kw === '清除') {
                setItem(CK_KEY, '');
                msg = '✅ 已清除B站Cookie，恢复免登录'; ok = true;
            } else if (kw && kw.length > 10) {
                /* 用户粘贴的整串 Cookie 在 input 里可能在分号后被截断，用原始 input */
                var raw = String(input || '').trim();
                setItem(CK_KEY, raw);
                msg = '✅ 已保存B站Cookie（' + raw.length + ' 字符），进B站点播源生效'; ok = true;
            } else {
                msg = '⚠ 请粘贴完整 Cookie（SESSDATA=xxx; ...），或输入 __clear__ 清除';
            }
        } catch (e) { msg = '❌ 保存失败: ' + e.message; }
        setResult([{ title: msg, img: '', desc: ok ? '现在可返回B站点播源' : '格式见推荐页说明', url: '#' }]);
    `,

    二级: '*'
};
