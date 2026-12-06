"""The only file that talks to the LLM provider.

Which provider and model are used comes from config.py / .env, so swapping models
never touches the agent loop.
"""
import os

from openai import OpenAI

import config  # importing config also runs load_dotenv(), so LLM_API_KEY is available

# One client for the whole program; it holds the base URL and key.
# The key is read here (not in config) so other files can import config without needing a key.
client = OpenAI(base_url=config.BASE_URL, api_key=os.environ["LLM_API_KEY"])


def chat(messages, tools=None):
    """Send the conversation (and optional tool schemas) to the model; return the full response.

    We return the whole response, not just the text, because the agent needs
    response.choices[0].message (text or tool calls) and response.usage (token counts for logs).
    Without tools, the "tools" field is left out entirely (pattern 5: the forced last answer),
    so the model cannot call a tool, rather than receiving an empty or null tool list.
    """
    extra = {"tools": tools} if tools else {}
    return client.chat.completions.create(
        model=config.MODEL_ID,
        messages=messages,
        **extra,
    )
