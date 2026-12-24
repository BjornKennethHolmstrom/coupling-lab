# Site starter

Files to copy into `site/` after creating it with `npx sv create site`:

```
cp -r site-starter/. site/
```

- `src/lib/site.js` holds the name, tagline and repo link (change them in one place).
- `src/lib/explorations.js` and `src/lib/journal.js` hold the page content as plain lists: edit text there, not in the page code.
- `src/lib/components/Deeper.svelte` is the fold-out for details, so pages stay readable for everyone.
- `scripts/sync-figures.mjs` copies figures from `../results/` into `static/figures/`.
- `scripts/sync-model.mjs` puts the model, Python for the browser (Pyodide) and numpy into `static/run/`, for the page `/try`. `runtime/` holds numpy 2.6.0rc1 for Pyodide from PyPI, without its tests and other files that are not needed to run it; the licence is in the zip. If Pyodide gets a new version, numpy may need one, too.

Delete this folder once copied.
