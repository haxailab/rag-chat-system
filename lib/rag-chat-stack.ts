import * as cdk from 'aws-cdk-lib';
import { Construct } from 'constructs';
import * as apigateway from 'aws-cdk-lib/aws-apigateway';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as logs from 'aws-cdk-lib/aws-logs';

export class RagChatStack extends cdk.Stack {
  constructor(scope: Construct, id: string, props?: cdk.StackProps) {
    super(scope, id, props);

    const knowledgeBaseId = this.node.tryGetContext('knowledgeBaseId');
    const bedrockModelId = this.node.tryGetContext('bedrockModelId');
    const allowedOrigins = this.node.tryGetContext('allowedOrigins') ?? ['http://localhost:3000'];

    const chatFunction = new lambda.Function(this, 'ChatFunction', {
      runtime: lambda.Runtime.PYTHON_3_12,
      handler: 'index.handler',
      code: lambda.Code.fromAsset('lambda/chat'),
      timeout: cdk.Duration.seconds(60),
      memorySize: 512,
      logRetention: logs.RetentionDays.ONE_WEEK,
      environment: {
        KNOWLEDGE_BASE_ID: knowledgeBaseId,
        BEDROCK_MODEL_ID: bedrockModelId,
        ALLOWED_ORIGINS: JSON.stringify(allowedOrigins),
      },
    });

    chatFunction.addToRolePolicy(new iam.PolicyStatement({
      actions: ['bedrock:InvokeModel'],
      resources: [
        `arn:aws:bedrock:${this.region}::foundation-model/*`,
        `arn:aws:bedrock:${this.region}:${this.account}:inference-profile/*`,
      ],
    }));

    chatFunction.addToRolePolicy(new iam.PolicyStatement({
      actions: ['bedrock-agent-runtime:Retrieve'],
      resources: [`arn:aws:bedrock:${this.region}:${this.account}:knowledge-base/${knowledgeBaseId}`],
    }));

    const api = new apigateway.RestApi(this, 'Api', {
      restApiName: 'rag-chat-api',
      defaultCorsPreflightOptions: {
        allowOrigins: allowedOrigins,
        allowMethods: ['OPTIONS', 'POST'],
        allowHeaders: ['Content-Type', 'Authorization'],
      },
    });

    api.root.addResource('chat').addMethod('POST', new apigateway.LambdaIntegration(chatFunction));

    new cdk.CfnOutput(this, 'ApiUrl', {
      value: api.url,
    });
  }
}
