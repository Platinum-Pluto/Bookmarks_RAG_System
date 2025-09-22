from fastapi import FastAPI
import os
from pydantic import BaseModel
from rag import PlatinumPipeline
from pathlib import Path 

rag = PlatinumPipeline()  

class Query(BaseModel):
    query: str 

app = FastAPI()


@app.get("/")
def read_root():
    return {"Hello": "World"}

@app.get("/query")
def query_rag(request: Query):
    try:  
        response = rag.launch_query(request.query)
        return response
    except Exception as e:
        return e


# read and get the data on frontend and send it to backend without needing to upload the json file

@app.post("/data")
def read_data(request: Query):
    result = rag.load_and_process_documents(request.query)
    return result