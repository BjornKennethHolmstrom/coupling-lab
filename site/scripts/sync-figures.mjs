// Copies the figures in ../results/<version>/ into static/figures/<version>/
// so the site can show them. Runs before `npm run dev` and `npm run build`.
import { cpSync, existsSync, rmSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const site = join(dirname(fileURLToPath(import.meta.url)), '..');
const src = join(site, '..', 'results');
const dest = join(site, 'static', 'figures');

if (existsSync(src)) {
	rmSync(dest, { recursive: true, force: true });
	cpSync(src, dest, { recursive: true, filter: (p) => !p.endsWith('.txt') });
	console.log('figures synced from results/');
} else {
	console.warn('no results/ folder found next to site/');
}
