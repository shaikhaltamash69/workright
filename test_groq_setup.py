"""
Test script to verify Groq API setup
Run this after adding your GROQ_API_KEY to .env
"""
import os
from dotenv import load_dotenv
from groq import Groq

# Load environment variables
load_dotenv()

def test_groq_connection():
    """Test basic Groq LLM connection"""
    api_key = os.getenv("GROQ_API_KEY")
    
    if not api_key or api_key == "your-groq-api-key-here":
        print("❌ GROQ_API_KEY not set in .env file")
        print("\nSteps to fix:")
        print("1. Open .env file")
        print("2. Replace 'your-groq-api-key-here' with your actual Groq API key")
        print("3. Save the file and run this script again")
        return False
    
    print(f"✓ GROQ_API_KEY found (starts with: {api_key[:8]}...)")
    
    try:
        # Initialize Groq client
        client = Groq(api_key=api_key)
        
        # Test with a simple chat completion
        print("\n🧪 Testing Groq API connection...")
        
        response = client.chat.completions.create(
            model="openai/gpt-oss-120b",  # Use the model available on your account
            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful assistant. Respond briefly."
                },
                {
                    "role": "user",
                    "content": "Say 'Hello from WorkRight!' if you can hear me."
                }
            ],
            max_tokens=50,
            temperature=0.1
        )
        
        reply = response.choices[0].message.content
        print(f"✓ Groq API working! Response: {reply}")
        
        # Show usage stats
        print(f"\n📊 API Usage:")
        print(f"   Prompt tokens: {response.usage.prompt_tokens}")
        print(f"   Completion tokens: {response.usage.completion_tokens}")
        print(f"   Total tokens: {response.usage.total_tokens}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error connecting to Groq API:")
        print(f"   {type(e).__name__}: {e}")
        print("\nPossible issues:")
        print("1. Invalid API key")
        print("2. Network connection problem")
        print("3. Rate limit exceeded")
        return False


def test_whisper_setup():
    """Test Whisper availability (we'll test actual STT later with audio)"""
    api_key = os.getenv("GROQ_API_KEY")
    
    if not api_key or api_key == "your-groq-api-key-here":
        return False
    
    print("\n🎤 Whisper STT:")
    print("   Model: whisper-large-v3-turbo (via Groq)")
    print("   Status: Available (will test with audio file later)")
    print("   Limits: 20 requests/min, 2K/day")
    
    return True


def test_tts_setup():
    """Test Google TTS (gTTS) - no API key needed"""
    try:
        from gtts import gTTS
        print("\n🔊 Text-to-Speech:")
        print("   Provider: Google TTS (gTTS)")
        print("   Status: ✓ Installed (no API key needed)")
        print("   Languages: Hindi, Urdu, Arabic, English, and more")
        return True
    except ImportError:
        print("❌ gTTS not installed")
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("WorkRight - Groq API Setup Test")
    print("=" * 60)
    
    llm_ok = test_groq_connection()
    whisper_ok = test_whisper_setup()
    tts_ok = test_tts_setup()
    
    print("\n" + "=" * 60)
    if llm_ok and whisper_ok and tts_ok:
        print("✅ All systems ready!")
        print("\nYou can now:")
        print("1. Generate the Kiro spec (requirements, design, tasks)")
        print("2. Start implementing Task 1 (gratuity calculation)")
    else:
        print("⚠️  Some issues need fixing (see above)")
    print("=" * 60)
