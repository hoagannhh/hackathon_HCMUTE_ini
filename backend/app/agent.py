import json
from typing import Any

from openai import AsyncOpenAI
from openai.types.chat import ChatCompletionMessageParam, ChatCompletionToolParam

from .config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL


async def plan_tool_calls(
    messages: list[ChatCompletionMessageParam], tools: list[ChatCompletionToolParam]
) -> tuple[list[dict[str, Any]], str]:
    async with AsyncOpenAI(base_url=LLM_BASE_URL, api_key=LLM_API_KEY, timeout=20.0, max_retries=0) as client:
        if tools:
            response = await client.chat.completions.create(
                model=LLM_MODEL, messages=messages, tools=tools, tool_choice="auto", temperature=0.2,
            )
        else:
            response = await client.chat.completions.create(model=LLM_MODEL, messages=messages, temperature=0.2)
    if not response.choices:
        return [], ""
    msg = response.choices[0].message
    calls: list[dict[str, Any]] = []
    if msg.tool_calls:
        for tc in msg.tool_calls:
            if tc.type != "function":
                continue
            try:
                parsed_args = json.loads(tc.function.arguments)
            except json.JSONDecodeError:
                parsed_args = None
            calls.append({
                "id": tc.id, "name": tc.function.name,
                "args": parsed_args if isinstance(parsed_args, dict) else None,
                "arguments": tc.function.arguments,
                "extra_content": (tc.model_extra or {}).get("extra_content"),
            })
    return calls, (msg.content or "")
