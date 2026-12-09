from dotenv import load_dotenv
load_dotenv()

from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Literal
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage
from pydantic import BaseModel
from langsmith import traceable

from tools import (
    open_website,
    youtube_search,
    play_youtube_video,
    windows_app
)


llm = ChatGoogleGenerativeAI(
    model="gemini-3.6-flash",
    thinking_budget=0,
    temperature=0,
)


tool_map = {
    "open_website": open_website,
    "youtube_search": youtube_search,
    "play_youtube_video": play_youtube_video,
    "windows_app": windows_app
}


class Task(BaseModel):
    task_id: int
    action: Literal[
        "open_website",
        "youtube_search",
        "play_youtube_video",
        "windows_app"
    ]
    arguments: dict
    reason: str


class TaskPlan(BaseModel):
    tasks: list[Task]


class Planner_schema(TypedDict):
    prompt: str
    tasks: list[Task]
    result: list[str]


planner_llm = llm.with_structured_output(TaskPlan,
                                       method="json_schema"
                                       )

@traceable(name="AgentPlanner")
async def planner(state: Planner_schema):

    system_prompt = """
    You are the task planner of a Windows desktop assistant.

    Break the user's command into small, ordered tasks.

    Available tools:
    1. open_website(url)
    2. youtube_search(query)
    3. windows_app(app_name)
    4. play_youtube_video(query)

    Rules:
    - Create tasks in the correct execution order.
    - Use only available tools.
    - Use exact argument names.
    - Do not invent tools.
    - Do not execute tasks yourself.
    """

    plan = await planner_llm.ainvoke([
        SystemMessage(content=system_prompt),
        HumanMessage(content=state["prompt"])
    ])

    return {
        "tasks": plan.tasks
    }


async def execute(state: Planner_schema):

    results = []

    for task in state["tasks"]:

        selected_tool = tool_map[task.action]

        try:
            result = await selected_tool.ainvoke(task.arguments)
            results.append(str(result))

        except Exception as error:
            results.append(
                f"Task {task.task_id} failed: {error}"
            )
            break

    return {
        "result": results
    }


builder = StateGraph(Planner_schema)

builder.add_node("AgentPlanner", planner)
builder.add_node("AgentExecute", execute)

builder.add_edge(START, "AgentPlanner")
builder.add_edge("AgentPlanner", "AgentExecute")
builder.add_edge("AgentExecute", END)

graph = builder.compile()