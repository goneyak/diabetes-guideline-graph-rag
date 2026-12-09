import * as cdk from 'aws-cdk-lib';
import { Construct } from 'constructs';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as s3 from 'aws-cdk-lib/aws-s3';
import * as s3n from 'aws-cdk-lib/aws-s3-notifications';
import * as ec2 from 'aws-cdk-lib/aws-ec2';
import * as neptune from 'aws-cdk-lib/aws-neptune';
import * as iam from 'aws-cdk-lib/aws-iam';
import { requireLambdaAsset } from '../lambda-assets';

export interface GraphProcessingStackProps extends cdk.StackProps {
  environment: string;
  neptuneConfig: {
    instanceType?: string;
    engineVersion?: string;
  };
  s3Config: {
    graphDataBucketName?: string;
  };
}

export class GraphProcessingStack extends cdk.Stack {
  constructor(scope: Construct, id: string, props: GraphProcessingStackProps) {
    super(scope, id, props);

    // Get environment values from props
    const { environment, neptuneConfig, s3Config } = props;

    // Create a VPC for Neptune
    const vpc = new ec2.Vpc(this, 'NeptuneVPC', {
      maxAzs: 2,
      natGateways: 1
    });

    // Create Neptune Cluster
    const neptuneSubnetGroup = new neptune.CfnDBSubnetGroup(this, 'NeptuneSubnetGroup', {
      dbSubnetGroupDescription: 'Subnet group for Neptune DB',
      subnetIds: vpc.privateSubnets.map(subnet => subnet.subnetId),
    });

    // Create Neptune Security Group
    const neptuneSecurityGroup = new ec2.SecurityGroup(this, 'NeptuneSecurityGroup', {
      vpc,
      description: 'Security group for Neptune DB',
      allowAllOutbound: true,
    });

    // Only the graph processor security group may reach Neptune.
    const processorSecurityGroup = new ec2.SecurityGroup(this, 'GraphProcessorSecurityGroup', {
      vpc,
      description: 'Graph processor Lambda',
      allowAllOutbound: true,
    });
    neptuneSecurityGroup.addIngressRule(
      processorSecurityGroup,
      ec2.Port.tcp(8182),
      'Allow graph processor traffic'
    );

    // Create Neptune Cluster
    const neptuneCluster = new neptune.CfnDBCluster(this, 'NeptuneCluster', {
      dbSubnetGroupName: neptuneSubnetGroup.ref,
      vpcSecurityGroupIds: [neptuneSecurityGroup.securityGroupId],
      dbClusterIdentifier: `graph-processor-cluster-${environment}`,
      engineVersion: neptuneConfig.engineVersion || '1.2.0.0',
    });

    // Create Neptune Instance
    const neptuneInstance = new neptune.CfnDBInstance(this, 'NeptuneInstance', {
      dbInstanceClass: neptuneConfig.instanceType || 'db.t3.medium',
      dbClusterIdentifier: neptuneCluster.ref,
      availabilityZone: vpc.availabilityZones[0],
    });
    neptuneInstance.addDependsOn(neptuneCluster);

    // Create S3 bucket for graph data
    const bucketName = s3Config.graphDataBucketName || `graph-data-${environment}-${this.account}`;
    const graphDataBucket = new s3.Bucket(this, 'GraphDataBucket', {
      bucketName: bucketName,
      versioned: true,
      blockPublicAccess: s3.BlockPublicAccess.BLOCK_ALL,
      enforceSSL: true,
      encryption: s3.BucketEncryption.S3_MANAGED,
      removalPolicy: environment === 'prod' ? cdk.RemovalPolicy.RETAIN : cdk.RemovalPolicy.DESTROY,
      autoDeleteObjects: environment !== 'prod', // Only auto-delete in non-prod environments
    });

    // Define the Python Lambda function
    const graphProcessorLambda = new lambda.Function(this, 'GraphProcessorLambda', {
      runtime: lambda.Runtime.PYTHON_3_12,
      architecture: lambda.Architecture.X86_64,
      handler: 'graph_processor_handler.handler',
      code: lambda.Code.fromAsset(requireLambdaAsset('graph')),
      environment: {
        ENVIRONMENT: environment,
        NEPTUNE_ENDPOINT: neptuneCluster.attrEndpoint,
        NEPTUNE_PORT: '8182',
      },
      timeout: cdk.Duration.seconds(300), // Increased timeout for graph processing
      memorySize: 512, // Increased memory for graph processing
      vpc: vpc, // Place Lambda in the same VPC as Neptune
      vpcSubnets: {
        subnetType: ec2.SubnetType.PRIVATE_WITH_EGRESS,
      },
      securityGroups: [processorSecurityGroup],
    });

    // Grant Lambda permissions to access S3 bucket
    graphDataBucket.grantRead(graphProcessorLambda);

    // Grant Lambda permissions to access Neptune
    graphProcessorLambda.addToRolePolicy(
      new iam.PolicyStatement({
        actions: [
          'neptune-db:*'
        ],
        resources: [`arn:aws:neptune-db:${this.region}:${this.account}:${neptuneCluster.attrClusterResourceId}/*`],
      })
    );

    // Configure S3 event notification to trigger Lambda
    graphDataBucket.addEventNotification(
      s3.EventType.OBJECT_CREATED,
      new s3n.LambdaDestination(graphProcessorLambda)
    );

    // Output the Lambda function ARN
    new cdk.CfnOutput(this, 'LambdaFunctionArn', {
      value: graphProcessorLambda.functionArn,
      description: 'The ARN of the Graph Processor Lambda function',
      exportName: `GraphProcessorLambdaArn-${environment}`,
    });

    // Output the S3 bucket name
    new cdk.CfnOutput(this, 'GraphDataBucketName', {
      value: graphDataBucket.bucketName,
      description: 'The name of the S3 bucket for graph data',
      exportName: `GraphDataBucketName-${environment}`,
    });

    // Output the Neptune endpoint
    new cdk.CfnOutput(this, 'NeptuneEndpoint', {
      value: neptuneCluster.attrEndpoint,
      description: 'The endpoint of the Neptune cluster',
      exportName: `NeptuneEndpoint-${environment}`,
    });
  }
}
