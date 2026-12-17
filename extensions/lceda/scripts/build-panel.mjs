// 将 iframe 面板入口 bundle 并【内联】进 iframe/doctor.html。
// openIFrame 的安全资源规则不加载外部 <script src>，故必须单文件内联。
import esbuild from 'esbuild';
import fs from 'node:fs';

const result = await esbuild.build({
	entryPoints: ['src/panel-entry.ts'],
	bundle: true,
	platform: 'browser',
	format: 'iife',
	target: 'es2020',
	minify: false,
	legalComments: 'none',
	write: false,
});
const code = result.outputFiles[0].text;
const template = fs.readFileSync('iframe/doctor.template.html', 'utf-8');
const marker = '<script src="panel.js"></script>';
if (!template.includes(marker)) throw new Error('template missing marker: ' + marker);
const html = template.replace(marker, '<script>\n' + code + '\n</script>');
fs.writeFileSync('iframe/doctor.html', html, 'utf-8');
console.log('panel inlined -> iframe/doctor.html (' + html.length + ' bytes)');