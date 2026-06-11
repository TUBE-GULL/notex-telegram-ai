"""LangGraph ReAct agent assembly and invocation helpers."""
import asyncio
import logging

from langchain_core.messages import HumanMessage
from langgraph.prebuilt import create_react_agent

from agent.model import build_chat_model
from agent.tools import TOOLS
from agent.reminder_tools import REMINDER_TOOLS
from agent.prompt import prompt_with_history
from agent.memory_agent import load_profile

logger = logging.getLogger("NoteX.Agent")


def build_agent(checkpointer):
    """Compile the ReAct agent.

    Args:
        checkpointer: LangGraph checkpointer for per-thread short-term memory
            (conversation persistence keyed by thread_id).
    """
    tools = TOOLS + REMINDER_TOOLS
    agent = create_react_agent(
        build_chat_model(),
        tools,
        prompt=prompt_with_history,
        checkpointer=checkpointer,
    )
    logger.info(f"ReAct agent compiled | {len(tools)} tools")
    return agent


async def run_agent(agent, text: str, user_id: int) -> str:
    """Run one user turn and return the final reply text.

    Loads the user's long-term profile and passes it (plus identity) via config:
    - thread_id scopes the short-term conversation memory,
    - user_id lets tools resolve database ownership,
    - user_profile is injected into the system prompt by prompt_with_history.
    """
    profile = await asyncio.to_thread(load_profile, user_id)
    config = {
        "configurable": {
            "thread_id": str(user_id),
            "user_id": user_id,
            "user_profile": profile,
        }
    }
    result = await agent.ainvoke({"messages": [HumanMessage(content=text)]}, config=config)
    return result["messages"][-1].content
