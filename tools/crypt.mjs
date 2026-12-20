// Ver- und entschlüsselt Dateien mit einem Passwort. Gleiches Format wie web/crypto.js.
// node tools/crypt.mjs encrypt|decrypt <ein> <aus>     Passwort: Umgebungsvariable RADAR_PASSWORD
import { readFileSync, writeFileSync } from 'node:fs';
import { encrypt, decrypt } from '../web/crypto.js';

const [mode, input, output] = process.argv.slice(2);
const password = process.env.RADAR_PASSWORD ?? '';
if (!['encrypt', 'decrypt'].includes(mode) || !output) throw new Error('Aufruf: crypt.mjs encrypt|decrypt <ein> <aus>');
if (password.length < 12) throw new Error('RADAR_PASSWORD fehlt oder ist kürzer als 12 Zeichen');
const run = mode === 'encrypt' ? encrypt : decrypt;
writeFileSync(output, await run(new Uint8Array(readFileSync(input)), password));
