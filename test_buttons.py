"""Test Gemini API with button generation"""
import asyncio
import httpx
import os
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = "gemini-2.5-flash"  # Use the model that was working
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"

async def test_button_generation():
    """Test if Gemini can generate buttons correctly"""
    
    system_prompt = """You are an AI assistant for Dev2Production.

When appropriate, suggest 2-4 relevant quick-action buttons at the END of your response using this EXACT format:

[BUTTONS]
{"text": "Button Label", "action": "button_action_id"}
{"text": "Another Button", "action": "another_action"}
[/BUTTONS]

Keep responses under 150 words. Always include buttons for DevOps questions."""

    user_message = "Tell me about your DevOps services"
    
    prompt = f"{system_prompt}\n\n**User Message:**\n{user_message}\n\n**Your Response:**"
    
    api_url = f"{GEMINI_BASE_URL}/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                api_url,
                headers={"Content-Type": "application/json"},
                json={
                    "contents": [{
                        "parts": [{"text": prompt}]
                    }],
                    "generationConfig": {
                        "temperature": 0.7,
                        "maxOutputTokens": 1000,
                    },
                },
            )
            
            print(f"Status: {response.status_code}")
            
            if response.status_code != 200:
                print(f"Error: {response.text}")
                return
            
            data = response.json()
            generated_text = data["candidates"][0]["content"]["parts"][0]["text"]
            
            print("\n=== Generated Response ===")
            print(generated_text)
            print("\n=== Has Buttons ===")
            print("[BUTTONS]" in generated_text)
            
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_button_generation())
