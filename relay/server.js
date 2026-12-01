// Guided-tour relay: pairs one guide (laptop) with one client (phone in the headset) by a short code and passes
// their messages through unchanged. Nothing is stored. node server.js  (PORT env, default 8091)
const http = require('http');
const { WebSocketServer } = require('ws');

const rooms = new Map();                       // code -> { guide, client }
const other = (role) => (role === 'guide' ? 'client' : 'guide');
const send = (ws, m) => { if (ws && ws.readyState === 1) ws.send(JSON.stringify(m)); };

// ---- the voice guide: mints a single-use, short-lived Gemini Live token. The API key stays here (env GEMINI_API_KEY,
// or a local relay/.env that is never committed); the browser only ever sees the token.
const fs = require('fs'), path = require('path');
try {
  for (const line of fs.readFileSync(path.join(__dirname, '.env'), 'utf8').split(/\r?\n/)) {
    const m = /^\s*([A-Z_][A-Z0-9_]*)\s*=\s*(.*?)\s*$/.exec(line);
    if (m && !process.env[m[1]]) process.env[m[1]] = m[2].replace(/^["']|["']$/g, '');
  }
} catch { /* no local .env: use the host's environment */ }
const LIVE_MODEL = process.env.GEMINI_LIVE_MODEL || 'gemini-3.8-live';
const ORIGINS = (process.env.ALLOW_ORIGINS || 'http://127.0.0.1:8090,http://localhost:8090,.onrender.com').split(',').map((s) => s.trim()).filter(Boolean);
const okOrigin = (o) => !!o && ORIGINS.some((a) => (a.startsWith('.') ? new URL(o).hostname.endsWith(a) : o === a));
const minted = new Map();                       // ip -> timestamps of tokens handed out in the last hour
function allow(ip) {
  const now = Date.now(), list = (minted.get(ip) || []).filter((t) => now - t < 3600e3);
  if (list.length >= Number(process.env.TOKENS_PER_HOUR || 8)) { minted.set(ip, list); return false; }
  list.push(now); minted.set(ip, list); return true;
}
async function mintToken() {
  const now = Date.now();
  const r = await fetch('https://generativelanguage.googleapis.com/v1beta/auth_tokens', {
    method: 'POST',
    headers: { 'content-type': 'application/json', 'x-goog-api-key': process.env.GEMINI_API_KEY },
    body: JSON.stringify({
      uses: 1,
      expireTime: new Date(now + 15 * 60e3).toISOString(),          // a conversation lasts at most 15 minutes
      newSessionExpireTime: new Date(now + 2 * 60e3).toISOString(), // and must start within 2
      bidiGenerateContentSetup: { model: 'models/' + LIVE_MODEL, generationConfig: { responseModalities: ['AUDIO'] } },  // REST name of the SDK's liveConnectConstraints
      fieldMask: 'model,generationConfig.responseModalities',   // lock only these; without it the token's setup replaces the browser's brief and tools
    }),
  });
  if (!r.ok) throw new Error('token ' + r.status + ' ' + (await r.text()).slice(0, 200));
  const j = await r.json();
  return { token: j.name, model: LIVE_MODEL, expires: now + 15 * 60e3 };
}

// ---- local mode (GUIDE_LLM=ollama): the browser hears and speaks itself; the relay forwards the chat to Ollama.
const LOCAL = (process.env.GUIDE_LLM || '').toLowerCase() === 'ollama';
const OLLAMA = process.env.OLLAMA_URL || 'http://127.0.0.1:11434';
const OLLAMA_MODEL = process.env.OLLAMA_MODEL || 'qwen2.5';
const readBody = (req) => new Promise((ok, bad) => {
  let s = ''; req.on('data', (c) => { s += c; if (s.length > 400e3) { bad(new Error('too big')); req.destroy(); } });
  req.on('end', () => ok(s)); req.on('error', bad);
});

const adminApi = require('./admin');                 // finish catalogue + client presentations (relay/data, git-ignored)
const server = http.createServer(async (req, res) => {
  if (adminApi.handle(req, res, okOrigin)) return;
  const origin = req.headers.origin || '';
  if (req.url.startsWith('/chat')) {
    const cors = okOrigin(origin) ? { 'access-control-allow-origin': origin, vary: 'origin' } : {};
    if (req.method === 'OPTIONS') { res.writeHead(204, { ...cors, 'access-control-allow-methods': 'POST', 'access-control-allow-headers': 'content-type' }); return res.end(); }
    const json = (code, body) => { res.writeHead(code, { 'content-type': 'application/json', 'cache-control': 'no-store', ...cors }); res.end(JSON.stringify(body)); };
    if (!okOrigin(origin)) return json(403, { error: 'origin not allowed' });
    if (!LOCAL || req.method !== 'POST') return json(404, { error: 'local guide off' });
    try {
      const { messages, tools } = JSON.parse(await readBody(req));
      const r = await fetch(OLLAMA + '/api/chat', {
        method: 'POST', headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ model: OLLAMA_MODEL, messages, tools, stream: false, keep_alive: '30m', options: { num_ctx: 8192, temperature: 0.6 } }),
      });
      if (!r.ok) throw new Error('ollama ' + r.status + ' ' + (await r.text()).slice(0, 200));
      return json(200, { message: (await r.json()).message });
    } catch (e) { console.error(e.message); return json(502, { error: 'local guide failed' }); }
  }
  if (req.url.startsWith('/gemini-token')) {
    const cors = okOrigin(origin) ? { 'access-control-allow-origin': origin, vary: 'origin' } : {};
    if (req.method === 'OPTIONS') { res.writeHead(204, { ...cors, 'access-control-allow-methods': 'GET' }); return res.end(); }
    const json = (code, body) => { res.writeHead(code, { 'content-type': 'application/json', 'cache-control': 'no-store', ...cors }); res.end(JSON.stringify(body)); };
    if (!okOrigin(origin)) return json(403, { error: 'origin not allowed' });
    if (LOCAL) return json(200, { local: true, model: OLLAMA_MODEL });
    if (!process.env.GEMINI_API_KEY) return json(503, { error: 'voice guide not configured' });
    const ip = (req.headers['x-forwarded-for'] || req.socket.remoteAddress || '').split(',')[0].trim();
    if (!allow(ip)) return json(429, { error: 'too many conversations, try again later' });
    try { return json(200, await mintToken()); } catch (e) { console.error(e.message); return json(502, { error: 'could not start the voice guide' }); }
  }
  res.writeHead(200, { 'content-type': 'text/plain', 'access-control-allow-origin': '*' });   // health check for Render
  res.end('vana relay ok, rooms ' + rooms.size + ', voice guide ' + (LOCAL ? 'local ' + OLLAMA_MODEL : process.env.GEMINI_API_KEY ? 'on' : 'off'));
});
const wss = new WebSocketServer({ server, maxPayload: 16 * 1024 });

