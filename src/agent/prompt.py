"""System prompt builder for the agent.

Each turn the agent sees:
  - static instructions + today's calendar,
  - the user's long-term memory profile (injected from config),
  - only the last N conversation messages (short-term window).
"""
from langchain_core.messages import SystemMessage, trim_messages

from llm.promt import SYSTEM_PROMPT
from agent.dates import calendar_text

# Short-term context window: how many recent messages to feed the model.
HISTORY_WINDOW = 10


def build_system_prompt(profile: str = "") -> str:
    """Static instructions + current calendar + (optional) user profile."""
    prompt = SYSTEM_PROMPT + "\n" + calendar_text()
    if profile:
        prompt += (
            "\n\n## Что ты уже знаешь о пользователе (долгосрочная память)\n"
            "Учитывай это в ответах, но не зачитывай вслух без необходимости.\n"
            + profile
        )
    return prompt


def prompt_with_history(state, config):
    """Prompt callable for create_react_agent.

    Builds a fresh system message (calendar + profile from config) and appends
    only the last HISTORY_WINDOW messages of the restored conversation.
    """
    profile = (config.get("configurable") or {}).get("user_profile", "") if config else ""

    recent = trim_messages(
        state["messages"],
        strategy="last",
        token_counter=len,          # count messages, not tokens
        max_tokens=HISTORY_WINDOW,  # keep the last N messages
        start_on="human",           # keep a valid message boundary
        include_system=False,
        allow_partial=False,
    )

    return [SystemMessage(content=build_system_prompt(profile))] + recent
