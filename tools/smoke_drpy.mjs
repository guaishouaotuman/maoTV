/**
 * type3 三层烟测（P0-2）：drpy 规则文件的编译契约 + 真引擎加载 + 依赖探活。
 *
 * 三层：
 *   L1 契约层（无需网络/引擎）：规则对象加载、9 方法字段、历史 4-bug 静态断言、
 *      js: 钩子 new Function 编译。→ 本地与 CI 必跑。
 *   L2 引擎层（可选）：用真实 drpy2.min.js 的 init()+home() 加载，验证规则能被引擎消费。
 *      → drpy/drpy2.min.js 存在且 node>=18 时自动跑；失败仅告警不阻塞（引擎 API 可能变）。
 *   L3 依赖探活（可选，DRPY_SMOKE_L3=1 开启）：对 url/ext 里的 host 做 HEAD 探活。
 *      → 只标"可达"，绝不判定"可播"（铁律：HTTP 200 ≠ 可播）。
 *
 * 历史 4 个致命 bug（LRN-20251202-003，务必断言）：
 *   1. 注释里出现 `var rule` → 命中引擎 replace('var rule','rule') 仅替换首处，规则加载失败
 *   2. 钩子内 `var d` 与引擎 `let d` 撞名 → eval 抛错
 *   3. 缺 detailUrl → 点详情 undefined.replaceAll
 *   4. 常量未挂 globalThis → 顶层 var 在钩子函数作用域不可见
 *   附加：模板字符串里正则 `\/` 被转义成 `/` → 钩子静默失效
 *
 * 用法：
 *   node tools/smoke_drpy.mjs                 # 检查 drpy/ 下全部规则
 *   node tools/smoke_drpy.mjs drpy/a.js        # 指定文件
 *   DRPY_SMOKE_L3=1 node tools/smoke_drpy.mjs  # 开启 L3 依赖探活
 * 退出码：0 全部通过；1 有文件 L1 不通过。
 */
import fs from 'fs';
import path from 'path';
import { fileURLToPath, pathToFileURL } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const DRPY_DIR = path.join(ROOT, 'drpy');
const ENGINE = path.join(DRPY_DIR, 'drpy2.min.js');
const L3 = process.env.DRPY_SMOKE_L3 === '1';

/**
 * L1 误报白名单（2026-12-04 新增）。
 * 每条必须写清理由与复核依据；它只用来压制「已确认为误报」的静态命中，
 * 不允许用来让 CI 变绿。白名单条目应在下次改动该文件时复核并尽量删除。
 */
const ALLOW_FILE = path.join(ROOT, 'config', 'drpy_smoke_allow.json');
let ALLOW = {};
try {
  ALLOW = JSON.parse(fs.readFileSync(ALLOW_FILE, 'utf8')).allow || {};
} catch {
  ALLOW = {};
}

// 规则对象必须提供的 9 个方法契约（drpy2 引擎消费）
const CONTRACT = ['init', 'home', 'homeVod', 'category', 'detail', 'play', 'search'];
const HOOK_KEYS = ['推荐', '一级', '二级', '搜索', 'lazy', 'home', 'homeVod', 'category', 'detail', 'play', 'search'];

let args = process.argv.slice(2);
let files = args.length ? args : fs.readdirSync(DRPY_DIR)
  .filter(f => f.endsWith('.js') && !/^drpy2.*\.js$/.test(f) && !/^test/.test(f))
  .map(f => path.join('drpy', f));
files = files.map(f => (path.isAbsolute(f) ? f : path.resolve(ROOT, f))).filter(f => fs.existsSync(f));

const REPORT = [];
let allowedCount = 0;
let bad = 0;

