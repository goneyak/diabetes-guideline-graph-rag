import * as fs from 'fs';
import * as path from 'path';

// Fail synthesis clearly if the deployment package has not been built.
// Never fall back to the unbundled source directory.
export function requireLambdaAsset(kind: 'chat' | 'graph'): string {
  const root = path.resolve(__dirname, '../../lambda/build/lambda-assets', kind);
  const handler = kind === 'chat' ? 'chat_handler.py' : 'graph_processor_handler.py';
  if (!fs.existsSync(path.join(root, handler)) ||
      !fs.existsSync(path.join(root, '.asset-ready.json'))) {
    throw new Error('Missing Python Lambda asset. Run python packages/lambda/scripts/package_lambda.py from the repository root.');
  }
  return root;
}
