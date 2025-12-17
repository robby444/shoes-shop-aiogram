import os
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel

load_dotenv()

client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

class ShoeProduct(BaseModel):
    brand: str
    name: str
    description: str

async def analyze_shoe_image(image_bytes: bytes) -> ShoeProduct:
    """
    Аналізує зображення і повертає об'єкт ShoeProduct.
    """
    prompt = """
    Ти експерт із кросівок. Проаналізуй це зображення.
    1. Визнач бренд.
    2. Визнач точну назву моделі.
    3. Напиши короткий, продаючий опис для Instagram (українською мовою, до 150 символів).
    """

    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type="image/jpeg"),
                prompt
            ],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=ShoeProduct
            )
        )
        
        return response.parsed

    except Exception as e:
        print(f"Gemini API Error: {e}")
        return None
