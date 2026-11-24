from langgraph.graph import StateGraph, START, END
from typing import TypedDict, List, Dict, Any
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field
from dotenv import load_dotenv
import json
from tools import load_and_profile, detect_outliers, generate_visualizations

load_dotenv()

brain_llm = ChatGoogleGenerativeAI(model="gemini-3.6-flash", temperature=0.2)

# Define Structured Output for the final Insights
class EDAInsights(BaseModel):
    executive_summary: str = Field(description="High-level overview of dataset health and structure.")
    missing_data_recommendations: List[str] = Field(description="Actionable imputation or dropping strategies.")
    outlier_findings: List[str] = Field(description="Key anomalies detected and potential causes.")
    key_patterns_and_next_steps: List[str] = Field(description="Correlations, skewness, and modeling advice.")

# Define the graph state
class EDAState(TypedDict):
    file_path: str
    profile: Dict[str, Any]
    outliers: Dict[str, Any]
    charts: List[str]
    insights: Dict[str, Any]

def profile_node(state: EDAState) -> dict:
    return {"profile": load_and_profile(state["file_path"])}

def outlier_node(state: EDAState) -> dict:
    return {"outliers": detect_outliers(state["file_path"])}

def visual_node(state: EDAState) -> dict:
    return {"charts": generate_visualizations(state["file_path"])}

async def synthesis_node(state: EDAState) -> dict:
    structured_llm = brain_llm.with_structured_output(EDAInsights)

    prompt = f"""
    You are a Senior Data Scientist. Analyze the following automated EDA metrics and produce clear, actionable insights.
    
    DATASET PROFILE & MISSING VALUES:
    {json.dumps(state['profile'], indent=2, default=str)}
    
    OUTLIER ANALYSIS:
    {json.dumps(state['outliers'], indent=2, default=str)}
    
    GENERATED CHARTS:
    {state['charts']}
    """
    result = await structured_llm.ainvoke(prompt)
    return {"insights": result.model_dump()}

workflow = StateGraph(EDAState)

workflow.add_node("profiler", profile_node)
workflow.add_node("outlier_detector", outlier_node)
workflow.add_node("visualizer", visual_node)
workflow.add_node("synthesizer", synthesis_node)

workflow.add_edge(START, "profiler")
workflow.add_edge(START, "outlier_detector")
workflow.add_edge(START, "visualizer")

workflow.add_edge(["profiler", "outlier_detector", "visualizer"], "synthesizer")
workflow.add_edge("synthesizer", END)

eda_agent = workflow.compile()