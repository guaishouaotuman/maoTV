/*
 * 网飞猫 —— drpy 脚本（TVBox 主流写法）
 * 源：C:/Users/12492/Desktop/网飞猫.txt 解码后的 JSON
 * 写法参考：qist/tvbox 仓库 js/ 目录主流源（南瓜影视.js、555电影[V2].js）
 *   - 生命周期字段用 js: 字符串模板
 *   - 列表用 setResult(d)，d 元素为 {title,img,desc,url}
 *   - 详情用全局 VOD 对象，播放列表用 $$$ 与 # 分隔
 *   - 全局变量用 globalThis 注入
 */

// ============ 全局常量（原样取自源文件 hanshu.js） ============
var WFM_SIGN_KEY = "ksggsr4tp6difdo1c3im8fqd3g";
globalThis.WFM_SIGN_KEY = WFM_SIGN_KEY;
var WFM_DOH = "https://doh.pub/dns-query?name=v.dsmovie2019.tv&type=TXT";
globalThis.WFM_DOH = WFM_DOH;
var WFM_TXT_KEY = "f0c9bb729c939a350b5e56049fd562fc";
globalThis.WFM_TXT_KEY = WFM_TXT_KEY;
var WFM_TXT_IV = "d96b212338ec775c";
globalThis.WFM_TXT_IV = WFM_TXT_IV;
var WFM_BODY_KEY = "ayt5wy5afwmwrpb19k9s3psx3dymyd0n";
globalThis.WFM_BODY_KEY = WFM_BODY_KEY;
var WFM_BODY_IV = "b3t069ijy7pirw0j";
globalThis.WFM_BODY_IV = WFM_BODY_IV;
var WFM_TOKEN = "MzMwNjYwMjF8MTc1MjY0NzYxM3w3NWIwNjgzZmI2YjYxYmE1OThmMDc5YTA1YTIxZjExMDk1NmEyZWNiZjE0NGZlY2I1YzRmODJjODFkMjNjZWVj";
globalThis.WFM_TOKEN = WFM_TOKEN;
var WFM_UA = "com.catxk.n31/3.3.7";
globalThis.WFM_UA = WFM_UA;
var WFM_APPID = "ncat";
globalThis.WFM_APPID = WFM_APPID;
var WFM_DEVICECREATED = "1735660800000";
globalThis.WFM_DEVICECREATED = WFM_DEVICECREATED;
var WFM_DEVICEID = "388410732e2458a1";
globalThis.WFM_DEVICEID = WFM_DEVICEID;
var WFM_ST = "2";
globalThis.WFM_ST = WFM_ST;
var WFM_USERID = "33066021";
globalThis.WFM_USERID = WFM_USERID;
var WFM_CFG = null;
globalThis.WFM_CFG = WFM_CFG;

// ============ 注入全局方法（供 js: 代码块调用） ============
// AES-CBC 解密。mode: "base64" | "hex" | "auto"
// auto 会先按 base64 解，失败再按 hex 解，兼容不同引擎的响应编码。
globalThis.wfmDecrypt = function (str, key, iv, mode) {
    var k = CryptoJS.enc.Utf8.parse(key);
    var v = CryptoJS.enc.Utf8.parse(iv);
    var opt = { mode: CryptoJS.mode.CBC, iv: v, padding: CryptoJS.pad.Pkcs7 };
    var clean = String(str || "").trim();
    function tryDecrypt(fn) {
        try {
            var v_d = fn();
            var t = d.toString(CryptoJS.enc.Utf8);
            // 只接受可读文本：无替换字符且不含控制字符
            if (t && t.indexOf("\ufffd") < 0 && !/[\x00-\x08\x0e-\x1f]/.test(t)) return t;
        } catch (e) { }
        return null;
    }
    var t;
    if (mode === "base64" || mode === "auto") {
        t = tryDecrypt(function () { return CryptoJS.AES.decrypt(clean, k, opt); });
        if (t) return t;
    }
    if (mode === "hex" || mode === "auto") {
        t = tryDecrypt(function () {
            return CryptoJS.AES.decrypt({ ciphertext: CryptoJS.enc.Hex.parse(clean) }, k, opt);
        });
        if (t) return t;
    }
    throw new Error("网飞猫：响应解密失败");
};

