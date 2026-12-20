// Aufbau: 16 Byte Salz, 12 Byte IV, danach AES-256-GCM über gzip-Daten. Schlüssel per PBKDF2 aus dem Passwort.
const ITERATIONS = 600_000;

async function key(password, salt) {
  const raw = await crypto.subtle.importKey('raw', new TextEncoder().encode(password), 'PBKDF2', false, ['deriveKey']);
  return crypto.subtle.deriveKey({ name: 'PBKDF2', hash: 'SHA-256', salt, iterations: ITERATIONS }, raw,
    { name: 'AES-GCM', length: 256 }, false, ['encrypt', 'decrypt']);
}

async function pipe(bytes, transform) {
  return new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(transform)).arrayBuffer());
}

export async function encrypt(bytes, password) {
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const packed = await pipe(bytes, new CompressionStream('gzip'));
  const body = new Uint8Array(await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, await key(password, salt), packed));
  const out = new Uint8Array(28 + body.length);
  out.set(salt); out.set(iv, 16); out.set(body, 28);
  return out;
}

// Wirft einen Fehler, wenn das Passwort falsch ist oder die Datei verändert wurde.
export async function decrypt(bytes, password) {
  const salt = bytes.slice(0, 16), iv = bytes.slice(16, 28);
  const packed = await crypto.subtle.decrypt({ name: 'AES-GCM', iv }, await key(password, salt), bytes.slice(28));
  return pipe(new Uint8Array(packed), new DecompressionStream('gzip'));
}
