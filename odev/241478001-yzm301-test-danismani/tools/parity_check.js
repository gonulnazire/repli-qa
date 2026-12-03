// -*- coding: utf-8 -*-
/**
 * Parite ölçümü — terminalden.
 *
 * Sayfadaki "Parite testini kos" dugmesi ayni karsilastirmayi yapar; bu betik
 * onu TARAYICISIZ ve otomatiklestirilebilir hale getirir. Gerekce: paritenin
 * tuttugu, ancak birisi sayfayi acip dugmeye bastiginda bilinen bir sey
 * olmamalidir. Burada tek komut, cikis kodu ve ozet var.
 *
 * `src/router.js` bir tarayici betigidir (`window`'a yazar, `performance`
 * kullanir). Node'da calistirmak icin ayri bir `vm` baglaminda, sahte bir
 * `window` ile yuklenir — dosya KOPYALANMAZ, oldugu gibi okunur.
 *
 * Kullanim (bu klasorden):
 *
 *     node tools/parity_check.js
 *
 * Cikis kodu 0 = parite tam, 1 = sapma var (ya da fixture eskimis).
 */

'use strict';

const fs = require('fs');
const path = require('path');
const vm = require('vm');

const HERE = path.resolve(__dirname, '..');
const read = (rel) => JSON.parse(fs.readFileSync(path.join(HERE, rel), 'utf8'));

function loadRouterFactory() {
  const source = fs.readFileSync(path.join(HERE, 'src', 'router.js'), 'utf8');
  const sandbox = { window: {}, performance, console };
  vm.runInNewContext(source, sandbox, { filename: 'src/router.js' });
  if (typeof sandbox.window.createRouter !== 'function') {
    throw new Error('src/router.js `window.createRouter` tanimlamadi');
  }
  return sandbox.window.createRouter;
}

function main() {
  const rules = read('data/rules.json');
  const catalog = read('data/catalog.json');
  const fixture = read('data/golden_expected.json');

  const router = loadRouterFactory()(rules, catalog);
  const fields = fixture.compared_fields;

  const mismatches = [];
  for (const expected of fixture.cases) {
    const got = router.route(expected.query);
    for (const field of fields) {
      if (got[field] !== expected[field]) {
        mismatches.push({ id: expected.id, field, py: expected[field], js: got[field] });
      }
    }
  }

  const total = fixture.cases.length;
  const failed = new Set(mismatches.map((m) => m.id)).size;

  if (!mismatches.length) {
    console.log(`[OK] parite ${total}/${total} — karsilastirilan alanlar: ${fields.join(', ')}`);
    return 0;
  }

  console.log(`[HATA] parite ${total - failed}/${total} — ${mismatches.length} alan sapmasi:`);
  for (const m of mismatches) {
    console.log(`  ${m.id}.${m.field}: python=${JSON.stringify(m.py)} js=${JSON.stringify(m.js)}`);
  }
  console.log('\nFixture eskimis olabilir: python3 tools/export_golden_expected.py');
  return 1;
}

process.exit(main());
