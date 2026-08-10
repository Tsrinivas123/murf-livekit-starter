import asyncio
import os
import httpx
from openai import AsyncOpenAI

async def test_streaming_with_tools():
    nim_api_key = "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"
    nim_base_url = "https://integrate.api.nvidia.com/v1"
    
    client = AsyncOpenAI(
        base_url=nim_base_url,
        api_key=nim_api_key,
    )
    
    tools = [
        {
            "type": "function",
            "function": {
                "name": "lookup_caller_info",
                "description": "Look up profile of current caller",
                "parameters": {
                    "type": "object",
                    "properties": {},
                }
            }
        }
    ]
    
    print("--- Test 1: Simple Chat ---")
    try:
        res = await client.chat.completions.create(
            model="z-ai/glm-5.2",
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": "Namaste, kaise ho aap?"}
            ],
            temperature=1.0,
            top_p=1.0,
            stream=True,
        )
        print("Response 1 chunks: ", end="")
        async for chunk in res:
            if chunk.choices and chunk.choices[0].delta:
                d = chunk.choices[0].delta
                if getattr(d, "reasoning_content", None):
                    print(f"[REASONING]: {d.reasoning_content}", end="", flush=True)
                if getattr(d, "content", None):
                    print(d.content, end="", flush=True)
        print("\nTest 1 Success!")
    except Exception as e:
        print(f"\nTest 1 Failed: {type(e).__name__}: {e}")

    print("\n--- Test 2: Chat with Tools ---")
    try:
        res = await client.chat.completions.create(
            model="z-ai/glm-5.2",
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": "Look up caller info for me"}
            ],
            tools=tools,
            temperature=1.0,
            top_p=1.0,
            stream=True,
        )
        print("Response 2 chunks: ", end="")
        async for chunk in res:
            if chunk.choices and chunk.choices[0].delta:
                delta = chunk.choices[0].delta
                if delta.content:
                    print(delta.content, end="", flush=True)
                if delta.tool_calls:
                    print(f"\n[Tool Call]: {delta.tool_calls}")
        print("\nTest 2 Success!")
    except Exception as e:
        print(f"\nTest 2 Failed: {type(e).__name__}: {e}")

if __name__ == "__main__":
    asyncio.run(test_streaming_with_tools())