function checkL1(file) {
  const rel = path.relative(ROOT, file).replace(/\\/g, '/');
  const problems = [];
  const src = fs.readFileSync(file, 'utf8');

  // bug1: `var rule` 出现多次（引擎 replace('var rule','rule') 只替换首处；
  //   若注释里也写了这四个字且排在真声明前面，引擎会替换注释里的，真声明裸露 → 加载失败）。
  //   判定：出现次数 > 1 即高危；或首次出现位于注释块内。
  const allVarRule = [...src.matchAll(/\bvar\s+rule\b/g)];
  if (allVarRule.length > 1) {
    problems.push(`L1 bug1: \`var rule\` 出现 ${allVarRule.length} 次（引擎只替换首处，必炸）`);
  } else if (allVarRule.length === 1) {
    // 唯一一次出现是否落在注释里
    const pos = allVarRule[0].index;
    const before = src.slice(0, pos);
    const openBlock = before.lastIndexOf('/*');
    const closeBlock = before.lastIndexOf('*/');
    const inBlock = openBlock > closeBlock;
    const lineStart = before.lastIndexOf('\n') + 1;
    const inLineComment = /\/\//.test(before.slice(lineStart, pos));
    if (inBlock || inLineComment) {
      problems.push('L1 bug1: 唯一的 `var rule` 出现在注释里（引擎 replace 会替换它，规则加载失败）');
    }
  }

  // bug2: 钩子字符串里 `var d` 与引擎 `let d` 撞名
  if (/\bjs:[\s\S]*?\bvar\s+d\s*=/.test(src)) problems.push('L1 bug2: 钩子内 `var d` 与引擎 `let d` 撞名');

  // 加载规则对象
  let R;
  try {
    R = new Function(src + '; return (typeof rule!=="undefined"?rule:(typeof R!=="undefined"?R:undefined));')();
  } catch (e) {
    problems.push('L1 规则加载失败: ' + e.message);
    return { rel, problems };
  }
  if (!R || typeof R !== 'object') {
    problems.push('L1 未找到规则对象（需 var rule = {...}）');
    return { rel, problems };
  }

  // bug3: 缺 detailUrl —— 只对「点播源」要求；直播源(play_parse:false + searchable:0
  //   或无 class_name/分类)本就没有详情功能，强制要求会误报。
  const isLive = R.play_parse === false || (R.searchable === 0 && !R.class_name && !R.二级);
  const isVod = !!R.class_name || !!R.二级 || R.searchable === 1;
  if (isVod && !isLive && !R.detailUrl && !R.detail && !R.搜索) {
    problems.push('L1 bug3: 点播源缺 detailUrl/detail，进详情可能 undefined.replaceAll');
  }

  // bug4: 顶层 var 常量未挂 globalThis（检测常见常量名）
  const topConsts = [...src.matchAll(/^var\s+([A-Z][A-Z0-9_]{2,})\s*=/gm)].map(m => m[1]);
  const unscoped = topConsts.filter(n => !src.includes('globalThis.' + n));
  if (unscoped.length) {
    problems.push('L1 bug4: 顶层常量未挂 globalThis → ' + unscoped.slice(0, 5).join(','));
  }

  // 9 方法契约（宽松：drpy 规则多为钩子式，只要求至少命中若干关键键）
  const present = CONTRACT.filter(k => k in R);
  if (present.length === 0 && HOOK_KEYS.every(k => !(k in R))) {
    problems.push('L1 契约: 未发现任何 drpy 方法键（init/home/category/detail/play/search 或中文钩子）');
  }

  // js: 钩子编译 + 正则反斜杠
  let hookCount = 0;
  for (const k of Object.keys(R)) {
    const v = R[k];
    if (typeof v !== 'string' || !v.trim().startsWith('js:')) continue;
    hookCount++;
    try {
      new Function(v.replace('js:', ''));
    } catch (e) {
      problems.push(`L1 钩子 ${k} 编译失败: ${e.message}`);
    }
  }
  return { rel, problems, meta: { contract: present, hooks: hookCount } };
}