globalThis.wfmSign = function (s) {
    return CryptoJS.HmacSHA1(s, WFM_SIGN_KEY).toString(CryptoJS.enc.Hex);
};

globalThis.wfmPick = function (list) {
    for (var i = 0; i < list.length; i++) {
        try {
            if (request(list[i].domain + "/heartbeat.check", { timeout: 5000 })) return list[i].domain;
        } catch (e) { }
    }
    return list[0] ? list[0].domain : "";
};

globalThis.wfmApi = function (url1, cfg) {
    if (!cfg) cfg = wfmInit();
    var path, url;
    if (url1.indexOf("search/") >= 0 || url1.indexOf("cinema/") >= 0) {
        var p1 = "os=android&appId=ncat&userChannel=c200000&userLevel=2";
        path = decodeURIComponent(url1) + p1;
        url = cfg.logic + url1 + p1;
    } else {
        var p2 = "os=android&appId=ncat&userLevel=2";
        path = decodeURIComponent(url1.replace("?", ".capi?")) + p2;
        url = cfg.cache + url1.replace("?", ".capi?") + p2;
    }
    var ts = String(Math.floor(new Date().getTime()));
    var paixu = function (s) { return s.split("?")[1].split("&").sort().join("&"); };
    var sign = wfmSign(
        "get" + "|" + path.split("?")[0] + "|" +
        paixu(path).replace(/(lastMonth=.+?&)(next=page=.+?&)/, "$2$1") + "|" +
        ts + "|" +
        "appId=" + WFM_APPID + "&deviceCreatedAt=" + WFM_DEVICECREATED +
        "&deviceId=" + WFM_DEVICEID + "&st=" + WFM_ST + "&userId=" + WFM_USERID + "|"
    );
    var headers = {
        "x-token": WFM_TOKEN,
        "user-agent": WFM_UA,
        "User-Agent": WFM_UA,
        "Referer": "",
        "appid": WFM_APPID,
        "os": "android",
        "appversion": "3.3.7",
        "deviceid": WFM_DEVICEID,
        "devicecreatedat": WFM_DEVICECREATED,
        "userid": WFM_USERID,
        "channelid": "c200000",
        "st": WFM_ST,
        "ts": ts,
        "sign": sign
    };
    // 用引擎原生 toBase64 拿响应，避免二进制被当文本解码导致密文损坏
    var body = request(url, { headers: headers, timeout: 8000, toBase64: true });
    if (!body) throw new Error("网飞猫：接口返回为空");
    var txt = wfmDecrypt(body, WFM_BODY_KEY, WFM_BODY_IV, "auto");
    return JSON.parse(txt);
};

