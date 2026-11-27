"""
Check which models are available on your Groq account
"""
import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

print("=" * 60)
print("Available Groq Models")
print("=" * 60)

try:
    models = client.models.list()
    
    print("\n📋 Chat/LLM Models:")
    for model in models.data:
        if 'whisper' not in model.id.lower():
            print(f"   • {model.id}")
    
    print("\n🎤 Speech Models:")
    for model in models.data:
        if 'whisper' in model.id.lower():
            print(f"   • {model.id}")
            
except Exception as e:
    print(f"Error: {e}")
    print("\nTrying common Groq model names...")
    
    common_models = [
        "llama-3.3-70b-versatile",
        "llama-3.1-70b-versatile", 
        "llama3-70b-8192",
        "llama3-8b-8192",
        "mixtral-8x7b-32768",
        "gemma-7b-it",
    ]
    
    print("\n🧪 Testing which models work with your account:\n")
    
    for model_name in common_models:
        try:
            response = client.chat.completions.create(
                model=model_name,
                messages=[{"role": "user", "content": "Hi"}],
                max_tokens=5
            )
            print(f"   ✅ {model_name} - WORKS")
        except Exception as e:
            if "model_not_found" in str(e):
                print(f"   ❌ {model_name} - Not available")
            else:
                print(f"   ⚠️  {model_name} - Error: {e}")

print("\n" + "=" * 60)