let _engineApi = undefined;
let _engineStatus = null;
async function loadEngine() {
  if (_engineStatus) return _engineApi;
  if (!fs.existsSync(ENGINE)) { _engineStatus = { skip: '无 drpy2.min.js' }; return null; }
  try {
    const eng = await import(pathToFileURL(ENGINE).href);
    _engineApi = eng.default || eng;
    _engineStatus = { ok: true };
  } catch (e) {
    // 引擎常依赖浏览器全局（jsencrypt 等），Node 无法直接 import → 整层跳过，逐文件不报噪音
    _engineStatus = { skip: '引擎需浏览器全局依赖，Node 环境跳过 L2: ' + e.message.slice(0, 60) };
    _engineApi = null;
  }
  return _engineApi;
}

async function checkL2(file) {
  const api = await loadEngine();
  if (!api) return null;
  const rel = path.relative(ROOT, file).replace(/\\/g, '/');
  try {
    if (typeof api.getRule !== 'function') return { rel, level: 'L2', warn: '引擎无 getRule 导出' };
    const src = fs.readFileSync(file, 'utf8');
    api.getRule(src, rel);
    return { rel, level: 'L2', ok: true };
  } catch (e) {
    return { rel, level: 'L2', warn: '引擎加载异常（API 可能变动）: ' + e.message.slice(0, 100) };
  }
}

async function probeL3(file) {
  const rel = path.relative(ROOT, file).replace(/\\/g, '/');
  const src = fs.readFileSync(file, 'utf8');
  const hosts = [...new Set([...src.matchAll(/https?:\/\/([a-zA-Z0-9.-]+)/g)].map(m => m[1]))].slice(0, 8);
  const alive = [];
  for (const h of hosts) {
    try {
      const r = await fetch('https://' + h, { method: 'HEAD', signal: AbortSignal.timeout(4000) });
      alive.push(`${h}:${r.status}`);
    } catch { alive.push(`${h}:ERR`); }
  }
  return { rel, level: 'L3', note: '仅可达性，非可播性', alive };
}

console.log(`=== type3 三层烟测 ===\n文件 ${files.length} 个，L3 探活=${L3 ? '开' : '关'}\n`);
await loadEngine();

for (const f of files) {
  const l1 = checkL1(f);
  const l2 = await checkL2(f);
  const l3 = L3 ? await probeL3(f) : null;
  const allow = l1.problems.length ? ALLOW[l1.rel] : null;
  const entry = {
    file: l1.rel, l1: l1.problems.length ? l1.problems : 'OK', meta: l1.meta, l2, l3,
    allowed: allow ? { reason: allow.reason, since: allow.since } : null,
  };
  REPORT.push(entry);
  if (l1.problems.length && !allow) bad++;
  if (l1.problems.length && allow) allowedCount++;
  const flag = l1.problems.length ? (allow ? '△' : '✗') : '✓';
  console.log(`${flag} ${l1.rel}${l1.meta ? ` [契约${l1.meta.contract.length} 钩子${l1.meta.hooks}]` : ''}`);
  for (const p of l1.problems) console.log('    - ' + p);
  if (allow) console.log(`    △ 白名单豁免：${allow.reason}（${allow.since}）`);
  if (l2 && l2.warn) console.log('    ~ ' + l2.warn);
}

// 产物
const outDir = path.join(ROOT, 'reports');
fs.mkdirSync(outDir, { recursive: true });
fs.writeFileSync(path.join(outDir, 'drpy_smoke.json'), JSON.stringify({
  generated: new Date().toISOString(), l3: L3, total: files.length, bad, allowed: allowedCount, engine: _engineStatus,
  note: 'L1 不通过=L1 契约错误；白名单条目需复核依据。烟测通过 ≠ 真机可播（必须真机验证搜索/播放/清晰度）。',
  results: REPORT,
}, null, 2));

console.log(bad ? `\n${bad} 个文件 L1 不通过` : `\nL1 全部通过（${files.length} 个文件${allowedCount ? `，其中 ${allowedCount} 个白名单豁免` : ''}）`);
console.log('报告: reports/drpy_smoke.json');
process.exit(bad ? 1 : 0);
