import { decrypt } from './crypto.js';
import { EMPTY, filterListings, sortListings, highlights, scoreLabel, diffText, seenText } from './logic.js';

const $ = (id) => document.getElementById(id);
const PAGE = 30;
let demo = false; // In der Beispielansicht wird nichts gespeichert.
const store = {
  get(key, fallback) { try { return JSON.parse(localStorage.getItem('wohnradar.' + key)) ?? fallback; } catch { return fallback; } },
  set(key, value) { if (!demo) try { localStorage.setItem('wohnradar.' + key, JSON.stringify(value)); } catch { /* privater Modus */ } },
};
const number = new Intl.NumberFormat('de-AT');
const euro = (v) => `${number.format(v)} €`;

let data;
let view = 'all';
let limit = PAGE;
let filters = { ...EMPTY, ...store.get('filters', {}) };
// Gemerkte Wohnungen werden ganz gespeichert, damit sie bleiben, auch wenn das Inserat verschwindet.
let saved = store.get('saved', {});
let hiddenIds = new Set(store.get('hidden', []));

// ---------- Laden ----------
function show(id) {
  for (const part of ['loading', 'load-error', 'lock', 'app']) $(part).hidden = part !== id;
}

async function load() {
  show('loading');
  try {
    if (location.hostname === 'localhost') { // beim Entwickeln ohne Passwort
      const plain = await fetch('data.json', { cache: 'no-cache' });
      if (plain.ok) return start(await plain.json());
    }
    const response = await fetch('data.enc', { cache: 'no-cache' });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const bytes = new Uint8Array(await response.arrayBuffer());
    const remembered = store.get('password', '');
    if (remembered && await unlock(bytes, remembered)) return;
    show('lock');
    $('lock-password').focus();
    $('lock-form').onsubmit = async (event) => {
      event.preventDefault();
      const button = event.submitter ?? $('lock-form').querySelector('button');
      button.disabled = true;
      $('lock-error').hidden = true;
      const password = $('lock-password').value;
      if (await unlock(bytes, password)) {
        if ($('lock-remember').checked) store.set('password', password);
      } else {
        $('lock-error').textContent = 'Das Passwort stimmt nicht. Versuch es noch einmal.';
        $('lock-error').hidden = false;
        $('lock-password').select();
      }
      button.disabled = false;
    };
  } catch (error) {
    console.error(error);
    show('load-error');
  }
}

async function unlock(bytes, password) {
  let text;
  try { text = new TextDecoder().decode(await decrypt(bytes, password)); } catch { return false; }
  start(JSON.parse(text));
  return true;
}

async function startDemo() {
  show('loading');
  try {
    const response = await fetch('demo.json');
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const example = await response.json();
    demo = true;
    filters = { ...EMPTY };
    saved = {};
    hiddenIds = new Set();
    start(example);
    $('updated').textContent = 'Beispiel mit erfundenen Wohnungen';
  } catch (error) {
    console.error(error);
    show('load-error');
  }
}

// ---------- Aufbau ----------
function start(loaded) {
  data = loaded;
  const when = new Date(data.generated);
  const today = when.toDateString() === new Date().toDateString();
  $('updated').textContent = `Stand: ${today ? 'heute' : when.toLocaleDateString('de-AT', { day: 'numeric', month: 'long' })}, `
    + when.toLocaleTimeString('de-AT', { hour: '2-digit', minute: '2-digit' });
  const places = new Map();
  for (const x of data.listings) if (!x.zip.startsWith('1')) places.set(x.zip, places.get(x.zip) ?? x.place);
  $('f-district').replaceChildren(
    new Option('Wien und Umgebung', ''), new Option('Ganz Wien', 'wien'), new Option('Nur Umgebung', 'umgebung'),
    ...data.districts.map((d) => new Option(d.name, d.zip)),
    ...[...places].sort().map(([zip, place]) => new Option(`${zip} ${place}`, zip)));
  fillForm();
  show('app');
  render();
}

const FIELDS = { price: 'f-price', size: 'f-size', rooms: 'f-rooms', district: 'f-district', sort: 'f-sort' };
const CHECKS = { balcony: 'f-balcony', nofee: 'f-nofee', special: 'f-special' };

function fillForm() {
  document.querySelector(`input[name="deal"][value="${filters.deal}"]`).checked = true;
  for (const [key, id] of Object.entries(FIELDS)) $(id).value = filters[key];
  if ($('f-district').selectedIndex < 0) $('f-district').value = filters.district = '';
  for (const [key, id] of Object.entries(CHECKS)) $(id).checked = filters[key];
  $('f-price').placeholder = filters.deal === 'rent' ? 'z. B. 1000' : 'z. B. 300000';
  $('f-price').step = filters.deal === 'rent' ? 50 : 10000;
}

