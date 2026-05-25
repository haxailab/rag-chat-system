# RAG Chat System

A standalone AWS CDK sample for a Retrieval-Augmented Generation chat API using Amazon Bedrock, a pre-existing Bedrock Knowledge Base, API Gateway, and Lambda.

This public copy intentionally contains no real AWS account IDs, deployment URLs, company branding, private prompts, or generated deployment artifacts.

## Architecture

- API Gateway REST API
- Lambda chat handler
- Amazon Bedrock Knowledge Base retrieval
- Amazon Bedrock model invocation
- Optional static HTML client in `frontend/index.html`

## Prerequisites

- Node.js 18+
- AWS CDK v2
- AWS credentials configured locally
- Bedrock model access enabled in your target AWS account
- A Bedrock Knowledge Base already created and synced

## Configure

Update `cdk.json` before deployment:

```json
{
  "context": {
    "knowledgeBaseId": "REPLACE_WITH_YOUR_KNOWLEDGE_BASE_ID",
    "bedrockModelId": "anthropic.claude-3-5-sonnet-20240620-v1:0",
    "allowedOrigins": ["http://localhost:3000"]
  }
}
```

## Deploy

```bash
npm install
npm run build
npx cdk deploy
```

After deployment, copy the `ApiUrl` output into `frontend/index.html` or your own client app.

## Local API Shape

`POST /chat`

```json
{
  "question": "What does the knowledge base say about onboarding?"
}
```

