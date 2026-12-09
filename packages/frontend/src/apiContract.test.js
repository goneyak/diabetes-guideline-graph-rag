import {validateEndpoint, loadChatEndpoint, requestChat, validateGraph, graphElements, sourceLink} from './apiContract';

const local = 'http://localhost:3000/chat';
const api = 'http://localhost:3001/api/chat';
const hosted = 'https://research.example/chat';
const fixture = {
  nodes: [
    {id:'d', type:'Document', source:'dc25s001.pdf'},
    {id:'c', type:'Chunk', text:'<img src=x onerror=alert(1)>', provenance:{page:4}},
    {id:'m', type:'Disease', name:'Example'}
  ],
  edges: [
    {id:'m', source:'d', target:'c', type:'CONTAINS'},
    {id:'e', source:'c', target:'m', type:'MENTIONS', evidence:[{id:'ev'}]},
    {id:'e2', source:'c', target:'m', type:'MENTIONS', evidence:[{id:'ev2'}]}
  ]
};

test('endpoint allows configured HTTPS or local loopback only on a local page', () => {
  expect(validateEndpoint(api, local)).toBe(api);
  expect(validateEndpoint(api, hosted)).toBeNull();
  expect(validateEndpoint('https://api.example/dev/chat', hosted)).toBe('https://api.example/dev/chat');
  for (const bad of [null, '', 'http://remote.example/chat', 'https://user:pass@remote.example/chat',
    'https://remote.example/chat?token=x', 'https://remote.example/chat#x', 'javascript:alert(1)', 'http://localhost:3001']) {
    expect(validateEndpoint(bad, local)).toBeNull();
  }
});

test('missing config fails closed and explicit endpoint takes precedence', async () => {
  const fetcher = jest.fn().mockResolvedValue({ok:false});
  expect(await loadChatEndpoint(fetcher, local, '')).toBeNull();
  expect(await loadChatEndpoint(fetcher, local, api)).toBe(api);
  expect(fetcher).toHaveBeenCalledTimes(1);
  fetcher.mockResolvedValue({ok:true, json:async()=>({apiEndpoint:api})});
  expect(await loadChatEndpoint(fetcher, hosted, '')).toBeNull();
});

test('valid chat response preserves text and graph without redirects', async () => {
  const fetcher = jest.fn().mockResolvedValue({ok:true, json:async()=>({message:'answer', graphData:fixture})});
  expect(await requestChat(fetcher, api, 'question')).toEqual({message:'answer', graphData:fixture, malformedGraph:false});
  expect(fetcher.mock.calls[0][1]).toMatchObject({redirect:'error', body:'{"message":"question"}'});
});

test('502 and 503 distinguish failure from an evidence-insufficient answer', async () => {
  const fetcher = jest.fn().mockResolvedValue({ok:false,status:503});
  await expect(requestChat(fetcher, api, 'question')).rejects.toThrow('unavailable');
  fetcher.mockResolvedValue({ok:false,status:502});
  await expect(requestChat(fetcher, api, 'question')).rejects.toThrow('model service failed');
  fetcher.mockResolvedValue({ok:true,json:async()=>({message:'Evidence insufficient.'})});
  expect((await requestChat(fetcher, api, 'question')).message).toBe('Evidence insufficient.');
});

test('invalid answer fails and invalid graph is explicitly omitted', async () => {
  const fetcher = jest.fn().mockResolvedValue({ok:true,json:async()=>({message:' '})});
  await expect(requestChat(fetcher, api, 'q')).rejects.toThrow('Invalid chat response');
  fetcher.mockResolvedValue({ok:true,json:async()=>({message:'answer',graphData:{nodes:[]}})});
  expect(await requestChat(fetcher, api, 'q')).toEqual({message:'answer',graphData:null,malformedGraph:true});
});

test('graph validation rejects duplicate nodes and dangling edges', () => {
  expect(validateGraph(fixture)).toBe(true);
  expect(validateGraph({...fixture,nodes:[...fixture.nodes,fixture.nodes[0]]})).toBe(false);
  expect(validateGraph({...fixture,edges:[{type:'MENTIONS',source:'c',target:'missing'}]})).toBe(false);
  expect(graphElements(null, api)).toEqual([]);
});

test('render IDs are unique, original evidence and untrusted text are retained as data', () => {
  const elements = graphElements(fixture, api);
  expect(new Set(elements.map(e=>e.data.id)).size).toBe(6);
  expect(elements[1].data.record.text).toBe(fixture.nodes[1].text);
  expect(elements[4].data.record.evidence).toEqual([{id:'ev'}]);
  expect(elements[5].data.record.evidence).toEqual([{id:'ev2'}]);
});

test('source links require an unambiguous document and local API', () => {
  expect(sourceLink(fixture.nodes[1], fixture, api)).toBe('http://localhost:3001/diabetes_care/dc25s001.pdf');
  expect(sourceLink(fixture.nodes[1], fixture, 'https://remote.example/chat')).toBeNull();
  expect(sourceLink({id:'processed_dc25s001_chunk_1',type:'Chunk'}, fixture, api)).toBeNull();
  expect(sourceLink({...fixture.nodes[1],source:'dc25s002.pdf'}, fixture, api)).toBeNull();
  expect(sourceLink(fixture.nodes[1], {...fixture,nodes:[{...fixture.nodes[0],source:'../dc25s001.pdf'},...fixture.nodes.slice(1)]}, api)).toBeNull();
  expect(sourceLink(fixture.nodes[1], {...fixture,edges:[...fixture.edges,{source:'other',target:'c',type:'CONTAINS'}]}, api)).toBeNull();
});
