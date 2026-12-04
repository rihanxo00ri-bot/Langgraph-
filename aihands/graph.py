from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, START, StateGraph, MessagesState
from langgraph.prebuilt import ToolNode, tools_condition
from tools import open_website, open_windows_app
from dotenv import load_dotenv


load_dotenv()

tools=[open_website, open_windows_app]
llm=ChatGoogleGenerativeAI(model='gemini-3.6-flash')

llm_with_tools=llm.bind_tools(tools)

# 2. define the Brain node
def agent_node(state:MessagesState):
    response = llm_with_tools.invoke(state['messages'])
    return {"messages":[response]}

#define graph
builder = StateGraph(MessagesState)
builder.add_node("agent",agent_node)
builder.add_node("tools",ToolNode(tools))

builder.add_edge(START, "agent")
# If the LLM requests a tool, route to "tools". Otherwise, route to END.
builder.add_conditional_edges("agent", tools_condition)
# After the tool runs, return the result back to the LLM
builder.add_edge("tools", "agent")

graph = builder.compile()
