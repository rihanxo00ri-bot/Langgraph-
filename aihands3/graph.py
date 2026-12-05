from langgraph.graph import StateGraph, START,END, MessagesState
from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv
from langgraph.prebuilt import ToolNode ,tools_condition
from tools import web_search, windows_app
from computer_tools import (
    move_mouse,
    mouse_click,
    type_text,
    press_key,
    keyboard_shortcut
)


load_dotenv()
tools = [
    web_search,
    windows_app,
    move_mouse,
    mouse_click,
    type_text,
    press_key,
    keyboard_shortcut
]
llm=ChatGoogleGenerativeAI(model="gemini-3.8-flash")
llm_with_tools = llm.bind_tools(tools)


def agent(state:MessagesState):
    response= llm_with_tools.invoke(state["messages"])
    return {"messages":[response]}

# define graph 
builder = StateGraph(MessagesState)

# Adding Node
builder.add_node("agent",agent)
builder.add_node("tools",ToolNode(tools))

# Adding edge
builder.add_edge(START, "agent")
builder.add_conditional_edges("agent", tools_condition)
builder.add_edge("tools",'agent')
builder.add_edge("agent",END)

#graph compile

graph = builder.compile()
