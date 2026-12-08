from dotenv import load_dotenv
load_dotenv()

from langchain_core.messages import AIMessage, ToolMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.prebuilt import ToolNode, tools_condition
from tools import web_search, windows_app

tools = [web_search, windows_app]

# 1. Disable thinking tokens so Gemini routes tool calls immediately (~1.0s instead of 2.49s)
llm = ChatGoogleGenerativeAI(
    model="gemini-3.6-flash",
    thinking_budget=0,
)
llm_with_tools = llm.bind_tools(tools)

# Optional fast-path map for instant 0-token launches (~0.19s total)
QUICK_URLS = {
    "youtube": "https://www.youtube.com",
    "linkedin": "https://www.linkedin.com",
    "github": "https://github.com",
}

def fast_router(state: MessagesState):
    """Bypass the LLM completely for obvious 'open <site>' commands."""
    last_msg = state["messages"][-1].content.strip().lower()
    if last_msg.startswith("open "):
        target = last_msg.replace("open ", "", 1).strip()
        if target in QUICK_URLS:
            result = web_search.invoke(QUICK_URLS[target])
            return {"messages": [AIMessage(content=result)]}
    return {}  # Fall through to the LLM agent

def route_after_fast_check(state: MessagesState):
    # If fast_router already added an AIMessage, skip the LLM and end
    if isinstance(state["messages"][-1], AIMessage):
        return END
    return "agent"

def agent(state: MessagesState):
    response = llm_with_tools.invoke(state["messages"])
    return {"messages": [response]}

def format_tool_output(state: MessagesState):
    """Turn the ToolMessage directly into an AIMessage so we skip the 2nd LLM call (-1.09s)."""
    last_tool_msg: ToolMessage = state["messages"][-1]
    return {"messages": [AIMessage(content=str(last_tool_msg.content))]}

# Build graph
builder = StateGraph(MessagesState)

builder.add_node("fast_router", fast_router)
builder.add_node("agent", agent)
builder.add_node("tools", ToolNode(tools))
builder.add_node("format_tool_output", format_tool_output)

# Edges
builder.add_edge(START, "fast_router")
builder.add_conditional_edges("fast_router", route_after_fast_check, ["agent", END])
builder.add_conditional_edges("agent", tools_condition)

# 2. Instead of looping back to 'agent', format the tool string and finish immediately
builder.add_edge("tools", "format_tool_output")
builder.add_edge("format_tool_output", END)

graph = builder.compile()