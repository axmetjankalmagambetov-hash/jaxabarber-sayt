// URL allow-list for every href/src that comes from data. Same rules as server/jaxa_api/security.py safe_url().
// Allowed: same-site paths ('./x', '/x', not '//x'), in-page anchors ('#masters'), https: on an allowed host.
// Everything else (javascript:, data:, http:, //host, whitespace or control-character tricks) gives null.

// eslint-disable-next-line no-control-regex
const CONTROL = /[\u0000-\u0020\u007f\\]/;
const FRAGMENT = /^#[A-Za-z][\w-]*$/;

export function safeUrl(url, { allowHosts = ['t.me'] } = {}) {
  if (typeof url !== 'string' || !url || CONTROL.test(url)) return null;
  if (url.startsWith('./') || (url.startsWith('/') && !url.startsWith('//'))) return url;
  if (url.startsWith('#')) return FRAGMENT.test(url) ? url : null;
  let parsed;
  try {
    parsed = new URL(url);
  } catch {
    return null;
  }
  const hosts = allowHosts.filter(Boolean).map((h) => h.toLowerCase());
  if (
    parsed.protocol === 'https:' &&
    hosts.includes(parsed.hostname.toLowerCase()) &&
    !parsed.username &&
    !parsed.password &&
    (parsed.port === '' || parsed.port === '443')
  ) {
    return url;
  }
  return null;
}
