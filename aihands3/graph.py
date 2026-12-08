import re
from dotenv import load_dotenv
from langchain_core.messages import AIMessage, SystemMessage, ToolMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.prebuilt import ToolNode, tools_condition
from tools import web_search, windows_app

load_dotenv()

tools = [web_search, windows_app]

# Initialize once at startup to reuse underlying HTTP/gRPC client state
llm = ChatGoogleGenerativeAI(
    model="gemini-3.6-flash",
    thinking_budget=0,
    temperature=0,
)
llm_with_tools = llm.bind_tools(tools)

SYSTEM_PROMPT = SystemMessage(
    content="You are a fast desktop assistant. Call the right tool immediately with minimal extra text."
)

QUICK_URLS = {
    "youtube": "https://www.youtube.com",
    "linkedin": "https://www.linkedin.com",
    "github": "https://github.com",
}

OPEN_PATTERN = re.compile(r"\b(?:open|launch)\s+([a-z0-9.-]+)", re.IGNORECASE)


def _extract_content_text(message) -> str:
    content = getattr(message, "content", "")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(
            part.get("text", "") if isinstance(part, dict) else str(part)
            for part in content
        )
    return str(content)


def fast_router(state: MessagesState):
    """Bypass the LLM for common 'open <target>' commands."""
    if not state["messages"]:
        return {}

    raw_text = _extract_content_text(state["messages"][-1]).strip().lower()
    match = OPEN_PATTERN.search(raw_text)
    if match:
        target = match.group(1).strip()
        if target in QUICK_URLS:
            # Adjust the dict key if your @tool schema uses a different parameter name
            result = web_search.invoke({"url": QUICK_URLS[target]})
            return {"messages": [AIMessage(content=str(result))]}
    return {}


def route_after_fast_check(state: MessagesState):
    last_msg = state["messages"][-1]
    if isinstance(last_msg, AIMessage) and not last_msg.tool_calls:
        return END
    return "agent"


def agent(state: MessagesState):
    # Keep only recent messages to prevent token bloat and slower prefill over long threads
    recent_messages = state["messages"][-6:]
    response = llm_with_tools.invoke([SYSTEM_PROMPT, *recent_messages])
    return {"messages": [response]}


def format_tool_output(state: MessagesState):
    """Convert the latest ToolMessage directly into an AIMessage to skip a 2nd LLM call."""
    last_msg = state["messages"][-1]
    if isinstance(last_msg, ToolMessage):
        return {"messages": [AIMessage(content=str(last_msg.content))]}
    return {}


builder = StateGraph(MessagesState)

builder.add_node("fast_router", fast_router)
builder.add_node("agent", agent)
builder.add_node("tools", ToolNode(tools))
builder.add_node("format_tool_output", format_tool_output)

builder.add_edge(START, "fast_router")
builder.add_conditional_edges("fast_router", route_after_fast_check, ["agent", END])
builder.add_conditional_edges(
    "agent",
    tools_condition,
    {
        "tools": "tools",
        END: END,
    },
)
builder.add_edge("tools", "format_tool_output")
builder.add_edge("format_tool_output", END)

graph = builder.compile()