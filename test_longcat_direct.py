"""Direct test of LongCat API"""
import requests
import json

url = "https://api.longcat.chat/openai/v1/chat/completions"
headers = {
    "Authorization": "Bearer ak_1KO5uS4gu0WO3ft99N7hQ14v84s3l",
    "Content-Type": "application/json"
}

data = {
    "model": "LongCat-Flash-Chat",
    "messages": [
        {"role": "user", "content": "Hello, say hi!"}
    ],
    "max_tokens": 100,
    "temperature": 0.7
}

try:
    print("Testing LongCat API...")
    print(f"URL: {url}")
    print(f"Model: {data['model']}")
    print("\nSending request...")
    
    response = requests.post(url, headers=headers, json=data, timeout=10)
    
    print(f"\nStatus Code: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print("\n✅ SUCCESS!")
        print(f"Response: {result['choices'][0]['message']['content']}")
    else:
        print(f"\n❌ Error: {response.status_code}")
        print(response.text)
        
except requests.exceptions.Timeout:
    print("\n❌ Connection Timeout - Cannot reach LongCat API")
    print("This might be a network issue or the service might be unavailable")
except Exception as e:
    print(f"\n❌ Error: {e}")
