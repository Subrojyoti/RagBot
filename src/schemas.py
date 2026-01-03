from pydantic import BaseModel

class Chat(BaseModel):
    query: str

class LLMResponse(BaseModel):
    response: str
    
class QueryRequest(BaseModel):
    query: str             # <--- Make sure this is 'query', not 'message' or 'text'
    mode: str = "hybrid"