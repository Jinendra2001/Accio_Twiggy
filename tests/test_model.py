import json

import httpx2
from openai import AsyncOpenAI

from backend.model import discover


async def test_sdk_tool_with_mock_provider(monkeypatch):
    monkeypatch.setenv("GENIE_MODEL", "test-model")

    def reply(req):
        body = json.loads(req.content)
        assert [t["function"]["name"] for t in body["tools"]] == ["search_restaurants"]
        args = {
            "query": "pizza",
            "cuisine": None,
            "restaurant_name": None,
            "diet": None,
            "allergens": [],
            "quantity": 2,
            "min_spice": None,
            "max_spice": None,
            "max_price": 900,
            "max_eta_minutes": None,
        }
        fn = {"name": "search_restaurants", "arguments": json.dumps(args)}
        msg = {
            "role": "assistant",
            "content": None,
            "tool_calls": [{"id": "call_1", "type": "function", "function": fn}],
        }
        return httpx2.Response(
            200,
            json={
                "id": "mock",
                "object": "chat.completion",
                "created": 1,
                "model": "test-model",
                "choices": [{"index": 0, "message": msg, "finish_reason": "tool_calls"}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
            },
        )

    async def tool(name, **kwargs):
        assert name == "search_restaurants" and kwargs["allergens"] == ["soy"]
        return {"matches": 1}

    async with AsyncOpenAI(
        api_key="test-double", http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(reply))
    ) as client:
        matches, args, usage = await discover(
            "two dosas, avoid soy",
            {"allergens": ["soy"], "query": "dosa", "max_price": 300},
            tool,
            client,
        )
        assert args["query"] == "dosa" and args["max_price"] == 300
        assert matches == {"matches": 1} and usage["input_tokens"] == 10
