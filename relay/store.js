// Where the catalogue, client presentations and uploaded textures live: files in relay/data on this computer, or Redis
// when REDIS_URL is set (Vercel: its disk is wiped between runs). Redis also links two visitors on different instances.
const fs = require('fs'), path = require('path');
const DIR = path.join(__dirname, 'data'), TEX = path.join(DIR, 'tex'), CAT = path.join(DIR, 'catalog.json'), SETS = path.join(DIR, 'sets.json');
const SEED = path.join(__dirname, 'catalog.seed.json');
const load = (f, d) => { try { return JSON.parse(fs.readFileSync(f, 'utf8')); } catch { return d; } };
const seed = () => load(SEED, { surfaces: [], items: [] });
const REDIS = process.env.REDIS_URL || process.env.KV_URL || '';

let clients = {};
function redis(kind = 'main') {                    // one connection for commands, one for listening
  if (clients[kind]) return clients[kind];
  const c = require('@redis/client').createClient({ url: REDIS, pingInterval: 20000, socket: { connectTimeout: 5000, reconnectStrategy: (n) => (n > 5 ? new Error('redis unreachable') : n * 200) } });
  c.on('error', (e) => console.error('[redis]', e.message));
  c.on('end', () => { delete clients[kind]; });
  return (clients[kind] = c.connect().catch((e) => { delete clients[kind]; throw e; }));
}

const inRedis = {
  async catalog() { const s = await (await redis()).get('catalog'); return s ? JSON.parse(s) : seed(); },
  async saveCatalog(v) { await (await redis()).set('catalog', JSON.stringify(v)); },
  async sets() { return Object.values(await (await redis()).hGetAll('sets')).map((s) => JSON.parse(s)); },
  async set(code) { const s = await (await redis()).hGet('sets', code); return s ? JSON.parse(s) : null; },
  async saveSet(code, v) { await (await redis()).hSet('sets', code, JSON.stringify(v)); },
  async removeSet(code) { await (await redis()).hDel('sets', code); },
  async tex(name) { const s = await (await redis()).get('tex:' + name); return s ? Buffer.from(s, 'base64') : null; },
  async saveTex(name, buf) { await (await redis()).set('tex:' + name, buf.toString('base64')); },
  async count(key, seconds) { const c = await redis(), n = await c.incr(key); if (n === 1) await c.expire(key, seconds); return n; },
};
const save = (f, o) => { fs.mkdirSync(TEX, { recursive: true }); fs.writeFileSync(f + '.tmp', JSON.stringify(o, null, 1)); fs.renameSync(f + '.tmp', f); };
const inFiles = {
  async catalog() { return load(CAT, null) || seed(); },
  async saveCatalog(v) { save(CAT, v); },
  async sets() { return Object.values(load(SETS, {})); },
  async set(code) { return load(SETS, {})[code] || null; },
  async saveSet(code, v) { save(SETS, { ...load(SETS, {}), [code]: v }); },
  async removeSet(code) { const all = load(SETS, {}); delete all[code]; save(SETS, all); },
  async tex(name) { try { return fs.readFileSync(path.join(TEX, name)); } catch { return null; } },
  async saveTex(name, buf) { fs.mkdirSync(TEX, { recursive: true }); fs.writeFileSync(path.join(TEX, name), buf); },
};
module.exports = { ...(REDIS ? inRedis : inFiles), redis: REDIS ? redis : null, ready: !!REDIS || !process.env.VERCEL };
