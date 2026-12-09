// Synthesize only backend stacks. No AWS account calls, no deploy.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const cdk = require('aws-cdk-lib');
const { Template } = require('aws-cdk-lib/assertions');
const { GraphProcessingStack } = require('../dist/stacks/graph-processing-stack');
const { ChatApiStack } = require('../dist/stacks/chat-api-stack');
const app = new cdk.App();
const env = { account: '123456789012', region: 'eu-west-1' };
const graph = new GraphProcessingStack(app, 'GraphTest', {
  env, environment: 'test', neptuneConfig: {}, s3Config: {},
});
const chat = new ChatApiStack(app, 'ChatTest', { env, environment: 'test' });
const gt = Template.fromStack(graph);
const ct = Template.fromStack(chat);
gt.hasResourceProperties('AWS::Lambda::Function', {
  Runtime: 'python3.12', Handler: 'graph_processor_handler.handler', Architectures: ['x86_64'],
});
ct.hasResourceProperties('AWS::Lambda::Function', {
  Runtime: 'python3.12', Handler: 'chat_handler.handler', Architectures: ['x86_64'],
});
const resources = gt.toJSON().Resources;
let processorIngress = 0;
for (const r of Object.values(resources)) {
  const rules = r.Type === 'AWS::EC2::SecurityGroup' ? (r.Properties.SecurityGroupIngress || []) :
    r.Type === 'AWS::EC2::SecurityGroupIngress' ? [r.Properties] : [];
  for (const rule of rules) {
    if (rule.FromPort === 8182) {
      assert.notEqual(rule.CidrIp, '0.0.0.0/0');
      assert.ok(rule.SourceSecurityGroupId);
      processorIngress += 1;
    }
  }
}
assert.ok(processorIngress > 0);
gt.hasResourceProperties('AWS::S3::Bucket', {
  PublicAccessBlockConfiguration: {
    BlockPublicAcls: true, BlockPublicPolicy: true, IgnorePublicAcls: true, RestrictPublicBuckets: true,
  },
});
const assembly = app.synth();
assert.ok(fs.existsSync(assembly.directory));
console.log('CDK_BACKEND_SYNTH: PASS');
