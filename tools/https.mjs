// The tour on https for phones and headsets on the home network (browsers give the microphone and VR only to secure pages).
// node tools/https.mjs   (needs tools/serve.py on 8090; relay/server.js on 8091 for the voice guide). One address, one certificate:
// https://<this computer>:8443/ is the tour, /relay/... is the relay. The certificate is made here, kept in build/https, never shared.
import { createServer } from 'https'; import http from 'http'; import os from 'os'; import { execFileSync } from 'child_process';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'fs'; import { fileURLToPath } from 'url';
const dir = fileURLToPath(new URL('../build/https/', import.meta.url)), PORT = 8443; mkdirSync(dir, { recursive: true });
const ips = Object.values(os.networkInterfaces()).flat().filter((i) => i.family === 'IPv4' && !i.address.startsWith('169.254.')).map((i) => i.address);
const names = ['DNS:localhost', ...ips.map((i) => 'IP:' + i)].join(','), was = dir + 'names.txt';
if (!existsSync(dir + 'key.pem') || !existsSync(was) || readFileSync(was, 'utf8') !== names) {            // a new home address needs a new certificate
  execFileSync(process.env.OPENSSL || 'C:/Program Files/Git/mingw64/bin/openssl.exe', ['req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '365', '-keyout', dir + 'key.pem', '-out', dir + 'cert.pem',
    '-subj', '/CN=House tour', '-addext', 'subjectAltName=' + names, '-addext', 'extendedKeyUsage=serverAuth'], { stdio: 'ignore' });
  writeFileSync(was, names);
}
function pass(req) {                                          // which server, which path, which headers
  const relay = /^\/relay(?=[/?]|$)/.test(req.url), headers = { ...req.headers, 'x-forwarded-for': req.socket.remoteAddress };
  // the relay knows the tour as 127.0.0.1:8090: say so only for our own pages, any other site keeps its name and is refused
  // (a page asking its own server sends no origin, only sec-fetch-site)
  if (headers.origin === 'https://' + req.headers.host || (!headers.origin && headers['sec-fetch-site'] === 'same-origin')) headers.origin = 'http://127.0.0.1:8090';
  return { host: '127.0.0.1', port: relay ? 8091 : 8090, method: req.method, path: relay ? req.url.slice(6).replace(/^(?!\/)/, '/') : req.url, headers };
}
const srv = createServer({ key: readFileSync(dir + 'key.pem'), cert: readFileSync(dir + 'cert.pem') }, (req, res) => {
  const up = http.request(pass(req), (r) => { res.writeHead(r.statusCode, r.headers); r.pipe(res); });
  up.on('error', () => { if (!res.headersSent) res.writeHead(502); res.end('not running'); }); res.on('close', () => up.destroy()); req.pipe(up);
});
srv.on('upgrade', (req, sock, head) => {                      // the guided tour's live link
  const up = http.request(pass(req)); sock.on('error', () => up.destroy()); up.on('error', () => sock.destroy());
  up.on('response', () => sock.destroy());
  up.on('upgrade', (r, s, h) => { s.on('error', () => sock.destroy());
    sock.write('HTTP/1.1 101 Switching Protocols\r\n' + Object.entries(r.headers).map(([k, v]) => k + ': ' + v).join('\r\n') + '\r\n\r\n'); if (h.length) sock.write(h); if (head.length) s.write(head); s.pipe(sock); sock.pipe(s); });
  up.end();
});
srv.listen(PORT, '0.0.0.0', () => ips.forEach((i) => console.log(`https://${i}:${PORT}/`)));
