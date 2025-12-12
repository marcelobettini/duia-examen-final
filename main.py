
from fastapi import FastAPI 
from pydantic import BaseModel
from config.mongodb import client
from fastapi import HTTPException
from fastapi.middleware.cors import CORSMiddleware
from routers.order_drafts_router import router as order_drafts_router

from config.mongodb import test_connection
# from parts.query_parts import get_parts
from agents.order_graph import run_order_flow

app = FastAPI()
app.include_router(order_drafts_router)

origins = [
"http://localhost:5174",    
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



@app.get("/health")
def health_check():
    if test_connection():
        return {"status": "healthy", "database": "connected"}
    else:
        raise HTTPException(status_code=503, detail="Database connection failed")
   
class PartsRequest(BaseModel):
    text: str


@app.post("/test")
def parts_endpoint(request: PartsRequest):
    result = run_order_flow(request.text)
    return result
