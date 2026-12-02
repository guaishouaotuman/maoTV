/*
 * 钩子编译检查：drpy 规则文件里所有 `js:` 钩子必须能被 new Function 编译。
 * 为什么需要它：钩子写在模板字符串里，正则里的 `\/` 会被模板转义成 `/`，
 * `match(/\/play\//)` 就会变成 `match(//play//)` —— `//` 起注释、整行被吃掉，
 * 运行时 eval 抛 `Unexpected token ...`，钩子静默失效（表现为「点开没数据」而不是报错）。
 *
 * 用法：
 *   node tools/check_hooks.js                 # 检查 drpy/ 下全部 .js
 *   node tools/check_hooks.js drpy/a.js ...   # 检查指定文件
 * 退出码：0 全部通过；1 有文件不通过。
 * 改脚本后必须先跑这个，再推送。
 */
const fs = require('fs');
const path = require('path');

const root = path.resolve(__dirname, '..');
const dir = path.join(root, 'drpy');

let files = process.argv.slice(2);
if (files.length === 0) {
  files = fs.readdirSync(dir)
    .filter((f) => f.endsWith('.js') && !/^drpy2.*\.js$/.test(f))
    .map((f) => path.join('drpy', f));
}
files = files.map((f) => (path.isAbsolute(f) ? f : path.resolve(root, f))).filter((f) => fs.existsSync(f));

let bad = 0;
for (const f of files) {
  const rel = path.relative(root, f).replace(/\\/g, '/');
  let R;
  try {
    const src = fs.readFileSync(f, 'utf8').replace('var rule', 'var R');
    R = new Function(src + '; return R;')();
  } catch (e) {
    console.log(`✗ ${rel}  规则加载失败：${e.message}`);
    bad++;
    continue;
  }
  const problems = [];
  for (const k of Object.keys(R)) {
    const v = R[k];
    if (typeof v !== 'string' || !v.trim().startsWith('js:')) continue;
    try {
      new Function(v.replace('js:', ''));
    } catch (e) {
      problems.push(`${k}: ${e.message}`);
    }
  }
  if (problems.length) {
    console.log(`✗ ${rel}  钩子编译失败 -> ${problems.join(' | ')}`);
    bad++;
  } else {
    console.log(`✓ ${rel}`);
  }
}
console.log(bad ? `\n${bad} 个文件未通过` : `\n全部通过（${files.length} 个文件）`);
process.exit(bad ? 1 : 0);
