// Runs the lab's own model (the Python files in ../model) beside the page, so that the page
// stays responsive. Nothing leaves the visitor's device.
let model;
let current = 0;

async function load(from) {
	const { loadPyodide } = await import(/* @vite-ignore */ `${from}pyodide.mjs`);
	const [py, numpy, files] = await Promise.all([
		loadPyodide({ indexURL: from }),
		fetch(`${from}numpy.zip`).then((r) => r.arrayBuffer()),
		fetch(`${from}model.json`).then((r) => r.json())
	]);
	py.unpackArchive(numpy, 'zip', { extractDir: '/model' });
	py.FS.mkdirTree('/model/coupling');
	for (const [name, text] of Object.entries(files)) py.FS.writeFile(`/model/${name}`, text);
	return py.runPython(`
import json, sys
sys.path.insert(0, "/model")
import browser

def start(job):
    x = json.loads(job)
    return browser.live(x["choice"], x["event"], x["version"], x["seed"], worry=x["worry"],
                        **x["changes"])

def step(run):
    """A few years at a time. A number is how far it has come; a list is the result."""
    for _ in range(4):
        x = next(run)
        if not isinstance(x, float):
            return json.dumps(x.tolist())
    return json.dumps(x)

(start, step)
`);
}

const breathe = () => new Promise((done) => setTimeout(done));

onmessage = async ({ data }) => {
	const run = ++current;
	if (data.stop) return;
	try {
		model ??= load(data.from);
		const [start, step] = await model;
		for (let k = 0; k < data.versions; k++) {
			const rows = [];
			for (const [i, society] of data.societies.entries()) {
				const life = start(
					JSON.stringify({ ...data, ...society, version: k, seed: data.seed + k })
				);
				let now = 0;
				while (typeof now === 'number') {
					if (run !== current) return;
					now = JSON.parse(step(life));
					if (typeof now === 'number') {
						const done = (k + (i + now) / data.societies.length) / data.versions;
						postMessage({ run: data.run, done });
					}
					await breathe(); // so that a new message can stop us
				}
				life.destroy();
				rows.push(now);
			}
			postMessage({ run: data.run, rows, last: k === data.versions - 1 });
		}
	} catch (error) {
		model = undefined;
		postMessage({ run: data.run, error: String(error).slice(-300) });
	}
};
