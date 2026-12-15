/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * See LICENSE, Exhibits A/B and NOTICE; provided AS IS.
 * Attribution: Powered by VirgoStars — https://www.virgostars.it/
 */
// Optional headless browser smoke. No network server or remote requests.
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { basename, dirname, join, resolve } from 'node:path';

const { chromium } = createRequire(import.meta.url)('playwright');
const data = process.env.VSEPH_WASM_DATA;
assert.ok(data, 'set VSEPH_WASM_DATA to the TT catalog parent directory');
const source = readFileSync(new URL('../dist/package/index.mjs', import.meta.url), 'utf8');
const binary = readFileSync(new URL('../dist/package/events.wasm', import.meta.url)).toString('base64');
const browser = await chromium.launch({ headless: true, executablePath: process.env.VSEPH_CHROMIUM });
const temp = resolve(tmpdir());
const dir = mkdtempSync(join(temp, 'vseph-browser-'));
try {
  for (const [catalog, paths] of [
    ['event-mvp', ['manifest.json', '2000.json.gz']],
    ['aspect-mvp', ['manifest.json', 'run.json', '2000.vst']],
  ]) {
    mkdirSync(join(dir, catalog));
    for (const path of paths) copyFileSync(join(data, catalog, path), join(dir, catalog, path));
  }
  if (process.env.VSEPH_WASM_SUPPLEMENT) {
    copyFileSync(process.env.VSEPH_WASM_SUPPLEMENT, join(dir, 'supplement.gz'));
  }
  const page = await browser.newPage({ offline: true });
  page.on('console', message => console.log(message.text()));
  await page.route('https://vseph.test/', route => route.fulfill({
    contentType: 'text/html', body: '<input type="file" webkitdirectory multiple>',
  }));
  await page.goto('https://vseph.test/');
  await page.locator('input').setInputFiles(dir);
  const result = await page.evaluate(async ({ source, binary }) => {
    const script = source + `
      self.onmessage = async ({ data: { files, bytes } }) => {
        try {
          const api = await loadEventWasm(bytes, browserFileSource(files));
          const events = api.openEvents(
            '793de04728c3f9a1bb9855af326e1a5292e6fb51e0023bd0c97ac42b7fa24377',
            { allowUnreviewed: true });
          const aspects = events.openAspects();
          const rows = events.betweenTtJd(2451544.5, 2451575.5, { family: 'lunar_phase' });
          const aspect = aspects.nextTtJd(2451544.5, { bodyA: 'Mars', bodyB: 'Venus' });
          events.close();
          aspects.close();
          const report = { count: rows.events.length, target: aspect.events[0].target_degrees };
          const asset = files.find(file => file.name === 'supplement.gz');
          if (asset) {
            const db = api.openSupplement(new Uint8Array(await asset.arrayBuffer()), { allowUnreviewed: true });
            const scope = { start_jd_tt: -105152.5, end_jd_tt: 3547637.5 };
            report.original = db.query({ ...scope, original_reference_within_limits: false }).events.length;
            report.revised = db.query({ ...scope, kind_changed: true }).events.length;
            report.version = db.info().revision || '1.3.0';
            db.close();
          }
          self.postMessage(report);
        } catch (error) {
          self.postMessage({ error: error.message });
        }
      };`;
    const url = URL.createObjectURL(new Blob([script], { type: 'text/javascript' }));
    const worker = new Worker(url, { type: 'module' });
    try {
      return await new Promise((resolve, reject) => {
        const timer = setTimeout(() => reject(new Error('worker timeout')), 30_000);
        worker.onmessage = ({ data }) => { clearTimeout(timer); resolve(data); };
        worker.onerror = event => reject(new Error(event.message));
        const bytes = Uint8Array.from(atob(binary), ch => ch.charCodeAt(0));
        worker.postMessage({ bytes, files: [...document.querySelector('input').files] }, [bytes.buffer]);
      });
    } finally {
      worker.terminate();
      URL.revokeObjectURL(url);
    }
  }, { source, binary });
  const expected = { count: 4, target: 300 };
  if (process.env.VSEPH_WASM_SUPPLEMENT) {
    assert.ok(['1.3.0', '1.4.0'].includes(result.version), result.error);
    Object.assign(expected, { original: 1765, revised: result.version === '1.4.0' ? 11 : 0, version: result.version });
  }
  assert.deepEqual(result, expected);
  console.log('Offline Chromium worker passed:', browser.version(), result);
} finally {
  await browser.close();
  if (dirname(resolve(dir)) === temp && basename(dir).startsWith('vseph-browser-')) {
    rmSync(dir, { recursive: true, force: true });
  }
}
