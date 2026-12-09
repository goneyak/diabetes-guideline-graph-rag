// Runtime configuration is trusted deployment configuration, not model data.
const isLoopback = hostname => ['localhost', '127.0.0.1', '[::1]'].includes(hostname);
const text = value => typeof value === 'string' && value.trim().length > 0;

export function validateEndpoint(value, pageHref) {
  if (!text(value)) return null;
  try {
    const endpoint = new URL(value);
    const page = new URL(pageHref);
    if (endpoint.username || endpoint.password || endpoint.search || endpoint.hash ||
        !endpoint.pathname.endsWith('/chat')) return null;
    if (isLoopback(endpoint.hostname)) {
      if (!isLoopback(page.hostname) || !['http:', 'https:'].includes(endpoint.protocol)) return null;
    } else if (endpoint.protocol !== 'https:') return null;
    return endpoint.href;
  } catch {
    return null;
  }
}

export async function loadChatEndpoint(fetcher, pageHref, explicitEndpoint, signal) {
  // An explicit build-time override is intentional. Otherwise require the
  // runtime configuration. Never send questions to a fabricated fallback.
  if (text(explicitEndpoint)) return validateEndpoint(explicitEndpoint, pageHref);
  try {
    const response = await fetcher('/runtime-config.json', { cache: 'no-store', redirect: 'error', signal });
    if (!response.ok) return null;
    const config = await response.json();
    return validateEndpoint(config?.apiEndpoint, pageHref);
  } catch {
    return null;
  }
}

export function validateGraph(data) {
  if (!data || !Array.isArray(data.nodes) || !Array.isArray(data.edges)) return false;
  const ids = new Set();
  for (const node of data.nodes) {
    if (!node || !text(node.id) || ids.has(node.id)) return false;
    ids.add(node.id);
  }
  return data.edges.every(edge => edge && text(edge.type) && ids.has(edge.source) && ids.has(edge.target));
}

export function errorText(status) {
  switch (status) {
    case 400: return 'The question was rejected as invalid.';
    case 413: return 'The question is too long.';
    case 502: return 'The model service failed. No evidence-based answer was produced.';
    case 503: return 'The graph or model service is unavailable. This is not a finding of insufficient clinical evidence.';
    default: return 'The request failed. No answer was produced.';
  }
}

export async function requestChat(fetcher, endpoint, message, signal) {
  const response = await fetcher(endpoint, {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({message}), redirect: 'error', signal
  });
  if (!response.ok) throw new Error(errorText(response.status));
  const data = await response.json();
  if (!text(data?.message)) throw new Error('Invalid chat response: no answer was produced.');
  const malformedGraph = data.graphData != null && !validateGraph(data.graphData);
  return {message: data.message, graphData: malformedGraph ? null : (data.graphData ?? null), malformedGraph};
}

export function sourceLink(node, graph, endpoint) {
  // Only the local API implements the source PDF route. Do not guess a URL
  // from chunk identifiers, or point cloud users at their own localhost.
  try {
    const api = new URL(endpoint);
    if (!isLoopback(api.hostname) || api.pathname !== '/api/chat' ||
        !['http:', 'https:'].includes(api.protocol) || api.username || api.password) return null;
    const docs = new Map(graph.nodes.filter(n => n.type === 'Document').map(n => [n.id, n]));
    let doc;
    if (node.type === 'Document') doc = docs.get(node.id);
    else if (node.type === 'Chunk') {
      const parents = new Set(graph.edges.filter(e => e.type === 'CONTAINS' && e.target === node.id).map(e => e.source));
      if (parents.size !== 1) return null;
      doc = docs.get([...parents][0]);
      if (node.source && node.source !== doc?.source) return null;
    }
    if (!doc || !/^dc25s(?:00[1-9]|01[0-7])\.pdf$/.test(doc.source)) return null;
    return new URL('/diabetes_care/' + doc.source, api.origin).href;
  } catch {
    return null;
  }
}

export function graphElements(graph, endpoint) {
  if (!validateGraph(graph)) return [];
  // Namespace renderer IDs to prevent edge/node collisions while retaining
  // full original node and edge records for inspection.
  return [
    ...graph.nodes.map(n => ({data: {
      id: 'node:' + n.id, record: n,
      label: text(n.name) ? n.name : text(n.text) ? n.text.slice(0, 50) + '…' : n.id,
      url: sourceLink(n, graph, endpoint)
    }})),
    ...graph.edges.map((e, i) => ({data: {
      id: 'edge:' + i, source: 'node:' + e.source, target: 'node:' + e.target,
      relation: e.type, record: e
    }}))
  ];
}