wss.on('connection', (ws) => {
  ws.alive = true; ws.on('pong', () => (ws.alive = true));
  ws.on('message', (data) => {
    let m; try { m = JSON.parse(data); } catch { return; }
    if (m.t === 'hello') {                                  // { t:'hello', role:'guide'|'client', code:'4821' }
      const code = String(m.code || '').replace(/\D/g, '').slice(0, 6), role = m.role === 'guide' ? 'guide' : 'client';
      if (!code) return;
      let r = rooms.get(code); if (!r) rooms.set(code, (r = {}));
      if (r[role] && r[role] !== ws) { send(r[role], { t: 'status', peer: false, replaced: true }); try { r[role].close(4000, 'replaced'); } catch {} }
      r[role] = ws; ws.code = code; ws.role = role;
      const o = r[other(role)];
      send(ws, { t: 'status', peer: !!o }); send(o, { t: 'status', peer: true });
      return;
    }
    const r = rooms.get(ws.code); if (!r) return;
    const o = r[other(ws.role)];
    if (o && o.readyState === 1) o.send(data.toString());
  });
  ws.on('close', () => {
    const r = rooms.get(ws.code); if (!r || r[ws.role] !== ws) return;
    delete r[ws.role];
    const o = r[other(ws.role)];
    if (o) send(o, { t: 'status', peer: false }); else rooms.delete(ws.code);
  });
});
setInterval(() => wss.clients.forEach((ws) => { if (!ws.alive) return ws.terminate(); ws.alive = false; ws.ping(); }), 25000);
server.listen(process.env.PORT || 8091, () => console.log('vana relay on', process.env.PORT || 8091));
