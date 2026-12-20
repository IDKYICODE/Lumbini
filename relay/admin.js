// Design admin API: the finish catalogue, texture uploads and per-client presentations (which options a client may
// pick in the tour). Data lives in relay/data/ (git-ignored: client names and designs are private).
//   admin (this machine, or header x-admin-key = ADMIN_PASSWORD):  GET/PUT /api/catalog, POST /api/upload,
//                                                                  GET /api/sets, PUT/DELETE /api/sets/:code
//   public (the tour, by code):  GET /api/sets/:code (only that client's options), POST /api/sets/:code/picks,
//                                GET /data/tex/<file>, GET /api/info
const fs = require('fs'), path = require('path'), os = require('os'), crypto = require('crypto');

const DIR = path.join(__dirname, 'data'), TEX = path.join(DIR, 'tex');
const CAT = path.join(DIR, 'catalog.json'), SETS = path.join(DIR, 'sets.json'), SEED = path.join(__dirname, 'catalog.seed.json');
fs.mkdirSync(TEX, { recursive: true });
const load = (f, d) => { try { return JSON.parse(fs.readFileSync(f, 'utf8')); } catch { return d; } };
const save = (f, o) => { fs.writeFileSync(f + '.tmp', JSON.stringify(o, null, 1)); fs.renameSync(f + '.tmp', f); };
function catalog() { if (!fs.existsSync(CAT)) save(CAT, load(SEED, { surfaces: [], items: [] })); return load(CAT, { surfaces: [], items: [] }); }
const sets = () => load(SETS, {});

const LOOP = new Set(['127.0.0.1', '::1', '::ffff:127.0.0.1']);
function isAdmin(req) {
  if (LOOP.has(req.socket.remoteAddress) && !req.headers['x-forwarded-for']) return true;          // this computer
  const k = process.env.ADMIN_PASSWORD, h = String(req.headers['x-admin-key'] || '');
  return !!k && h.length === k.length && crypto.timingSafeEqual(Buffer.from(h), Buffer.from(k));
}
const PRIVATE = /^https?:\/\/(localhost|127\.0\.0\.1|10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+)(:\d+)?$/;
function cors(req, okOrigin) {
  const o = req.headers.origin || '';
  return o && (PRIVATE.test(o) || okOrigin(o)) ? { 'access-control-allow-origin': o, vary: 'origin' } : {};
}
function body(req, max) {
  return new Promise((ok, bad) => {
    const parts = []; let n = 0;
    req.on('data', (c) => { n += c.length; if (n > max) { bad(new Error('too big')); req.destroy(); } else parts.push(c); });
    req.on('end', () => ok(Buffer.concat(parts))); req.on('error', bad);
  });
}
const lan = () => Object.values(os.networkInterfaces()).flat().filter((i) => i && i.family === 'IPv4' && !i.internal).map((i) => i.address);

