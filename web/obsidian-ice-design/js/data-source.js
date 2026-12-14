// Where the catalog comes from: the API first, then the last good copy in this browser, then the snapshot file
// shipped with the site. The page never goes blank because the API is down.
//   const { data, source } = await loadCatalog();   // source: 'api' | 'cache' | 'snapshot'

export const CACHE_KEY = 'jb_catalog_v1';
const LIST_KEYS = [
  'highlights',
  'masters',
  'workCategories',
  'works',
  'bundles',
  'hairTypes',
  'shopCategories',
  'shopCollections',
  'products',
  'courses',
];

export function isCatalog(data) {
  return Boolean(
    data &&
      typeof data === 'object' &&
      data.salon &&
      typeof data.salon === 'object' &&
      LIST_KEYS.every((k) => Array.isArray(data[k]))
  );
}

async function fetchJson(url, timeoutMs) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    const res = await fetch(url, { signal: ctrl.signal, headers: { Accept: 'application/json' } });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    if (!isCatalog(data)) throw new Error('malformed catalog');
    return data;
  } finally {
    clearTimeout(timer);
  }
}

function readCache() {
  try {
    const saved = JSON.parse(localStorage.getItem(CACHE_KEY) || 'null');
    return saved && isCatalog(saved.data) ? saved.data : null;
  } catch {
    return null;
  }
}

function writeCache(data) {
  try {
    localStorage.setItem(CACHE_KEY, JSON.stringify({ version: data.version || null, savedAt: Date.now(), data }));
  } catch {
    // storage full or blocked: the page still works, only the offline copy is missing
  }
}

export async function loadCatalog({ timeoutMs = 4000 } = {}) {
  try {
    const data = await fetchJson('/api/catalog', timeoutMs);
    writeCache(data);
    return { data, source: 'api' };
  } catch {
    // API down, slow or wrong: fall through
  }
  const cached = readCache();
  if (cached) return { data: cached, source: 'cache' };
  const data = await fetchJson('./data/catalog.snapshot.json', timeoutMs * 2);
  return { data, source: 'snapshot' };
}
