"""Test Gemini API to find the correct endpoint"""
import httpx
import json

API_KEY = "AIzaSyABX9S4akCscm1FUFrqME0D5wM5hDdeAFs"

# Test different endpoint combinations
endpoints = [
    "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent",
    "https://generativelanguage.googleapis.com/v1/models/gemini-1.5-flash:generateContent",
    "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash-latest:generateContent",
    "https://generativelanguage.googleapis.com/v1/models/gemini-1.5-flash-latest:generateContent",
]

test_payload = {
    "contents": [{
        "parts": [{"text": "Say hello in one word"}]
    }],
    "generationConfig": {
        "temperature": 0.7,
        "maxOutputTokens": 50,
    }
}

print("Testing Gemini API endpoints...\n")

for endpoint in endpoints:
    url = f"{endpoint}?key={API_KEY}"
    print(f"Testing: {endpoint}")
    
    try:
        response = httpx.post(
            url,
            headers={"Content-Type": "application/json"},
            json=test_payload,
            timeout=10.0
        )
        
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            if "candidates" in data:
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                print(f"✅ SUCCESS! Response: {text}")
                print(f"Working endpoint: {endpoint}\n")
                break
        else:
            print(f"❌ Error: {response.text[:200]}\n")
            
    except Exception as e:
        print(f"❌ Exception: {str(e)[:200]}\n")
