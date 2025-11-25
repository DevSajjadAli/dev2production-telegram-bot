"""Test Gemini API integration"""
import asyncio
import httpx


async def test_gemini():
    api_key = "AIzaSyABX9S4akCscm1FUFrqME0D5wM5hDdeAFs"
    base_url = "https://generativelanguage.googleapis.com/v1beta"
    model = "gemini-1.5-flash"
    
    api_url = f"{base_url}/models/{model}:generateContent?key={api_key}"
    
    test_prompt = "Hello! Can you tell me what DevOps is in one sentence?"
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                api_url,
                headers={
                    "Content-Type": "application/json",
                },
                json={
                    "contents": [{
                        "parts": [{"text": test_prompt}]
                    }],
                    "generationConfig": {
                        "temperature": 0.7,
                        "maxOutputTokens": 500,
                    },
                },
            )
            
            print(f"Status Code: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print("\n✅ Gemini API Response:")
                print(data)
                
                if "candidates" in data:
                    text = data["candidates"][0]["content"]["parts"][0]["text"]
                    print(f"\n📝 Generated Text:\n{text}")
                else:
                    print("\n❌ No candidates in response")
            else:
                print(f"\n❌ Error: {response.status_code}")
                print(response.text)
                
    except Exception as e:
        print(f"\n❌ Exception: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_gemini())
