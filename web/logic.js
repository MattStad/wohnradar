// Reine Funktionen ohne Seite, damit sie sich testen lassen.
export const EMPTY = { deal: 'rent', price: '', size: '', rooms: '', district: '', balcony: false, nofee: false, special: false, sort: 'score' };

export function filterListings(listings, f, hidden = new Set()) {
  const price = Number(f.price) || Infinity, size = Number(f.size) || 0, rooms = Number(f.rooms) || 0;
  return listings.filter((x) => x.deal === f.deal && !hidden.has(x.id)
    && x.price <= price && x.size >= size
    && (!rooms || (x.rooms ?? 0) >= rooms)
    && (!f.district || x.zip === f.district
      || (f.district === 'wien' && x.zip.startsWith('1')) || (f.district === 'umgebung' && !x.zip.startsWith('1')))
    && (!f.balcony || x.features.includes('outdoor'))
    && (!f.nofee || x.features.includes('nofee'))
    && (f.special || !x.special));
}

const ORDER = {
  score: (a, b) => b.top - a.top || b.score - a.score,
  new: (a, b) => b.first.localeCompare(a.first) || b.score - a.score,
  price: (a, b) => a.price - b.price,
  ppsqm: (a, b) => a.price / a.size - b.price / b.size,
  size: (a, b) => b.size - a.size,
};
export const sortListings = (listings, mode) => [...listings].sort(ORDER[mode] ?? ORDER.score);

// Neue Top-Angebote. Sind es zu wenige für eine Reihe, mit den besten älteren auffüllen.
export function highlights(listings, count = 6) {
  const top = sortListings(listings.filter((x) => x.top), 'score');
  const fresh = top.filter((x) => x.new);
  return { fresh: fresh.length >= count, rows: [...fresh, ...top.filter((x) => !x.new)].slice(0, count) };
}

export const scoreLabel = (x) => (x.special ? 'Sonderfall' : x.top ? 'Top' : x.score >= 60 ? 'Gut' : x.score >= 45 ? 'Okay' : 'Schwach');

export function diffText(x) {
  const percent = Math.round(Math.abs(x.diff) * 100);
  if (percent < 3) return 'Üblicher Preis';
  return `${percent} % ${x.diff < 0 ? 'unter' : 'über'} dem Üblichen${x.reliable ? '' : ' (unsicher)'}`;
}

export function seenText(last, generated) {
  const days = Math.round((Date.parse(generated.slice(0, 10)) - Date.parse(last)) / 86_400_000);
  return days <= 0 ? 'heute gesehen' : days === 1 ? 'gestern zuletzt gesehen' : `vor ${days} Tagen zuletzt gesehen`;
}
