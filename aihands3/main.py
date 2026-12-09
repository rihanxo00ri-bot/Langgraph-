from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from graph import graph

app = FastAPI()


class InputCommand(BaseModel):
    prompt: str


@app.post("/execute")
async def assistant(command: InputCommand):
    try:
        initial_state = {
            "prompt": command.prompt,
            "tasks": [],
            "result": []
        }

        result = await graph.ainvoke(initial_state)

        return {
            "response": result["result"]
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


@app.get("/health")
async def health():
    return {"status": "running"}