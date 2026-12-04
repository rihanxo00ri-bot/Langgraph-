
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from graph import graph

app = FastAPI()


class CommandRequest(BaseModel):
    prompt: str


@app.get("/health")
async def health():
    return {"status": "running"}


@app.post("/execute")
async def run_agent(request: CommandRequest):

    initial_state = {
        "messages": [
            ("user", request.prompt)
        ]
    }

    result = await graph.ainvoke(initial_state)

    final_reply = result["messages"][-1].content

    return {"response": final_reply}


# Keep this AFTER your API routes
app.mount(
    "/",
    StaticFiles(directory="static", html=True),
    name="frontend"
)
