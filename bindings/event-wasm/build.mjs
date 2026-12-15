/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * See LICENSE, Exhibits A/B and NOTICE; provided AS IS.
 * Attribution: Powered by VirgoStars — https://www.virgostars.it/
 */
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = dirname(fileURLToPath(import.meta.url));
const target = 'wasm32-unknown-unknown';
const out = join(root, 'dist', 'package');
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const command = (file, args) => execFileSync(file, args, { cwd: root, stdio: 'inherit' });
command('cargo', ['build', '--locked', '--release', '--target', target]);
const metadata = JSON.parse(execFileSync('cargo', [
  'metadata', '--format-version', '1', '--filter-platform', target, '--locked', '--offline',
], { cwd: root, encoding: 'utf8', maxBuffer: 8 * 1024 * 1024 }));

// Preserve the exact upstream license bytes, deduplicating by content.
const texts = new Map();
const notes = ['Third-party Rust notices for ' + target + '\n'];
for (const pkg of metadata.packages.filter(p => p.source)) {
  const dir = dirname(pkg.manifest_path);
  const names = readdirSync(dir, { withFileTypes: true })
    .filter(f => f.isFile() && /^(LICENSE|COPYING|NOTICE)/i.test(f.name)).map(f => f.name).sort();
  if (!names.length) throw new Error('Missing license files for ' + pkg.name);
  notes.push(pkg.name + ' ' + pkg.version + ' [' + pkg.license + ']');
  for (const name of names) {
    const bytes = readFileSync(join(dir, name));
    const digest = sha(bytes);
    texts.set(digest, bytes);
    notes.push('  ' + name + ' sha256 ' + digest);
  }
}
const notices = [Buffer.from(notes.join('\n') + '\n')];
for (const [digest, bytes] of texts) {
  notices.push(Buffer.from('\n--- BEGIN sha256 ' + digest + ' ---\n'), bytes,
    Buffer.from('\n--- END sha256 ' + digest + ' ---\n'));
}

mkdirSync(out, { recursive: true });
const files = ['index.mjs', 'index.d.mts', 'README.md', 'LICENSE', 'NOTICE', 'LICENSE-DATA.md'];
for (const name of files) {
  copyFileSync(resolve(root, name === 'NOTICE' || name.startsWith('LICENSE') ? '../..' : '.', name), join(out, name));
}
copyFileSync(join(metadata.target_directory, target, 'release', 'virgostars_events_wasm.wasm'), join(out, 'events.wasm'));
writeFileSync(join(out, 'THIRD_PARTY_RUST.txt'), Buffer.concat(notices));
files.push('events.wasm', 'THIRD_PARTY_RUST.txt');
writeFileSync(join(out, 'SHA256SUMS'), files.map(name => sha(readFileSync(join(out, name))) + '  ' + name + '\n').join(''));
files.push('SHA256SUMS');

command(process.execPath, ['--test', 'test/catalog.test.mjs']);
const version = JSON.parse(readFileSync(join(root, '../event-node/package.json'))).version;
const archive = join(root, 'dist', 'vs-event-ephemeris-wasm-' + version + '.tar.gz');
command('tar', ['-czf', archive, '-C', out, ...files]);
console.log(sha(readFileSync(archive)), archive);
