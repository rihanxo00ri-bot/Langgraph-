from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from graph import graph

app = FastAPI()

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"


class CommandRequest(BaseModel):
    prompt: str


@app.get("/health")
async def health():
    return {"status": "running"}


@app.post("/execute")
async def run_agent(request: CommandRequest)-> dict:
    initial_state = {
        "messages": [
            ("user", request.prompt)
        ]
    }

    result = await graph.ainvoke(initial_state)
    final_reply = result["messages"][-1].content

    return {"response": final_reply}


# Keep this at the bottom, after your API routes.
app.mount(
    "/",
    StaticFiles(directory=str(STATIC_DIR), html=True),
    name="frontend"
)