import os
import shutil
import uuid
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.staticfiles import StaticFiles
from agent import eda_agent
from fastapi.responses import FileResponse

app =FastAPI(title="Automated EDA Agent API")

UPLOAD_DIR = 'uploads'
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs('static/charts', exist_ok=True)

app.mount('/static', StaticFiles(directory='static'), name='static')

@app.get('/health')
def health():
    return {
        "status":200,
        "Health":"Good",
        "Server":"Live"

    }

@app.get("/")
async def serve_frontend():
    return FileResponse("static/index.html")

@app.post('/analyze')
async def analyze_dataset(file:UploadFile=File(...)):
    if not file.filename.endswith((".csv",".xlsx")):
        raise HTTPException(status_code=400, detail="Only .csv and .xlsx files are supported.")

    file_id=uuid.uuid4().hex
    saved_path = os.path.join(UPLOAD_DIR, f"{file_id}_{file.filename}")

    try:
        with open(saved_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Invoke LangGraph workflow asynchronously
        initial_state = {
            "file_path": saved_path,
            "profile": {},
            "outliers": {},
            "charts": [],
            "insights": {}
        }
        final_state = await eda_agent.ainvoke(initial_state)

        return {
            "status": "success",
            "filename": file.filename,
            "metrics": {
                "rows": final_state["profile"]["rows"],
                "columns": final_state["profile"]["columns"],
                "missing_values": final_state["profile"]["missing_values"],
                "outliers": final_state["outliers"],
            },
            "visualizations": final_state["charts"],
            "insights": final_state["insights"],
        }

    
    finally:
        # Clean up uploaded raw dataset after analysis
        if os.path.exists(saved_path):
            os.remove(saved_path)