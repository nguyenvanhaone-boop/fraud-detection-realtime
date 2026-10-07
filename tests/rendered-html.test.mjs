import assert from 'node:assert/strict';
import { access, readFile } from 'node:fs/promises';
import test from 'node:test';

const root = new URL('../dist/standalone/', import.meta.url);

// Invoke the built HTTP handler without opening a port, including in sandboxed CI.
test('standalone renders dashboard routes without cloud bindings', async () => {
  await access(new URL('server.js', root));
  const { default: handle } = await import(new URL('dist/server/index.js', root));
  for (const route of ['/', '/transactions', '/alerts', '/alerts/AL-demo', '/metrics', '/audit', '/settings']) {
    const response = await handle(new Request(`http://localhost${route}`, {
      headers: { accept: 'text/html' },
    }));
    assert.equal(response.status, 200, route);
    assert.match(response.headers.get('content-type'), /text\/html/);
    const html = await response.text();
    assert.match(html, /FraudShield/);
    assert.match(html, /Chế độ demo/);
    assert.doesNotMatch(html, /Nguyễn Ngọc Thái|Artifact đã xác minh hash/);
    // A deployable bundle must include its JS/CSS, not only rendered HTML.
    const assets = [...html.matchAll(/(?:src|href)="(\/[^"?]+\.(?:js|css))"/g)];
    assert.ok(assets.length > 0, `No assets on ${route}`);
    for (const [, path] of assets) {
      const bytes = await readFile(new URL(`dist/client${path}`, root));
      assert.ok(bytes.length > 0, path);
    }
  }
  const missing = await handle(new Request('http://localhost/missing-route'));
  assert.equal(missing.status, 404);
});
