const {test} = require('node:test');
const assert = require('node:assert/strict');
const {spawnSync} = require('node:child_process');
const path = require('node:path');
const {frontendEnvironment} = require('../load-env');

test('only explicitly public frontend dotenv values copied', () => {
  const env = frontendEnvironment({GEMINI_API_KEY:'root-secret', ENVIRONMENT:'dev'},
    {SECRET:'frontend-secret', REACT_APP_ENVIRONMENT:'${ENVIRONMENT}'}, {PATH:'/bin'});
  assert.deepEqual(env,{PATH:'/bin',REACT_APP_ENVIRONMENT:'dev'});
});

test('loader does not print command arguments or dotenv values', () => {
  const child = spawnSync(process.execPath,[path.resolve(__dirname,'../load-env.js'),
    process.execPath,'-e','process.exit(0)','synthetic-private-arg'],{encoding:'utf8'});
  assert.equal(child.status,0,child.stderr);
  assert.ok(!child.stdout.includes('synthetic-private-arg'));
  assert.ok(!child.stderr.includes('synthetic-private-arg'));
});