function readForm() {
  const deal = document.querySelector('input[name="deal"]:checked').value;
  // Der Höchstpreis passt nie für beide Arten, deshalb merkt sich jede ihren eigenen.
  if (deal !== filters.deal) {
    const prices = { ...store.get('prices', {}), [filters.deal]: $('f-price').value };
    store.set('prices', prices);
    $('f-price').value = prices[deal] ?? '';
  }
  filters = { deal };
  for (const [key, id] of Object.entries(FIELDS)) filters[key] = $(id).value;
  for (const [key, id] of Object.entries(CHECKS)) filters[key] = $(id).checked;
  store.set('filters', filters);
  fillForm();
  limit = PAGE;
  render();
}

// ---------- Anzeige ----------
function card(x) {
  const node = $('card').content.firstElementChild.cloneNode(true);
  const part = (name) => node.querySelector('.' + name);
  const set = (name, text) => { part(name).textContent = text; };
  node.dataset.id = x.id;
  node.classList.toggle('is-top', x.top);
  set('c-score', x.score);
  set('c-score-label', scoreLabel(x));
  set('c-title', x.title);
  for (const name of ['c-title', 'c-open']) {
    const link = part(name);
    if (/^https:\/\//.test(x.url)) link.href = x.url;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
  }
  const district = data.districts.find((d) => d.zip === x.zip);
  set('c-place', district ? `${x.zip} Wien, ${district.name.replace(/^\d+\. /, '')}` : `${x.zip} ${x.place}`);
  set('c-price', euro(x.price));
  if (x.deal === 'rent') part('c-price').append(Object.assign(document.createElement('small'), { textContent: ' im Monat' }));
  set('c-size', `${number.format(x.size)} m²`);
  set('c-rooms', x.rooms ? `${number.format(x.rooms)} Zimmer` : 'Zimmer unbekannt');
  const ppsqm = x.price / x.size;
  set('c-ppsqm', `${number.format(x.deal === 'rent' ? Math.round(ppsqm * 10) / 10 : Math.round(ppsqm))} €/m²`);
  set('c-diff', diffText(x));
  part('c-diff').classList.add(!x.reliable || Math.abs(x.diff) < 0.03 || x.diff < -0.45 ? 'is-neutral' : x.diff < 0 ? 'is-good' : 'is-bad');
  const tags = [
    x.special && ['tag-warn', x.special],
    x.diff < -0.45 && ['tag-warn', 'Auffällig billig, prüfen'],
    x.features.includes('renovate') && ['tag-warn', 'Renovieren nötig'],
    x.new && ['tag-new', 'Neu'],
    x.drop < 0 && ['tag-drop', `Preis ${Math.round(-x.drop * 100)} % gesenkt`],
    x.features.includes('outdoor') && ['', 'Balkon oder Garten'],
    x.features.includes('nofee') && ['', 'Provisionsfrei'],
    x.features.includes('new_build') && ['', 'Erstbezug'],
    x.features.includes('furnished') && ['', 'Möbliert'],
  ].filter(Boolean);
  part('c-tags').replaceChildren(...tags.map(([kind, text]) => {
    const tag = document.createElement('span');
    tag.className = `tag ${kind}`.trim();
    tag.textContent = text;
    return tag;
  }));
  part('c-reasons').replaceChildren(...x.reasons.map(([kind, text]) => {
    const item = document.createElement('li');
    item.className = kind;
    item.textContent = text;
    return item;
  }));
  set('c-source', `${x.sources.join(', ')} · ${seenText(x.last, data.generated)}`);
  const save = part('c-save');
  save.setAttribute('aria-pressed', String(Boolean(saved[x.id])));
  save.textContent = saved[x.id] ? 'Gemerkt' : 'Merken';
  return node;
}

function render() {
  for (const tab of document.querySelectorAll('[data-view]')) {
    tab.setAttribute('aria-selected', String(tab.dataset.view === view));
    tab.tabIndex = tab.dataset.view === view ? 0 : -1;
  }
  $('saved-count').textContent = Object.keys(saved).length;
  $('market').hidden = view !== 'market';
  $('list').hidden = $('count').hidden = view === 'market';
  $('filter-box').hidden = view !== 'all';
  if (view === 'market') { $('new-section').hidden = $('more').hidden = $('empty').hidden = true; return renderMarket(); }

  const current = new Map(data.listings.map((x) => [x.id, x]));
  const pool = view === 'saved'
    ? Object.values(saved).map((x) => current.get(x.id) ?? x)
    : filterListings(data.listings, filters, hiddenIds);
  const rows = sortListings(pool, view === 'saved' ? 'score' : filters.sort);

  const best = view === 'all' ? highlights(rows, 3) : { rows: [] };
  const shownAbove = new Set(best.rows.map((x) => x.id));
  $('new-section').hidden = !best.rows.length;
  $('new-title').textContent = best.fresh ? 'Heute neu und gut' : 'Die besten Angebote gerade';
  $('new-list').replaceChildren(...best.rows.map(card));

  $('count').textContent = `${number.format(rows.length)} ${rows.length === 1 ? 'Wohnung' : 'Wohnungen'}`;
  $('list').replaceChildren(...rows.filter((x) => !shownAbove.has(x.id)).slice(0, limit).map(card));
  $('more').hidden = rows.length - shownAbove.size <= limit;
  $('empty').hidden = rows.length > 0;
  const message = $('empty').querySelector('p');
  if (message) message.textContent = view === 'saved' ? 'Du hast noch nichts gemerkt.' : 'Dazu passt gerade keine Wohnung. Lockere die Filter ein wenig.';
  $('empty-reset').hidden = view === 'saved';
}

function renderMarket() {
  const rows = data.districts.filter((d) => d[filters.deal].ppsqm).sort((a, b) => a[filters.deal].ppsqm - b[filters.deal].ppsqm);
  $('market').querySelector('h2').textContent = filters.deal === 'rent' ? 'Mieten in den Bezirken' : 'Kaufpreise in den Bezirken';
  const max = Math.max(...rows.map((d) => d[filters.deal].ppsqm));
  $('market-rows').replaceChildren(...rows.map((d) => {
    const row = $('market-row').content.firstElementChild.cloneNode(true);
    const { ppsqm, n } = d[filters.deal];
    row.querySelector('.m-name').textContent = d.name;
    row.querySelector('.m-ppsqm').textContent = `${number.format(filters.deal === 'rent' ? Math.round(ppsqm * 10) / 10 : Math.round(ppsqm))} €/m²`;
    row.querySelector('.m-bar').style.setProperty('--w', ppsqm / max);
    row.querySelector('.m-count').textContent = number.format(n);
    return row;
  }));
}

// ---------- Bedienung ----------
$('filter-box').open = matchMedia('(min-width: 56rem)').matches;
$('retry').addEventListener('click', load);
$('demo').addEventListener('click', startDemo);
$('filters').addEventListener('submit', (event) => event.preventDefault());
$('filters').addEventListener('input', readForm);
for (const radio of document.querySelectorAll('input[name="deal"]')) radio.addEventListener('change', readForm);
$('more').addEventListener('click', () => { limit += PAGE; render(); });

function reset(event) {
  event.preventDefault();
  filters = { ...EMPTY, deal: filters.deal };
  store.set('filters', filters);
  hiddenIds = new Set();
  store.set('hidden', []);
  limit = PAGE;
  fillForm();
  render();
}
$('f-reset').addEventListener('click', reset);
$('empty-reset').addEventListener('click', reset);

const tabs = [...document.querySelectorAll('[data-view]')];
for (const tab of tabs) {
  tab.addEventListener('click', () => { view = tab.dataset.view; limit = PAGE; render(); });
  tab.addEventListener('keydown', (event) => {
    const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
    if (!step) return;
    const next = tabs[(tabs.indexOf(tab) + step + tabs.length) % tabs.length];
    next.click();
    next.focus();
  });
}

$('app').addEventListener('click', (event) => {
  const button = event.target.closest('.c-save, .c-hide');
  if (!button) return;
  const id = button.closest('.card').dataset.id;
  const box = button.closest('#new-list, #list');
  const position = [...box.children].indexOf(button.closest('.card'));
  if (button.matches('.c-save')) {
    if (saved[id]) delete saved[id];
    else saved[id] = data.listings.find((x) => x.id === id);
    store.set('saved', saved);
  } else {
    hiddenIds.add(id);
    store.set('hidden', [...hiddenIds]);
    if (saved[id]) { delete saved[id]; store.set('saved', saved); }
  }
  const scroll = box.scrollLeft;
  render();
  box.scrollLeft = scroll;
  // Die Karten sind neu: Fokus auf dieselbe Karte setzen, sonst auf die, die nachgerückt ist.
  const target = [...box.children].find((x) => x.dataset.id === id) ?? box.children[position] ?? box.lastElementChild;
  (target?.querySelector(button.matches('.c-save') ? '.c-save' : '.c-hide') ?? $('count')).focus({ preventScroll: true });
});

const links = [['willhaben: Mietwohnungen', 'https://www.willhaben.at/iad/immobilien/mietwohnungen/wien'],
  ['willhaben: Eigentumswohnungen', 'https://www.willhaben.at/iad/immobilien/eigentumswohnung/wien'],
  ['Wohnberatung Wien', 'https://wohnberatung-wien.at/'], ['Immmo', 'https://www.immmo.at/']];
$('links').replaceChildren(...links.map(([text, href]) => Object.assign(document.createElement('a'),
  { textContent: text, href, target: '_blank', rel: 'noopener noreferrer' })));

load();
