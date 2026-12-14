import { build } from 'esbuild';
import { mkdirSync, readFileSync, writeFileSync, statSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = dirname(fileURLToPath(import.meta.url));

const result = await build({
  entryPoints: [resolve(__dirname, 'src/app.ts')],
  bundle: true,
  format: 'iife',
  platform: 'browser',
  target: ['es2022'],
  minify: true,
  write: false,
});

const jsCode = result.outputFiles[0].text;
const cssCode = readFileSync(resolve(__dirname, 'src/styles.css'), 'utf8');

// Escape closing script tags safely for inline embedding
const safeJs = jsCode.replace(/<\/script>/gi, '<\\/script>');

const html = `<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>反重力 Superagent</title>
  <style>${cssCode}</style>
</head>
<body>
  <div id="app"></div>
  <script>${safeJs}</script>
</body>
</html>
`;

const outDir = resolve(__dirname, 'dist');
mkdirSync(outDir, { recursive: true });
const outFile = resolve(outDir, 'dashboard.html');
writeFileSync(outFile, html, 'utf8');
const kb = (statSync(outFile).size / 1024).toFixed(1);
console.log(`Built ${outFile} (${kb} KiB)`);