globalThis.wfmInit = function () {
    if (WFM_CFG) return WFM_CFG;
    var raw = request(WFM_DOH, { headers: { accept: "application/dns-json" } });
    var obj = JSON.parse(raw);
    var rows = [];
    (obj.Answer || []).forEach(function (it) {
        if (!it.data) return;
        try {
            rows.push(wfmDecrypt(it.data.replace(/"/g, ""), WFM_TXT_KEY, WFM_TXT_IV, "base64"));
        } catch (e) { }
    });
    rows.sort(function (a, b) { return parseInt(a.split(",")[0]) - parseInt(b.split(",")[0]); });
    var cfg = null;
    for (var i = 0; i < rows.length; i++) {
        var p = rows[i].split(",");
        try {
            if (request("https://" + p[3] + "/heartbeat.check", { timeout: 5000 })) {
                cfg = { cache: "https://" + p[3], logic: "https://" + p[2] };
                break;
            }
        } catch (e) { }
    }
    if (!cfg) throw new Error("网飞猫：动态域名获取失败");
    cfg.vod1 = cfg.cache;
    cfg.units = cfg.cache;
    WFM_CFG = cfg;
    try {
        var init = wfmApi(cfg.cache + "/v4/config/appInit?", cfg);
        var groups = (init.config && init.config.groups) || init.groups || [];
        var g1 = groups.find(function (g) { return g.id === "vod1"; });
        var g2 = groups.find(function (g) { return g.id === "units"; });
        // 用探活选可用的图片域名；探活全部失败时退回第一个域名
        if (g1 && g1.url && g1.url.length) cfg.vod1 = wfmPick(g1.url) || g1.url[0].domain;
        if (g2 && g2.url && g2.url.length) cfg.units = wfmPick(g2.url) || g2.url[0].domain;
    } catch (e) { }
    return cfg;
};

globalThis.wfmImg = function (it) {
    if (!it || !it.imagePath) return "";
    var cfg = wfmInit();
    var base = it.imageGroup === "vod1" ? cfg.vod1 : cfg.units;
    return base + it.imagePath;
};

globalThis.wfmList = function (resp) {
    var v_d = [];
    var items = (resp && resp.data && resp.data.items) || [];
    items.forEach(function (it) {
        v_d.push({
            title: String(it.title || "").replace(/<[^>]+>/g, ""),
            img: wfmImg(it),
            desc: it.bottomLabel || it.dateLabel || "",
            url: it.url || ""
        });
    });
    return v_d;
};

// ============ rule 对象（按主流写法） ============
var rule = {
    title: "网飞猫",
    host: "https://vcache.qyrftm.cn",
    desc: "由网飞猫小程序规则移植，接口密钥与动态域名沿用源文件。",
    homeUrl: "/vod/channel/list?channelId=1&sort=1&category=&area=&language=&year=&next=0&",
    url: "/vod/channel/list?channelId=fyclass&sort=1&category=&area=&language=&year=&next=0&",
    detailUrl: "/v2/fyid&",
    searchUrl: "/vod/search/query?channelId=0&k=**&next=&",
    searchable: 1,
    quickSearch: 1,
    filterable: 1,
    headers: { "User-Agent": WFM_UA },
    timeout: 8000,
    class_name: "精选",
    class_url: "1",
    play_parse: true,

    lazy: `js:
        // 详情返回的 playUrls[0].url 已是 m3u8 直链，直接播放
        if (/\\.m3u8|\\.mp4/.test(input)) {
            input = { jx: 0, url: input, parse: 0 };
        } else {
            input = { jx: 0, url: input, parse: 0 };
        }
    `,

    推荐: `js:
        var v_d = [];
        try {
            wfmInit();
            var resp = wfmApi(input);
            v_d = wfmList(resp);
        } catch (e) {
            log('网飞猫推荐错误:' + e.message);
        }
        setResult(v_d);
    `,

    一级: `js:
        var v_d = [];
        try {
            wfmInit();
            var resp = wfmApi(input);
            v_d = wfmList(resp);
        } catch (e) {
            log('网飞猫一级错误:' + e.message);
        }
        setResult(v_d);
    `,

    二级: `js:
        try {
            var cfg = wfmInit();
            var data = wfmApi(input).data;
            if (!data) throw new Error('无详情数据');
            VOD = {
                vod_id: data.id,
                vod_name: data.title || '',
                vod_pic: wfmImg(data),
                vod_content: data.summary || '',
                vod_remarks: data.bottomLabel || ''
            };
            var from = [];
            var list = [];
            (data.playSources || []).forEach(function (src) {
                if (!src.list || !src.list.length) return;
                var eps = [];
                src.list.forEach(function (ep) {
                    var u = (ep.playUrls && ep.playUrls[0] && ep.playUrls[0].url) || '';
                    if (u) eps.push(ep.title + '$' + u);
                });
                if (eps.length) {
                    from.push(src.name || '默认');
                    list.push(eps.join('#'));
                }
            });
            VOD.vod_play_from = from.join('$$$');
            VOD.vod_play_url = list.join('$$$');
        } catch (e) {
            log('网飞猫二级错误:' + e.message);
        }
    `,

    搜索: `js:
        var v_d = [];
        try {
            wfmInit();
            var resp = wfmApi(input);
            v_d = wfmList(resp);
            if (!v_d.length && resp && resp.message) log('网飞猫搜索返回:' + resp.message);
        } catch (e) {
            log('网飞猫搜索错误:' + e.message);
        }
        setResult(v_d);
    `
};
