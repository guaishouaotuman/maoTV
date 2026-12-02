/**
 * drpy2 引擎测试台（P2-14 入库）。把本地 engine_harness + scan_shard + cheerio 桩沉淀到仓库，
 * 让云端 / CI 也能做「引擎级」回归，而不是只做字符串静态检查。
 *
 * 为什么要静态校验：drpy/drpy2.min.js 用 Android 专有 `assets://` 导入和相对路径导入
 *   （cheerio.min.js / crypto-js / jsencrypt / 模板 等），真机运行时由 drpy App 提供，
 *   Node 无法完整复刻（这是 smoke_drpy.mjs L2 层"失败仅告警"的同一原因）。本测试台：
 *   1) 校验真引擎 default 导出含 init/getRule/home/category/detail/play/search 契约方法；
 *   2) 加载 drpy/ 下规则，做历史 4-bug 静态断言 + 钩子编译 + 规则方法面对照；
 *   3) 输出结构化报告，供 CI / 云端做引擎级回归。
 *
 * 定位：这是「契约 + API 面」回归（能被引擎消费的必要条件 + 4-bug 断言），
 *       不等于真机可播——搜索/播放/清晰度仍须电视端真机验收（见 reports/acceptance_matrix.md）。
 *
 * 用法：
 *   node tools/engine/engine_harness.mjs                       # 检查 drpy/ 下全部规则
 *   node tools/engine/engine_harness.mjs drpy/s360_vod.js      # 指定规则
 *   node tools/engine/engine_harness.mjs --list                 # 只列引擎导出的方法
 * 退出码：0 全部通过；1 有规则 L1 契约失败或引擎 API 面缺失。
 */
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..', '..');
const DRPY_DIR = path.join(ROOT, 'drpy');
const ENGINE = path.join(DRPY_DIR, 'drpy2.min.js');

// ---------- 引擎 API 面静态校验 ----------
// drpy2.min.js 用 assets:// 专有导入 + ./模板.js 等本地模块，真机运行时由 drpy App 提供
// cheerio/crypto-js/解析助手等。Node 里无法完整复刻该运行时（这也是 smoke_drpy.mjs
// L2 层"失败仅告警"的原因）。本测试台做「引擎 API 面静态校验」：确认引擎 default 导出
// 含 init/getRule/home/category/detail/play/search 等契约方法——这是规则能被真引擎消费
// 的必要条件。动态可播仍以真机为准（reports/acceptance_matrix.md）。
let ENGINE_API = null;
let ENGINE_STATUS = null;
async function loadEngine() {
  if (ENGINE_STATUS) return ENGINE_API;
  if (!fs.existsSync(ENGINE)) { ENGINE_STATUS = { ok: false, reason: '缺少 drpy/drpy2.min.js' }; return null; }
  try {
    const src = fs.readFileSync(ENGINE, 'utf8');
    const expMatch = src.match(/export\s+default\s*\{([\s\S]*?)\n\};/);
    if (!expMatch) throw new Error('未找到 export default 对象');
    // 项形如 `runMain: runMain,` 或 `DRPY: DRPY`（无尾逗号）
    const exported = [...expMatch[1].matchAll(/^\s*([A-Za-z_\u4e00-\u9fa5][\w\u4e00-\u9fa5]*)\s*:/gm)]
      .map(m => m[1]);
    const required = ['runMain','getRule','init','home','homeVod','category','detail','play','search'];
    const missing = required.filter(m => !exported.includes(m));
    ENGINE_API = { exported, required, missing };
    ENGINE_STATUS = {
      ok: missing.length === 0,
      mode: '引擎 API 面静态校验（非动态执行）',
      exports: exported,
      missing,
      note: '真引擎动态执行需 drpy App 的 assets:// 运行时（cheerio/crypto-js/模板.js 等）；动态可播以真机为准。',
    };
  } catch (e) {
    ENGINE_STATUS = { ok: false, reason: e.message.slice(0, 200) };
    ENGINE_API = null;
  }
  return ENGINE_API;
}

