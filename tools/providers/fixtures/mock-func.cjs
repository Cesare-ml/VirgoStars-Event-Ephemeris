// SPDX-License-Identifier: CPAL-1.0
// Powered by VirgoStars — https://www.virgostars.it/
// Modification (2026-11-29): include the Chiron test body.
// Modification (2026-11-29): exercise configured ephemeris precedence.
// Test-only stand-in for the *external* private backend's position function.
const swiss = require('swisseph');
module.exports = {
  nomeToIDElementoCeleste: { Sun: 0, Moon: 1, Mars: 4, Chiron: 15,
    ...(process.env.TEST_NO_LUNAR_BASE ? {} : { 'true Node': 11, 'osc. Apogee': 13 }) },
  getPianetiCaseByNomiElCelesti(date, _longitude, _latitude, bodies) {
    if (process.env.TEST_CHECK_EPHE && process.env.SE_EPHE_PATH !== process.env.ASTRODIENST_EPHE_PATH) {
      throw new Error('configured ephemeris path was overridden');
    }
    swiss.swe_calc_ut(0, 0, swiss.SEFLG_SPEED | swiss.SEFLG_SWIEPH);
    if (typeof date !== 'string' || !date.includes(' ')) {
      throw new Error('unexpected UTC date conversion');
    }
    const planets = {};
    for (const body of bodies) {
      planets[body] = { longitude: body === 'Moon' ? 125 : 123, longitudeSpeed: 2 };
    }
    return { planets };
  },
};
