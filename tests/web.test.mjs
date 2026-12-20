import test from 'node:test';
import assert from 'node:assert/strict';
import { encrypt, decrypt } from '../web/crypto.js';
import { EMPTY, filterListings, sortListings, highlights, diffText, seenText } from '../web/logic.js';

const flat = (o) => ({ id: 'a', deal: 'rent', price: 900, size: 60, rooms: 2, zip: '1120', features: [], special: '', score: 70, top: false, new: false, diff: -0.1, reliable: true, first: '2026-12-01', ...o });

test('Verschlüsselung: richtiges Passwort öffnet, falsches und veränderte Datei nicht', async () => {
  const text = new TextEncoder().encode('Wohnung in Währing');
  const sealed = await encrypt(text, 'ein langes Passwort');
  assert.equal(new TextDecoder().decode(await decrypt(sealed, 'ein langes Passwort')), 'Wohnung in Währing');
  await assert.rejects(decrypt(sealed, 'falsch'));
  sealed[sealed.length - 1] ^= 1;
  await assert.rejects(decrypt(sealed, 'ein langes Passwort'));
});

test('Filter', () => {
  const rows = [flat({ id: 'a' }), flat({ id: 'b', price: 1500, rooms: 3 }), flat({ id: 'c', zip: '2340', features: ['outdoor'] }),
    flat({ id: 'd', special: 'Tauschwohnung' }), flat({ id: 'e', deal: 'buy' }), flat({ id: 'f', rooms: null })];
  const ids = (f, hidden) => filterListings(rows, { ...EMPTY, ...f }, hidden).map((x) => x.id).join('');
  assert.equal(ids({}), 'abcf');
  assert.equal(ids({ price: '1000' }), 'acf');
  assert.equal(ids({ rooms: '2' }), 'abc');
  assert.equal(ids({ district: 'umgebung' }), 'c');
  assert.equal(ids({ district: 'wien' }), 'abf');
  assert.equal(ids({ district: '1120', special: true }), 'abdf');
  assert.equal(ids({ balcony: true }), 'c');
  assert.equal(ids({ deal: 'buy' }), 'e');
  assert.equal(ids({}, new Set(['a'])), 'bcf');
});

test('Sortierung und Highlights', () => {
  const rows = [flat({ id: 'a', score: 80 }), flat({ id: 'b', score: 75, top: true }), flat({ id: 'c', score: 74, top: true, new: true })];
  assert.deepEqual(sortListings(rows, 'score').map((x) => x.id), ['b', 'c', 'a']);
  assert.deepEqual(highlights(rows, 1), { fresh: true, rows: [rows[2]] });
  assert.deepEqual(highlights(rows, 3), { fresh: false, rows: [rows[2], rows[1]] });
  assert.deepEqual(highlights(rows.slice(0, 2)), { fresh: false, rows: [rows[1]] });
});

test('Texte', () => {
  assert.equal(diffText(flat({ diff: -0.18 })), '18 % unter dem Üblichen');
  assert.equal(diffText(flat({ diff: 0.2, reliable: false })), '20 % über dem Üblichen (unsicher)');
  assert.equal(diffText(flat({ diff: 0.01 })), 'Üblicher Preis');
  assert.equal(seenText('2026-12-20', '2026-12-20T05:30:00+00:00'), 'heute gesehen');
  assert.equal(seenText('2026-12-17', '2026-12-20T05:30:00+00:00'), 'vor 3 Tagen zuletzt gesehen');
});