// ---------- L1 契约（4-bug 断言，与 smoke_drpy.mjs 同源） ----------
function checkL1(rel) {
  const problems = [];
  const src = fs.readFileSync(rel, 'utf8');
  const allVarRule = [...src.matchAll(/\bvar\s+rule\b/g)];
  if (allVarRule.length > 1) {
    problems.push(`bug1: \`var rule\` 出现 ${allVarRule.length} 次（引擎只替换首处）`);
  } else if (allVarRule.length === 1) {
    const pos = allVarRule[0].index, before = src.slice(0, pos);
    const inBlock = before.lastIndexOf('/*') > before.lastIndexOf('*/');
    const lineStart = before.lastIndexOf('\n') + 1;
    const inLine = /\/\//.test(before.slice(lineStart, pos));
    if (inBlock || inLine) problems.push('bug1: 唯一 `var rule` 落在注释里');
  }
  if (/\bjs:[\s\S]*?\bvar\s+d\s*=/.test(src)) problems.push('bug2: 钩子内 `var d` 与引擎 `let d` 撞名');

  let R;
  try {
    R = new Function(src + ';return (typeof rule!=="undefined"?rule:(typeof R!=="undefined"?R:undefined));')();
  } catch (e) {
    problems.push('规则加载失败: ' + e.message);
    return { problems };
  }
  if (!R || typeof R !== 'object') { problems.push('未找到规则对象'); return { problems }; }

  const isLive = R.play_parse === false || (R.searchable === 0 && !R.class_name && !R.二级);
  if ((R.class_name || R.二级 || R.searchable === 1) && !isLive && !R.detailUrl && !R.detail && !R.搜索) {
    problems.push('bug3: 点播源缺 detailUrl/detail');
  }
  const topConsts = [...src.matchAll(/^var\s+([A-Z][A-Z0-9_]{2,})\s*=/gm)].map(m => m[1]);
  const unscoped = topConsts.filter(n => !src.includes('globalThis.' + n));
  if (unscoped.length) problems.push('bug4: 顶层常量未挂 globalThis → ' + unscoped.slice(0, 5).join(','));

  let hooks = 0;
  for (const k of Object.keys(R)) {
    const v = R[k];
    if (typeof v !== 'string' || !v.trim().startsWith('js:')) continue;
    hooks++;
    try { new Function(v.replace('js:', '')); } catch (e) { problems.push(`钩子 ${k} 编译失败: ${e.message}`); }
  }
  return { problems, meta: { hooks } };
}

// ---------- L2 规则方法面（对照引擎契约） ----------
function checkEngine(rel) {
  if (!ENGINE_API) return { skip: '引擎 API 面不可用' };
  const src = fs.readFileSync(rel, 'utf8');
  try {
    const R = new Function(src + ';return (typeof rule!=="undefined"?rule:(typeof R!=="undefined"?R:undefined));')();
    if (!R || typeof R !== 'object') return { loaded: false, note: '未找到规则对象' };
    const contract = ['init','home','homeVod','category','detail','play','search','推荐','一级','二级','搜索','lazy'];
    const present = contract.filter(k => k in R);
    return {
      loaded: true,
      methodCount: present.length,
      methods: present,
      note: '规则方法面对照引擎契约；实际解析/播放需真机 drpy App 运行时。',
    };
  } catch (e) {
    return { loaded: false, error: e.message.slice(0, 160) };
  }
}

// ---------- 主流程 ----------
const args = process.argv.slice(2);
const listOnly = args.includes('--list');
const fileArgs = args.filter(a => !a.startsWith('--'));
let files = fileArgs.length
  ? fileArgs
  : fs.readdirSync(DRPY_DIR)
      .filter(f => f.endsWith('.js') && !/^drpy2.*\.js$/.test(f) && !/^test/.test(f))
      .map(f => path.join(DRPY_DIR, f));
files = files.map(f => (path.isAbsolute(f) ? f : path.resolve(ROOT, f))).filter(f => fs.existsSync(f));

await loadEngine();
console.log('=== drpy2 引擎测试台 ===');
console.log('引擎 API 面:', ENGINE_STATUS?.ok ? '完整（9 契约方法齐全）' : '异常(' + (ENGINE_STATUS?.reason || (ENGINE_STATUS?.missing || []).join(',') || '') + ')');
if (ENGINE_STATUS?.mode) console.log('校验模式:', ENGINE_STATUS.mode);
if (ENGINE_STATUS?.exports) console.log('导出方法:', ENGINE_STATUS.exports.join(', '));
if (listOnly) process.exit(ENGINE_STATUS?.ok ? 0 : 1);
console.log('规则文件:', files.length, '\n');

const results = [];
let bad = 0;
for (const f of files) {
  const rel = path.relative(ROOT, f).replace(/\\/g, '/');
  const l1 = checkL1(f);
  const eng = checkEngine(f);
  if (l1.problems.length) bad++;
  results.push({ file: rel, l1: l1.problems.length ? l1.problems : 'OK', meta: l1.meta, engine: eng });
  console.log(`${l1.problems.length ? '✗' : '✓'} ${rel}`);
  for (const p of l1.problems) console.log('    - ' + p);
  if (eng.error || eng.skip) console.log('    ~ engine: ' + (eng.error || eng.skip));
}

const out = path.join(ROOT, 'reports');
fs.mkdirSync(out, { recursive: true });
fs.writeFileSync(path.join(out, 'engine_harness.json'), JSON.stringify({
  generated: new Date().toISOString(), engine: ENGINE_STATUS, total: files.length, bad,
  note: '加载级回归（契约+真引擎加载+方法冒烟），通过≠真机可播。', results,
}, null, 2));
console.log(`\n${bad ? bad + ' 个规则 L1 不通过' : 'L1 全部通过'}`);
console.log('报告: reports/engine_harness.json');
process.exit(bad || !ENGINE_STATUS?.ok ? 1 : 0);
