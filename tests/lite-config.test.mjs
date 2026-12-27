import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {runtimeEnvironment} from '../container/config.mjs';

test('private setup remains closed unless explicitly bootstrapped', () => {
  const data = fs.mkdtempSync(path.join(os.tmpdir(), 'kk-config-'));
  try {
    assert.throws(() => runtimeEnvironment({BUCKYOS_DATA_DIR: data}));
    const dir = path.join(data, '.buckyos');
    const file = path.join(dir, 'instance.json');
    fs.mkdirSync(dir, {mode: 0o700});
    const config = {version: 1, secret: 'a'.repeat(64), origin: 'https://lite.example.invalid', phase: 'bootstrap'};
    const write = () => fs.writeFileSync(file, JSON.stringify(config), {mode: 0o600});
    write();
    assert.throws(() => runtimeEnvironment({BUCKYOS_DATA_DIR: data}));
    let result = runtimeEnvironment({BUCKYOS_DATA_DIR: data, KK_PRIVATE_BOOTSTRAP: '1'});
    assert.equal(result.DISABLE_SIGNUPS, 'false');
    config.phase = 'closing'; write();
    result = runtimeEnvironment({BUCKYOS_DATA_DIR: data, KK_PRIVATE_BOOTSTRAP: '1', MEILI_ADDR: 'unexpected', BROWSER_WEB_URL: 'unexpected'});
    assert.equal(result.DISABLE_SIGNUPS, 'true');
    assert.equal(result.OCR_LANGS, '');
    assert.equal(result.S6_KEEP_ENV, '1');
    assert.equal(result.MEILI_ADDR, undefined);
    assert.equal(result.BROWSER_WEB_URL, undefined);
    config.origin = 'https://secret@example.invalid'; write();
    assert.throws(() => runtimeEnvironment({BUCKYOS_DATA_DIR: data}));
    config.origin = 'https://lite.example.invalid'; write();
    fs.chmodSync(file, 0o644);
    assert.throws(() => runtimeEnvironment({BUCKYOS_DATA_DIR: data}));
    fs.chmodSync(file, 0o600);
    fs.renameSync(file, file + '.real');
    fs.symlinkSync(file + '.real', file);
    assert.throws(() => runtimeEnvironment({BUCKYOS_DATA_DIR: data}));
  } finally {
    fs.rmSync(data, {recursive: true, force: true});
  }
});
