# Site starter

Files to copy into `site/` after creating it with `npx sv create site`:

```
cp -r site-starter/. site/
```

- `src/lib/site.js` holds the name, tagline and repo link (change them in one place).
- `src/lib/explorations.js` and `src/lib/journal.js` hold the page content as plain lists: edit text there, not in the page code.
- `src/lib/components/Deeper.svelte` is the fold-out for details, so pages stay readable for everyone.
- `scripts/sync-figures.mjs` copies figures from `../results/` into `static/figures/`.

Delete this folder once copied.
