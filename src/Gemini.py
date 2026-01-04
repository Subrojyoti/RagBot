from google import genai
from src.schemas import LLMResponse
from src.all_prompts import Gemini_Chat_Prompt
from config.common_config import options
class Gemini:
    def __init__(self, model: str="gemini-2.5-flash-lite", api_key: str = None):
        self.__model = model
        # Use provided API key, or fallback to environment variable
        api_key = api_key if api_key else options["gemini_api_key"]
        if not api_key:
            raise ValueError("GEMINI_API_KEY is not set in environment variables")
        self.__client = genai.Client(api_key=api_key)
        
    async def chat_with_gemini(self, user_message: str, response_format: LLMResponse):
        response = await self.__client.aio.models.generate_content(
            model = self.__model,
            contents = user_message,
            config={
                "response_mime_type": "application/json",
                "response_json_schema": response_format.model_json_schema(),
                "system_instruction": Gemini_Chat_Prompt
            }
        )
        return response.text
    
    async def custom_google_embed(self, text: str):
        response = await self.__client.aio.models.embed_content(
            model = "gemini-embedding-001",
            contents=text
        )
        return response.embeddings
    
    async def test_gemini(self, user_message: str, response_format: LLMResponse):
        response = await self.chat_with_gemini(user_message, response_format)
        print(response)
    
if __name__ == "__main__":
    import asyncio
    gem = Gemini(model="gemini-2.5-flash")
    user_message = "Tell me about DNS in 3 sentences"
    asyncio.run(gem.test_gemini(user_message, LLMResponse))
        