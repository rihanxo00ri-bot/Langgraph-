
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from langchain_core.messages import HumanMessage

from graph import graph



app = FastAPI()


class InputCommand(BaseModel):
    prompt: str


@app.post("/execute")
async def assistant(command: InputCommand):

    try:
        initial_state = {
            "messages": [
                HumanMessage(content=command.prompt)
            ]
        }

        result = await graph.ainvoke(initial_state)

        final_response = result["messages"][-1].content

        return {
            "response": final_response
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


@app.get("/health")
async def health():
    return {"status": "running"}