// ---- validation: only well-formed items and sets are stored
const HEX = /^#[0-9a-fA-F]{6}$/, TEXP = /^(assets\/tex\/[\w.-]+\.(jpg|png)|\/data\/tex\/[a-f0-9]{16}\.(jpg|png))$/;
function cleanItem(it, keys) {
  const s = (v, n) => String(v == null ? '' : v).slice(0, n);
  const kind = it.kind === 'texture' ? 'texture' : 'color';
  const out = { id: s(it.id, 40).replace(/[^\w-]/g, '') || crypto.randomBytes(4).toString('hex'), name: s(it.name, 60).trim() || 'Untitled', kind,
    color: HEX.test(it.color) ? it.color : (kind === 'color' ? '#FFFFFF' : ''), tex: '', tileCm: [100, 100], gloss: null,
    surfaces: (Array.isArray(it.surfaces) ? it.surfaces : []).filter((k) => keys.includes(k)) };
  if (kind === 'texture') {
    if (!TEXP.test(it.tex || '')) return null;
    out.tex = it.tex;
    const t = Array.isArray(it.tileCm) ? it.tileCm : [it.tileCm, it.tileCm];
    out.tileCm = [0, 1].map((i) => Math.min(1000, Math.max(5, Number(t[i]) || 100)));
  }
  if (it.gloss != null && it.gloss !== '') out.gloss = Math.min(1, Math.max(0, Number(it.gloss) || 0));
  return out;
}
function cleanSet(code, v, cat) {
  const ids = new Set(cat.items.map((i) => i.id)), surf = {};
  for (const s of cat.surfaces) {
    const x = (v.surfaces || {})[s.key] || {};
    const items = (Array.isArray(x.items) ? x.items : []).filter((i) => ids.has(i));
    const original = x.original !== false;
    let first = x.first === 'original' || items.includes(x.first) ? x.first : (original ? 'original' : items[0] || 'original');
    surf[s.key] = { items, original, first };
  }
  const hide = [...new Set((Array.isArray(v.hide) ? v.hide : []).filter((h) => typeof h === 'string' && /^[a-z0-9_]{1,24}\.[1-9]$/.test(h)))].slice(0, 64);      // furniture choices this client does not see
  return { code, client: String(v.client || '').slice(0, 80), created: v.created || Date.now(), updated: Date.now(), surfaces: surf, hide, picks: v.picks || {} };
}
// what the tour gets for a code: only that client's options, with the item details resolved
function resolved(set, cat) {
  const byId = Object.fromEntries(cat.items.map((i) => [i.id, i])), surfaces = {};
  for (const s of cat.surfaces) {
    const x = set.surfaces[s.key]; if (!x) continue;
    surfaces[s.key] = { label: s.label, original: x.original, first: x.first, items: x.items.map((id) => byId[id]).filter(Boolean) };
  }
  return { code: set.code, client: set.client, surfaces, hide: set.hide || [], picks: set.picks || {}, updated: set.updated };
}
const codeFor = (client, have) => {
  const base = String(client || 'CLIENT').toUpperCase().replace(/[^A-Z0-9]+/g, '').slice(0, 10) || 'CLIENT';
  let c; do c = base + '-' + (1000 + Math.floor(Math.random() * 9000)); while (have[c]); return c;
};

