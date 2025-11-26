"""Test dual LLM provider setup"""
import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from src.services.llm_adapter import LLMAdapter
from dotenv import load_dotenv

load_dotenv()

async def test_llm_providers():
    """Test LongCat and Gemini with fallback logic"""
    
    adapter = LLMAdapter()
    
    print("=" * 60)
    print("Testing Dual LLM Provider Setup")
    print("=" * 60)
    
    # Check status
    status = await adapter.check_quota()
    print(f"\n📊 Provider Status:")
    print(f"  Primary: {status['primary']['provider']} - {status['primary']['status']}")
    if status['primary']['model']:
        print(f"    Model: {status['primary']['model']}")
    print(f"  Fallback: {status['fallback']['provider']} - {status['fallback']['status']}")
    if status['fallback']['model']:
        print(f"    Model: {status['fallback']['model']}")
    
    # Test message
    test_message = "Tell me about your DevOps services in 2 sentences"
    
    print(f"\n📝 Test Query: {test_message}")
    print("\n🔄 Generating response...\n")
    
    try:
        response = await adapter.generate_response(
            user_message=test_message,
            conversation_history=[]
        )
        
        print("=" * 60)
        print("✅ RESPONSE RECEIVED")
        print("=" * 60)
        print(response)
        print("\n" + "=" * 60)
        
        if "[BUTTONS]" in response:
            print("✅ Response includes interactive buttons")
        else:
            print("ℹ️  No buttons in this response")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_llm_providers())
