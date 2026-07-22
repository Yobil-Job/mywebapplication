import asyncio, json
from app.ai.client import call_extraction_ai

async def test():
    result = await call_extraction_ai("Return a JSON object with key 'test' and value 'hello'")
    print("AI response:", json.dumps(result, indent=2))

asyncio.run(test())
