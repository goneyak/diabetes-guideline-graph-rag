#!/usr/bin/env node
// Only explicitly public frontend settings are copied from dotenv files.
// Root variables may resolve placeholders, but are not forwarded wholesale.
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');
const dotenv = require('dotenv');

function loadFile(filename) {
  return fs.existsSync(filename) ? dotenv.parse(fs.readFileSync(filename)) : {};
}

function frontendEnvironment(root, frontend, inherited) {
  const lookup = {...root, ...inherited};
  const publicEnv = {...inherited};
  for (const [key, value] of Object.entries(frontend)) {
    if (!key.startsWith('REACT_APP_')) continue;
    publicEnv[key] = value.replace(/\$\{([^}]+)\}/g, (_, name) => lookup[name] || '');
  }
  return publicEnv;
}

function main(args = process.argv.slice(2)) {
  if (!args.length) {
    console.error('No command provided');
    process.exitCode = 1;
    return;
  }
  try {
    const root = loadFile(path.resolve(__dirname, '../../.env'));
    const frontend = loadFile(path.resolve(__dirname, '.env'));
    const child = spawn(args[0], args.slice(1), {
      stdio: 'inherit', env: frontendEnvironment(root, frontend, process.env)
    });
    child.on('error', () => { console.error('Frontend command failed to start'); process.exitCode = 1; });
    child.on('close', code => { process.exitCode = code ?? 1; });
  } catch {
    console.error('Frontend environment setup failed');
    process.exitCode = 1;
  }
}

module.exports = {frontendEnvironment, main};
if (require.main === module) main();
