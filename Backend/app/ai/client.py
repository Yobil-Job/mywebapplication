import json
from openai import AsyncOpenAI
from app.config import get_settings

settings = get_settings()

client = AsyncOpenAI(
    api_key=settings.OPENAI_API_KEY,
    base_url="https://models.inference.ai.azure.com",
)


async def call_extraction_ai(user_prompt: str) -> dict:
    system_prompt = (
        "You are a construction project data extraction assistant. "
        "Given the following construction project documents, extract structured data. "
        "Return ONLY valid JSON — no markdown fences, no prose, no explanation."
    )

    response = await client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.1,
        response_format={"type": "json_object"},
        timeout=60.0,
    )

    content = response.choices[0].message.content
    return json.loads(content)


async def call_chat_ai(system_prompt: str, user_prompt: str) -> str:
    response = await client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.3,
        timeout=60.0,
    )

    return response.choices[0].message.content or ""


async def call_vision_ai(
    system_prompt: str,
    user_prompt: str,
    image_urls: list[str],
    temperature: float = 0.2,
) -> str:
    content_parts = [{"type": "text", "text": user_prompt}]
    for url in image_urls:
        content_parts.append({
            "type": "image_url",
            "image_url": {"url": url, "detail": "low"},
        })

    response = await client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": content_parts},
        ],
        temperature=temperature,
        timeout=90.0,
    )

    return response.choices[0].message.content or ""
