import asyncio
import os
import numpy as np
from google import genai 
from lightrag import LightRAG, QueryParam
from lightrag.utils import setup_logger, EmbeddingFunc
from lightrag.llm.gemini import gemini_model_complete
from config.common_config import options

# 1. Setup Logger
setup_logger("lightrag", level="INFO")

# 2. Define a STANDALONE embedding function (Fixes the Pickle/Lock Error)
# We do not use the 'Gemini' class here to avoid carrying thread locks.
async def embedding_wrapper(texts: list[str], gemini_api_key: str = None) -> np.ndarray:
    try:
        # Use the provided Gemini API key, fallback to environment variable
        api_key = gemini_api_key if gemini_api_key else options["gemini_api_key"]
        if not api_key:
            raise ValueError("GEMINI_API_KEY is not set in environment variables or request")
        
        # Create a fresh client for every call (cheap operation)
        client = genai.Client(api_key=api_key)
        
        # Call the API using the standard text-embedding-004 model
        # text-embedding-004 defaults to 768 dimensions
        response = await client.aio.models.embed_content(
            model="text-embedding-004", 
            contents=texts
        )
        
        # 3. Extract the actual vector data (Fixes the Data Format/Count Error)
        # The new SDK returns a list of objects. We must extract the '.values' from each.
        if hasattr(response.embeddings[0], 'values'):
            data = [e.values for e in response.embeddings]
        else:
            data = response.embeddings # Fallback for older formats

        # 4. Strict Count Validation
        # If we asked for 1 embedding but got more, we force-slice the list.
        if len(data) > len(texts):
            # print(f"⚠️ Mismatch detected: Input {len(texts)} vs Output {len(data)}. Trimming...")
            data = data[:len(texts)]
            
        return np.array(data)

    except Exception as e:
        print(f"❌ Embedding Error: {e}")
        # Return a zero vector as a last-resort fallback to prevent crash, 
        # or re-raise if you want it to stop.
        raise e

class LightRAGService:
    def __init__(self, rag: LightRAG):
        self.rag = rag
    
    @classmethod
    async def create_with_api_key(cls, gemini_api_key: str = None):
        # 5. Configure LightRAG with the provided API key
        embedding_func_conf = EmbeddingFunc(
            embedding_dim=768,      # text-embedding-004 uses 768 dims
            max_token_size=8192,
            func=lambda texts: embedding_wrapper(texts, gemini_api_key)  # Use our standalone function with API key
        )
        
        rag = LightRAG(
            working_dir=options["WORKING_DIR"],
            embedding_func=embedding_func_conf,
            llm_model_func=gemini_model_complete,
            llm_model_name="gemini-2.5-flash-lite"
        )
        
        await rag.initialize_storages()
        return cls(rag)

    @classmethod
    async def create(cls):
        # 5. Configure LightRAG
        embedding_func_conf = EmbeddingFunc(
            embedding_dim=768,      # text-embedding-004 uses 768 dims
            max_token_size=8192,
            func=embedding_wrapper  # Use our standalone function
        )
        
        rag = LightRAG(
            working_dir=options["WORKING_DIR"],
            embedding_func=embedding_func_conf,
            llm_model_func=gemini_model_complete,
            llm_model_name="gemini-2.5-flash-lite"
        )
        
        await rag.initialize_storages()
        return cls(rag)
    
    async def ingest_text(self, text: list[str], gemini_api_key: str = None):
        # Temporarily update both the options and environment variables with the provided API key
        original_api_key = options.get("gemini_api_key")
        original_env_key = os.environ.get("GEMINI_API_KEY")
        original_env_binding_key = os.environ.get("LLM_BINDING_API_KEY")
        
        if gemini_api_key:
            options["gemini_api_key"] = gemini_api_key
            os.environ["GEMINI_API_KEY"] = gemini_api_key
            os.environ["LLM_BINDING_API_KEY"] = gemini_api_key
        
        try:
            await self.rag.ainsert(input=text)
        finally:
            # Restore the original API key and environment variables
            options["gemini_api_key"] = original_api_key
            if original_env_key is not None:
                os.environ["GEMINI_API_KEY"] = original_env_key
            elif "GEMINI_API_KEY" in os.environ:
                del os.environ["GEMINI_API_KEY"]
            
            if original_env_binding_key is not None:
                os.environ["LLM_BINDING_API_KEY"] = original_env_binding_key
            elif "LLM_BINDING_API_KEY" in os.environ:
                del os.environ["LLM_BINDING_API_KEY"]

    async def query(self, question: str, gemini_api_key: str = None):
        # Temporarily update both the options and environment variables with the provided API key
        original_api_key = options.get("gemini_api_key")
        original_env_key = os.environ.get("GEMINI_API_KEY")
        original_env_binding_key = os.environ.get("LLM_BINDING_API_KEY")
        
        if gemini_api_key:
            options["gemini_api_key"] = gemini_api_key
            os.environ["GEMINI_API_KEY"] = gemini_api_key
            os.environ["LLM_BINDING_API_KEY"] = gemini_api_key
        
        try:
            return await self.rag.aquery(
                question,
                param=QueryParam(mode="hybrid", top_k=3),
            )
        finally:
            # Restore the original API key and environment variables
            options["gemini_api_key"] = original_api_key
            if original_env_key is not None:
                os.environ["GEMINI_API_KEY"] = original_env_key
            elif "GEMINI_API_KEY" in os.environ:
                del os.environ["GEMINI_API_KEY"]
            
            if original_env_binding_key is not None:
                os.environ["LLM_BINDING_API_KEY"] = original_env_binding_key
            elif "LLM_BINDING_API_KEY" in os.environ:
                del os.environ["LLM_BINDING_API_KEY"]

async def test(query: str):
    print("Initializing LightRAG...")
    service = await LightRAGService.create()
    
    text = ["My name is Subrojyoti Paul. I have a bachelors degree in Mathematics and masters in computer application with a cgpa of 9.01. I'm currently working at netenrich as a Backend Engineer intern"]
    
    print("Ingesting text...")
    await service.ingest_text(text)
    
    print("Querying...")
    response = await service.query(query)
    print("\nResponse:")
    print(response)

if __name__ =="__main__":
    asyncio.run(test(query="How many degrees do Subrojyoti Paul have and what's his profession"))