// returns true when it handled the request
function handle(req, res, okOrigin) {
  const url = new URL(req.url, 'http://x'), p = url.pathname;
  if (!p.startsWith('/api/') && !p.startsWith('/data/')) return false;
  const h = cors(req, okOrigin);
  const json = (code, o) => { res.writeHead(code, { 'content-type': 'application/json', 'cache-control': 'no-store', ...h }); res.end(JSON.stringify(o)); };
  if (req.method === 'OPTIONS') { res.writeHead(204, { ...h, 'access-control-allow-methods': 'GET,PUT,POST,DELETE', 'access-control-allow-headers': 'content-type,x-admin-key' }); res.end(); return true; }
  const admin = isAdmin(req), deny = () => json(403, { error: 'admin only' });
  (async () => {
    // texture files (public: the tour loads them)
    let m = /^\/data\/tex\/([a-f0-9]{16}\.(jpg|png))$/.exec(p);
    if (m && req.method === 'GET') {
      const f = path.join(TEX, m[1]);
      if (!fs.existsSync(f)) return json(404, { error: 'no such texture' });
      res.writeHead(200, { 'content-type': m[2] === 'png' ? 'image/png' : 'image/jpeg', 'cache-control': 'public, max-age=31536000, immutable', 'access-control-allow-origin': '*' });
      return fs.createReadStream(f).pipe(res);
    }
    if (p === '/api/info') return json(200, { admin, lan: lan() });
    if (p === '/api/catalog') {
      if (!admin) return deny();
      if (req.method === 'GET') return json(200, catalog());
      if (req.method === 'PUT') {
        const v = JSON.parse((await body(req, 2e6)).toString('utf8')), cat = catalog(), keys = cat.surfaces.map((s) => s.key);
        const items = (v.items || []).map((i) => cleanItem(i, keys)).filter(Boolean);
        const seen = new Set(); items.forEach((i) => { while (seen.has(i.id)) i.id += 'x'; seen.add(i.id); });
        save(CAT, { surfaces: cat.surfaces, items }); return json(200, { ok: true, count: items.length });
      }
    }
    if (p === '/api/upload' && req.method === 'POST') {
      if (!admin) return deny();
      const type = String(req.headers['content-type'] || ''), ext = type === 'image/png' ? 'png' : type === 'image/jpeg' ? 'jpg' : null;
      if (!ext) return json(415, { error: 'jpg or png only' });
      const buf = await body(req, 12e6);
      const okMagic = ext === 'png' ? buf.slice(0, 4).equals(Buffer.from([0x89, 0x50, 0x4e, 0x47])) : buf[0] === 0xff && buf[1] === 0xd8;
      if (!okMagic) return json(415, { error: 'not an image' });
      const name = crypto.randomBytes(8).toString('hex') + '.' + ext;
      fs.writeFileSync(path.join(TEX, name), buf); return json(200, { tex: '/data/tex/' + name });
    }
    if (p === '/api/sets') {
      if (!admin) return deny();
      if (req.method === 'GET') return json(200, Object.values(sets()).map((s) => ({ code: s.code, client: s.client, updated: s.updated })).sort((a, b) => b.updated - a.updated));
      if (req.method === 'POST') {                          // new presentation
        const v = JSON.parse((await body(req, 2e5)).toString('utf8') || '{}'), all = sets(), cat = catalog();
        const code = codeFor(v.client, all);
        const start = {};                                    // every library option ticked to begin with: the designer unticks what the client should not see
        (cat.surfaces || []).forEach((sf) => { start[sf.key] = { items: cat.items.filter((i) => (i.surfaces || []).includes(sf.key)).map((i) => i.id), original: true, first: 'original' }; });
        all[code] = cleanSet(code, { client: v.client, surfaces: start }, cat); save(SETS, all); return json(200, all[code]);
      }
    }
    m = /^\/api\/sets\/([A-Z0-9]{1,10}-\d{4})(\/picks)?$/.exec(p);
    if (m) {
      const code = m[1], all = sets(), cur = all[code];
      if (m[2]) {                                            // the tour reports what the client has chosen (only options of this set)
        if (req.method !== 'POST' || !cur) return json(404, { error: 'no such presentation' });
        const v = JSON.parse((await body(req, 2e4)).toString('utf8') || '{}'), picks = {};
        for (const [k, id] of Object.entries(v.picks || {})) {
          const x = cur.surfaces[k]; if (x && (id === 'original' || x.items.includes(id))) picks[k] = id;
          const f = /^f_([a-z0-9_]{1,24})$/.exec(k); if (f && Number.isInteger(id) && id >= 1 && id <= 9 && !(cur.hide || []).includes(f[1] + '.' + id)) picks[k] = id;      // furniture choice
        }
        cur.picks = picks; cur.picked = Date.now(); save(SETS, all); return json(200, { ok: true });
      }
      if (req.method === 'GET') return cur ? json(200, { ...resolved(cur, catalog()), picked: cur.picked || null }) : json(404, { error: 'no such presentation' });
      if (!admin) return deny();
      if (req.method === 'PUT') {
        if (!cur) return json(404, { error: 'no such presentation' });
        const v = JSON.parse((await body(req, 2e5)).toString('utf8')); all[code] = { ...cleanSet(code, { ...v, created: cur.created, picks: cur.picks }, catalog()), picked: cur.picked };
        save(SETS, all); return json(200, all[code]);
      }
      if (req.method === 'DELETE') { delete all[code]; save(SETS, all); return json(200, { ok: true }); }
    }
    return json(404, { error: 'not found' });
  })().catch((e) => { console.error('[admin]', e.message); try { json(e.message === 'too big' ? 413 : 400, { error: e.message === 'too big' ? 'too big' : 'bad request' }); } catch {} });
  return true;
}
module.exports = { handle };
