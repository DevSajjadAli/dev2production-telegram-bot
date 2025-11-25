"""List available Gemini models"""
import httpx
import json

API_KEY = "AIzaSyABX9S4akCscm1FUFrqME0D5wM5hDdeAFs"

# List models endpoints
endpoints = [
    "https://generativelanguage.googleapis.com/v1beta/models",
    "https://generativelanguage.googleapis.com/v1/models",
]

print("Querying available Gemini models...\n")

for endpoint in endpoints:
    url = f"{endpoint}?key={API_KEY}"
    print(f"Endpoint: {endpoint}")
    
    try:
        response = httpx.get(url, timeout=10.0)
        
        if response.status_code == 200:
            data = response.json()
            if "models" in data:
                print(f"✅ Found {len(data['models'])} models:\n")
                for model in data["models"]:
                    model_name = model.get("name", "Unknown")
                    display_name = model.get("displayName", "")
                    supported_methods = model.get("supportedGenerationMethods", [])
                    
                    # Only show models that support generateContent
                    if "generateContent" in supported_methods:
                        print(f"  📌 {model_name}")
                        print(f"     Display: {display_name}")
                        print(f"     Methods: {', '.join(supported_methods)}")
                        print()
                
                print("\n" + "="*60 + "\n")
                break
        else:
            print(f"❌ Status {response.status_code}: {response.text[:300]}\n")
            
    except Exception as e:
        print(f"❌ Exception: {str(e)}\n")
