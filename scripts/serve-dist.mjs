// SPA static server for the built client, used by the Playwright run and local review.
// Serves gzip like the production edge, so Lighthouse numbers are comparable.
import { createReadStream, existsSync, readFileSync, statSync } from 'node:fs'
import { createServer } from 'node:http'
import { extname, join, normalize } from 'node:path'
import { gzipSync } from 'node:zlib'

const root = process.argv[2] ?? 'dist/client'
const port = Number(process.argv[3] ?? 5191)

const types = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.woff2': 'font/woff2',
  '.json': 'application/json',
}

const compressible = /^(text\/|application\/(json|javascript)|image\/svg)/
const cache = new Map()

const send = (req, res, file) => {
  const type = types[extname(file)] ?? 'application/octet-stream'
  if (compressible.test(type) && /gzip/.test(req.headers['accept-encoding'] ?? '')) {
    // index.html changes on every build, so its gzip copy is keyed by mtime.
    const key = `${file}:${statSync(file).mtimeMs}`
    let body = cache.get(key)
    if (!body) {
      body = gzipSync(readFileSync(file))
      cache.set(key, body)
    }
    res.writeHead(200, { 'content-type': type, 'content-encoding': 'gzip', vary: 'accept-encoding', 'content-length': body.length })
    res.end(body)
    return
  }
  res.writeHead(200, { 'content-type': type })
  createReadStream(file).pipe(res)
}

createServer((req, res) => {
  const path = decodeURIComponent(new URL(req.url ?? '/', 'http://localhost').pathname)
  const file = normalize(join(root, path))
  if (file.startsWith(normalize(root)) && existsSync(file) && statSync(file).isFile()) return send(req, res, file)
  if (path.startsWith('/assets/')) {
    res.writeHead(404).end('not found')
    return
  }
  send(req, res, join(root, 'index.html'))
}).listen(port, '127.0.0.1', () => console.log(`serving ${root} on http://127.0.0.1:${port}`))
