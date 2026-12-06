"""All settings in one place, so changing model or limits never means editing the agent code."""
import os
from pathlib import Path

from dotenv import load_dotenv

# Copy the values in .env into environment variables, so provider settings live outside the code.
load_dotenv()

# Provider settings come only from .env (generic LLM_* names), so switching to another
# OpenAI-compatible provider means editing .env, never the code.
BASE_URL = os.environ["LLM_BASE_URL"]

# Exact model id as listed by the provider. For Orion: "Mango 1.5-9B" (space and capitals).
MODEL_ID = os.environ["LLM_MODEL"]

# Hard cap on loop iterations, so a confused model can't loop forever.
MAX_STEPS = 10

# Final pattern 1 (error recovery): how many times to ask again when the model's reply is empty.
# One is enough to test the idea; more would mostly spend tokens on a model that is stuck.
MAX_EMPTY_RETRIES = 1

# Final pattern 3 (guardrails): how many final answers per run may be refused (answer given
# without any tool call, or only "Let me…"). One, so a stubborn model can't loop on it.
MAX_GUARD_RETRIES = 1

# Final pattern 5 (stop conditions): when a run's total tokens pass this, the next call is the
# last one, made without tools, so the model must answer. Set above every run seen so far
# (largest: 44k of 180 runs), so it is a safety net for runaway runs, not a cost cut.
TOKEN_BUDGET = 50_000

# The only folder the tools are allowed to read. Built from this file's location,
# so it works no matter which directory the notebook is started from.
TARGET_REPO = Path(__file__).parent / "target_repo"
