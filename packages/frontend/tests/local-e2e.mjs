// Actual browser-side API module using Node's native fetch over loopback.
// Does not simulate a rendered browser or a live LLM.
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';

// The frontend is CRA/Babel; import its actual ESM source without changing
// package.json module semantics or introducing a test-only copy.
const source = await readFile(new URL('../src/apiContract.js', import.meta.url), 'utf8');
const api = await import('data:text/javascript;base64,' + Buffer.from(source).toString('base64'));
const [origin, digest] = process.argv.slice(2);
assert.ok(origin.startsWith('http://127.0.0.1:'));
const endpoint = api.validateEndpoint(origin + '/api/chat', origin);
assert.equal(endpoint, origin + '/api/chat');
const health = await fetch(origin + '/health');
assert.equal((await health.json()).status, 'healthy');
const result = await api.requestChat(fetch, endpoint, 'Example condition fixture');
assert.equal(result.message, 'Synthetic fixture answer [dc25s001.pdf, fixture-c1]');
assert.equal(result.malformedGraph, false);
assert.ok(api.validateGraph(result.graphData));
const graph = result.graphData;
const chunk = graph.nodes.find(n => n.id === 'fixture-c1');
assert.equal(chunk.provenance.document_sha256, digest);
assert.equal(chunk.provenance.page, 1);
assert.match(chunk.text, /not recommended/);
assert.deepEqual(new Set(graph.edges.map(e => e.type)), new Set(['CONTAINS', 'MENTIONS']));
const elements = api.graphElements(graph, endpoint);
assert.equal(elements.length, graph.nodes.length + graph.edges.length);
const rendered = elements.find(e => e.data.record?.id === chunk.id);
assert.equal(rendered.data.record.provenance.document_sha256, digest);
assert.ok(elements.filter(e => e.data.relation === 'MENTIONS').every(e => e.data.record.evidence.length));
const link = api.sourceLink(chunk, graph, endpoint);
assert.equal(link, origin + '/diabetes_care/dc25s001.pdf');
const pdf = await fetch(link);
assert.equal(pdf.status, 200);
assert.equal(pdf.headers.get('content-type'), 'application/pdf');
assert.equal(createHash('sha256').update(Buffer.from(await pdf.arrayBuffer())).digest('hex'), digest);
const noMatch = await api.requestChat(fetch, endpoint, 'unmatched fixture');
assert.equal(noMatch.graphData, null);
assert.match(noMatch.message, /did not yield a source excerpt/);
await assert.rejects(api.requestChat(fetch, endpoint, 'simulate extraction failure'), /model service failed/);
await assert.rejects(api.requestChat(fetch, endpoint, 'simulate generation failure'), /model service failed/);
const invalid = await fetch(endpoint, {method:'POST',headers:{'Content-Type':'application/json'},body:'{"message":""}'});
assert.equal(invalid.status, 400);
const upload = await fetch(origin + '/api/graph/upload', {method:'POST',headers:{'Content-Type':'application/json'},body:'{"nodes":[],"edges":[]}'});
assert.equal(upload.status, 501);
console.log('FRONTEND_HTTP_CONTRACT: PASS');
