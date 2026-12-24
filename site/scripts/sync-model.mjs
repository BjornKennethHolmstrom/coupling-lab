// Puts what the page "Try it yourself" needs to run the model into static/run/:
// Python for the browser (Pyodide, from node_modules), numpy (runtime/), and the model itself.
// Runs before `npm run dev` and `npm run build`, so the page always runs the model in ../model/.
import {
	cpSync,
	existsSync,
	mkdirSync,
	readFileSync,
	readdirSync,
	rmSync,
	writeFileSync
} from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const site = join(dirname(fileURLToPath(import.meta.url)), '..');
const model = join(site, '..', 'model');
const dest = join(site, 'static', 'run');

if (!existsSync(join(site, 'node_modules', 'pyodide', 'pyodide.mjs'))) {
	console.error(
		'\nA package is missing. Run `npm install` in this folder (site/), then try again.\n'
	);
	process.exit(1);
}
rmSync(dest, { recursive: true, force: true });
mkdirSync(dest, { recursive: true });
for (const file of [
	'pyodide.mjs',
	'pyodide.asm.mjs',
	'pyodide.asm.wasm',
	'python_stdlib.zip',
	'pyodide-lock.json'
]) {
	cpSync(join(site, 'node_modules', 'pyodide', file), join(dest, file));
}
cpSync(join(site, 'runtime', 'numpy-2.6.0rc1-small.zip'), join(dest, 'numpy.zip'));

const files = { 'slumps_numbers.csv': readFileSync(join(model, 'slumps_numbers.csv'), 'utf8') };
for (const folder of ['', 'coupling/']) {
	for (const file of readdirSync(join(model, folder))) {
		if (file.endsWith('.py'))
			files[folder + file] = readFileSync(join(model, folder, file), 'utf8');
	}
}
writeFileSync(join(dest, 'model.json'), JSON.stringify(files));
console.log('model synced from model/');
