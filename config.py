"""All settings in one place, so changing model or limits never means editing the agent code."""
import os
from pathlib import Path

from dotenv import load_dotenv

# Copy the values in .env into environment variables, so provider settings live outside the code.
load_dotenv()

# Provider settings use generic names (LLM_*), so any OpenAI-compatible provider can be
# swapped in by editing .env. The defaults are Orion + Mango, which the assignment requires.
BASE_URL = os.getenv("LLM_BASE_URL", "https://api.orion.cmkl.ai/v1")

# Display name is "Mango 1.5-9B"; the exact API id is checked by test_connection.py.
MODEL_ID = os.getenv("LLM_MODEL", "mango-1.5-9b")

# Hard cap on loop iterations, so a confused model can't loop forever.
MAX_STEPS = 10

# The only folder the tools are allowed to read. Built from this file's location,
# so it works no matter which directory the notebook is started from.
TARGET_REPO = Path(__file__).parent / "target_repo"
