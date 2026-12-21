import process from 'node:process';
import tailwindcss from '@tailwindcss/vite';
import { link_check } from '@mdsvex/plugin-link-check';
import { page_data } from '@mdsvex/plugin-page-data';
import { numbering } from '@mdsvex/plugin-numbering';
import { citations } from '@mdsvex/plugin-citations';
import { references } from '@mdsvex/plugin-references';
import { external_links } from '@mdsvex/plugin-external-links';
import { toc } from '@mdsvex/plugin-toc';
import { anchors } from '@mdsvex/plugin-anchors';
import { figures } from '@mdsvex/plugin-figures';
import { code_blocks } from '@mdsvex/plugin-code-blocks';
import { emoji } from '@mdsvex/plugin-emoji';
import { mdsvex } from 'mdsvex';
import adapter from '@sveltejs/adapter-static';
import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';

// GitHub Pages serves the site under /<repo-name>; the deploy workflow passes that in as
// BASE_PATH. Locally (npm run dev) the site lives at the root.
const base = (process.argv.includes('dev') ? '' : (process.env.BASE_PATH ?? '')) as
	| ''
	| `/${string}`;

export default defineConfig({
	plugins: [
		tailwindcss(),
		mdsvex({
			heading_ids: true,
			unwrap_images: true,
			plugins: [
				emoji(),
				code_blocks(),
				figures(),
				anchors(),
				toc(),
				external_links(),
				references(),
				citations(),
				numbering(),
				page_data(),
				link_check()
			]
		}),

		sveltekit({
			compilerOptions: {
				// Force runes mode for the project, except for libraries. Can be removed in svelte 6.
				runes: ({ filename }) =>
					filename.split(/[/\\]/).includes('node_modules') ? undefined : true
			},
			adapter: adapter({ fallback: '404.html' }), // GitHub Pages shows 404.html for unknown URLs
			paths: { base }
		})
	]
});
