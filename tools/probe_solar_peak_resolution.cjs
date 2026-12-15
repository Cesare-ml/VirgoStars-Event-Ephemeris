/*
 * SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars. See LICENSE and NOTICE.
 */
'use strict';

// Development-only, with an explicitly supplied local Swiss installation.
const fs = require('node:fs');
const path = require('node:path');
const { swissProvider } = require('./aspect_mvp_scan.cjs');

const [modulePath, kernel] = process.argv.slice(2);
if (!path.isAbsolute(modulePath) || !path.isAbsolute(kernel)) throw Error('expected absolute inputs');
process.env.SE_EPHE_PATH = path.dirname(kernel);
const swiss = require(modulePath);
swiss.swe_set_ephe_path(path.dirname(kernel));
swiss.swe_set_jpl_file(path.basename(kernel));
const apparent = swissProvider(swiss);
if (swiss.SEFLG_NOGDEFL !== 512 || swiss.SE_MARS !== 4 || swiss.SE_URANUS !== 7) {
  throw Error('unexpected Swiss control flags or targets');
}
const flags = swiss.SEFLG_JPLEPH | swiss.SEFLG_SPEED | swiss.SEFLG_NOGDEFL;
const requests = JSON.parse(fs.readFileSync(0, 'utf8'));
if (!Array.isArray(requests) || requests.length !== 105) throw Error('expected 3 x 35 samples');
const samples = requests.map(([jd, id]) => {
  if (!Number.isFinite(jd) || ![4, 7].includes(id)) throw Error('unexpected epoch or target');
  const target = apparent(jd, id);
  const sun = apparent(jd, 0);
  const control = swiss.swe_calc(jd, id, flags);
  if (!control || control.error || control.rflag !== flags ||
      !(control.longitude >= 0 && control.longitude < 360) || !Number.isFinite(control.longitude)) {
    throw Error('invalid no-deflection control or provider fallback');
  }
  return { jd, id, sun: sun.longitude_deg, target: target.longitude_deg, control: control.longitude };
});
console.log(JSON.stringify({version: swiss.swe_version(), samples}));
