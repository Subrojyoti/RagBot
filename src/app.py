from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from src.schemas import Chat, LLMResponse, QueryRequest
from src.Gemini import Gemini
from src.lightRag_handler import LightRAGService


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.gem = Gemini(model="gemini-2.5-flash-lite")
    app.state.rag = await LightRAGService.create()
    yield
    # optional cleanup here

app = FastAPI(lifespan=lifespan)


@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    if not file.filename.endswith((".txt", ".md", ".pdf")):
        raise HTTPException(status_code=400, detail="Unsupported file type")

    content = await file.read()
    text = content.decode("utf-8")

    rag: LightRAGService = app.state.rag
    await rag.ingest_text([text])

    return {
        "status": "successful upload",
    }

@app.post("/rag_chat")
async def rag_chat(request: QueryRequest):
    rag: LightRAGService = app.state.rag
    response = await rag.query(request.query)
    return {"response": response}

@app.post("/chat", response_model=None)
async def chat(chat: Chat):
    gem: Gemini = app.state.gem

    response = await gem.chat_with_gemini(
        chat.query,
        LLMResponse
    )

    return JSONResponse(
        status_code=200,
        content={
            "status_code": 200,
            "payload": response
        }
    )