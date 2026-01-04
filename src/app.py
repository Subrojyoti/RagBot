from fastapi import FastAPI, UploadFile, File, HTTPException, Depends, Header
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from src.schemas import Chat, LLMResponse, QueryRequest
from src.Gemini import Gemini
from src.lightRag_handler import LightRAGService
from config.common_config import options
import os


def verify_api_key(authorization: str = Header(None)):
    # Get the expected API key from environment variable or config
    expected_api_key = os.getenv("API_KEY")
    
    if not authorization or not expected_api_key:
        # If no API key is configured, skip validation (for development)
        if not expected_api_key:
            return True
        
        raise HTTPException(status_code=401, detail="API key is missing")
    
    # Extract the token from the Authorization header (format: "Bearer <token>")
    try:
        scheme, token = authorization.split(" ", 1)
        if scheme.lower() != "bearer" or token != expected_api_key:
            raise HTTPException(status_code=401, detail="Invalid API key")
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid Authorization header format")
    
    return True


def get_gemini_api_key_from_header(x_gemini_api_key: str = Header(None)):
    # Extract Gemini API key from the custom header
    return x_gemini_api_key


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        app.state.gem = Gemini(model="gemini-2.5-flash-lite")
    except Exception as e:
        print(f"Warning: Could not initialize Gemini client: {e}")
        print("Chat functionality will be disabled until GEMINI_API_KEY is set.")
        app.state.gem = None
    
    try:
        app.state.rag = await LightRAGService.create()
    except Exception as e:
        print(f"Error: Could not initialize RAG service: {e}")
        raise e
    
    yield
    # optional cleanup here

app = FastAPI(lifespan=lifespan)


@app.post("/upload")
async def upload_document(file: UploadFile = File(...), api_key: bool = Depends(verify_api_key), gemini_api_key: str = Depends(get_gemini_api_key_from_header)):
    if not file.filename.endswith((".txt", ".md", ".pdf")):
        raise HTTPException(status_code=400, detail="Unsupported file type")

    content = await file.read()
    text = content.decode("utf-8")

    # Check if we have a Gemini API key available
    if not gemini_api_key and not options.get("gemini_api_key"):
        raise HTTPException(status_code=400, detail="Error: Gemini API Key is required. Please enter your Gemini API Key in the input field above.")

    # Pass the Gemini API key to the RAG service
    rag: LightRAGService = app.state.rag
    try:
        await rag.ingest_text([text], gemini_api_key=gemini_api_key)
        return {
            "status": "successful upload",
        }
    except Exception as e:
        # Handle specific API key related errors
        error_msg = str(e)
        if "GEMINI_API_KEY" in error_msg and ("not set" in error_msg or "missing" in error_msg or "not provided" in error_msg):
            raise HTTPException(status_code=400, detail="Error: Gemini API Key is required. Please enter your Gemini API Key in the input field above.")
        else:
            # Re-raise other exceptions
            raise e

@app.post("/rag_chat")
async def rag_chat(request: QueryRequest, api_key: bool = Depends(verify_api_key), gemini_api_key: str = Depends(get_gemini_api_key_from_header)):
    rag: LightRAGService = app.state.rag
    
    # Check if we have a Gemini API key available
    if not gemini_api_key and not options.get("gemini_api_key"):
        return {"response": "Error: Gemini API Key is required. Please enter your Gemini API Key in the input field above."}
    
    try:
        # Pass the Gemini API key to the query method
        response = await rag.query(request.query, gemini_api_key=gemini_api_key)
        return {"response": response}
    except Exception as e:
        # Handle specific API key related errors
        error_msg = str(e)
        if "GEMINI_API_KEY" in error_msg and ("not set" in error_msg or "missing" in error_msg or "not provided" in error_msg):
            return {"response": "Error: Gemini API Key is required. Please enter your Gemini API Key in the input field above."}
        else:
            # Re-raise other exceptions
            raise e

@app.post("/chat", response_model=None)
async def chat(chat: Chat, gemini_api_key: str = Depends(get_gemini_api_key_from_header)):
    # If a Gemini API key is provided in the request, create a temporary Gemini instance
    if gemini_api_key:
        try:
            temp_gem = Gemini(model="gemini-2.5-flash-lite", api_key=gemini_api_key)
            response = await temp_gem.chat_with_gemini(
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
        except Exception as e:
            return JSONResponse(
                status_code=500,
                content={
                    "status_code": 500,
                    "payload": {"response": f"Error with provided Gemini API key: {str(e)}"}
                }
            )
    
    # Otherwise, use the default Gemini instance
    if not app.state.gem:
        return JSONResponse(
            status_code=500,
            content={
                "status_code": 500,
                "payload": {"response": "Error: Gemini API client not initialized. Please set GEMINI_API_KEY environment variable or provide API key from UI."}
            }
        )
    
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