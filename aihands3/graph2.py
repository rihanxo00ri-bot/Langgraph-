from dotenv import load_dotenv
load_dotenv()

from langgraph.graph import StateGraph, START,END, MessagesState
from langchain_google_genai import ChatGoogleGenerativeAI

from langgraph.prebuilt import ToolNode ,tools_condition
from tools import web_search, windows_app


tools=[web_search,windows_app]
llm=ChatGoogleGenerativeAI(model="gemini-3.6-flash")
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
