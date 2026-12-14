// Prints the site's hard-coded catalog (web/obsidian-ice-design/data/catalog.js) as JSON on stdout.
// Used by scripts/seed.py and by the golden test. Run: node server/scripts/export_catalog.mjs
import { pathToFileURL, fileURLToPath } from 'node:url';
import path from 'node:path';

const here = path.dirname(fileURLToPath(import.meta.url));
const file = path.resolve(here, '../../web/obsidian-ice-design/data/catalog.js');
const c = await import(pathToFileURL(file).href);

const out = {};
for (const [key, value] of Object.entries(c)) {
  if (typeof value !== 'function') out[key] = value;
}
process.stdout.write(JSON.stringify(out));
