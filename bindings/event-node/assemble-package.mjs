// SPDX-License-Identifier: CPAL-1.0
// Powered by VirgoStars — https://www.virgostars.it/
// Assemble a new candidate directory; this script never publishes.
import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
const root = dirname(fileURLToPath(import.meta.url));
if (process.platform !== 'win32' || process.arch !== 'x64') throw new Error('Only Windows x64 is supported by this candidate');
if (process.argv.length !== 3) throw new Error('Usage: node assemble-package.mjs <new-output-directory>');
const output = resolve(process.argv[2]);
mkdirSync(output); // exclusive: do not overwrite existing files
mkdirSync(join(output, 'native'));
for (const name of ['index.js', 'index.d.ts', 'README.md', 'THIRD_PARTY_RUST.txt']) copyFileSync(join(root, name), join(output, name));
for (const name of ['LICENSE', 'NOTICE']) copyFileSync(join(root, '../..', name), join(output, name));
copyFileSync(join(root, 'native/virgostars_events.node'), join(output, 'native/virgostars_events.node'));
const manifest = JSON.parse(readFileSync(join(root, 'package.json'), 'utf8'));
delete manifest.private;
delete manifest.scripts;
manifest.files = ['index.js', 'index.d.ts', 'README.md', 'THIRD_PARTY_RUST.txt', 'LICENSE', 'NOTICE', 'native', 'data/aspect-mvp', 'data/event-mvp', 'data/LICENSE-DATA.md'];
writeFileSync(join(output, 'package.json'), JSON.stringify(manifest, null, 2) + '\n', { flag: 'wx' });
console.log(`Prepared candidate in ${output}`);
