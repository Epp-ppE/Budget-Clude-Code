"""Step 1 check: can we reach Orion, and does Mango produce tool calls?

Run: python test_connection.py
"""
import config
from llm import chat, client

# 0) Show which model ids the server offers, so a wrong MODEL_ID is easy to fix.
print("Models available on Orion:")
for m in client.models.list():
    print("  ", m.id)
print("Using MODEL_ID =", config.MODEL_ID)

# (a) Plain reply: no tools, just text back.
response = chat([{"role": "user", "content": "Say hello in one short sentence."}])
print("\n(a) Plain reply:", response.choices[0].message.content)
print("    finish_reason:", response.choices[0].finish_reason)  # "length" = ran out while thinking
print("    tokens:", response.usage)  # completion_tokens_details.reasoning_tokens = thinking tokens

# (b) Tool call: give one dummy tool and a question that needs it.
dummy_tool = {
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "Get the current weather for a city.",
        "parameters": {
            "type": "object",
            "properties": {"city": {"type": "string", "description": "City name"}},
            "required": ["city"],
        },
    },
}
response = chat(
    [{"role": "user", "content": "What is the weather in Bangkok right now?"}],
    tools=[dummy_tool],
)
message = response.choices[0].message
print("\n(b) Tool calls:", message.tool_calls)
print("    text:", message.content)
print("    PASS: model returned a tool call" if message.tool_calls else "    FAIL: no tool call returned")
