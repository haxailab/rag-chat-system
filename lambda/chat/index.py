import json
import os
from typing import Any, Dict, List

import boto3


REGION = os.environ.get("AWS_REGION", "us-east-1")
KNOWLEDGE_BASE_ID = os.environ["KNOWLEDGE_BASE_ID"]
BEDROCK_MODEL_ID = os.environ.get("BEDROCK_MODEL_ID", "anthropic.claude-3-5-sonnet-20240620-v1:0")
ALLOWED_ORIGINS = json.loads(os.environ.get("ALLOWED_ORIGINS", '["*"]'))

bedrock_runtime = boto3.client("bedrock-runtime", region_name=REGION)
bedrock_agent = boto3.client("bedrock-agent-runtime", region_name=REGION)


def cors_headers(origin: str = "") -> Dict[str, str]:
    allow_origin = origin if origin in ALLOWED_ORIGINS else ALLOWED_ORIGINS[0]
    return {
        "Content-Type": "application/json",
        "Access-Control-Allow-Origin": allow_origin,
        "Access-Control-Allow-Headers": "Content-Type,Authorization",
        "Access-Control-Allow-Methods": "OPTIONS,POST",
    }


def response(status_code: int, body: Dict[str, Any], origin: str = "") -> Dict[str, Any]:
    return {
        "statusCode": status_code,
        "headers": cors_headers(origin),
        "body": json.dumps(body, ensure_ascii=False),
    }


def retrieve_context(question: str) -> List[Dict[str, str]]:
    result = bedrock_agent.retrieve(
        knowledgeBaseId=KNOWLEDGE_BASE_ID,
        retrievalQuery={"text": question},
        retrievalConfiguration={"vectorSearchConfiguration": {"numberOfResults": 5}},
    )

    sources = []
    for item in result.get("retrievalResults", []):
        content = item.get("content", {}).get("text", "")
        location = item.get("location", {})
        uri = location.get("s3Location", {}).get("uri") or location.get("webLocation", {}).get("url") or ""
        sources.append({"content": content, "source": uri})
    return sources


def invoke_model(question: str, sources: List[Dict[str, str]]) -> str:
    context = "\n\n".join(
        f"Source {index + 1}: {source['content']}" for index, source in enumerate(sources)
    )
    prompt = (
        "Answer the user's question using the provided context. "
        "If the answer is not in the context, say so clearly.\n\n"
        f"Context:\n{context or 'No context was retrieved.'}\n\n"
        f"Question: {question}"
    )
    request_body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 1200,
        "messages": [{"role": "user", "content": prompt}],
    }

    result = bedrock_runtime.invoke_model(
        modelId=BEDROCK_MODEL_ID,
        body=json.dumps(request_body),
    )
    payload = json.loads(result["body"].read())
    return "".join(block.get("text", "") for block in payload.get("content", [])).strip()


def handler(event: Dict[str, Any], _context: Any) -> Dict[str, Any]:
    origin = event.get("headers", {}).get("origin") or event.get("headers", {}).get("Origin", "")

    if event.get("httpMethod") == "OPTIONS":
        return response(200, {}, origin)

    try:
        body = json.loads(event.get("body") or "{}")
        question = str(body.get("question", "")).strip()
        if not question:
            return response(400, {"error": "question is required"}, origin)

        sources = retrieve_context(question)
        answer = invoke_model(question, sources)
        return response(200, {"answer": answer, "sources": sources}, origin)
    except Exception as exc:
        return response(500, {"error": "chat request failed", "detail": str(exc)}, origin)

