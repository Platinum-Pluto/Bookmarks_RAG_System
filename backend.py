from fastapi import FastAPI
from rag import PlatinumPipeline
from pydantic import BaseModel

app = FastAPI()
rag = PlatinumPipeline()

class Query(BaseModel):
    query: str

@app.post("/query")
async def query_rag(request: Query):
    try:    
        response = rag.launch_query(request.query)
        return {"response":response}
    except Exception as e:
        return{"No results"}

