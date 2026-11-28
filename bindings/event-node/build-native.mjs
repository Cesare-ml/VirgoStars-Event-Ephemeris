// SPDX-License-Identifier: CPAL-1.0
// Powered by VirgoStars — https://www.virgostars.it/
import { spawnSync } from 'node:child_process';
import { mkdirSync, copyFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
const root = dirname(fileURLToPath(import.meta.url));
if (process.platform !== 'win32' || process.arch !== 'x64') throw new Error('Only Windows x64 is supported by this candidate');
const result = spawnSync('cargo', ['build', '--release', '--locked', '--offline'], { cwd: root, stdio: 'inherit', shell: true });
if (result.status !== 0) process.exit(result.status ?? 1);
mkdirSync(join(root, 'native'), { recursive: true });
copyFileSync(join(root, 'target/release/virgostars_events_node_native.dll'), join(root, 'native/virgostars_events.node'));
