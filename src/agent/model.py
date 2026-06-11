"""LLM model factory for the LangGraph agent.

Uses DeepSeek via the langchain-deepseek integration. The DeepSeek API is
OpenAI-compatible, so ChatDeepSeek exposes standard tool-calling that
LangGraph's ReAct agent relies on.
"""
import logging

from langchain_deepseek import ChatDeepSeek

from core.config import settings

logger = logging.getLogger("NoteX.Model")


def build_chat_model() -> ChatDeepSeek:
    """Create the chat model used by the agent."""
    model = ChatDeepSeek(
        model="deepseek-chat",
        api_key=settings.DEEPSEEK_KEY,
        temperature=0.3,
        max_tokens=4000,
    )
    logger.info("ChatDeepSeek model initialized | Model: deepseek-chat")
    return model
