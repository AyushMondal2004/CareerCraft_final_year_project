import os
from dotenv import load_dotenv
from groq import Groq

# 1. Load the keys
load_dotenv()
api_key = os.getenv("GROQ_API_KEY")

print(f"🔑 Checking API Key: {api_key[:5]}... (Length: {len(api_key) if api_key else 0})")

if not api_key:
    print("❌ ERROR: GROQ_API_KEY not found. Check your .env file!")
    exit()

# 2. Initialize Client (Synchronous, like your reference)
try:
    client = Groq(api_key=api_key)
    
    print("🤖 Sending request to Groq...")
    completion = client.chat.completions.create(
        model="llama-3.1-8b-instant",  # Let's test if this model works
        messages=[
            {
                "role": "user",
                "content": "Say hello!"
            }
        ]
    )
    print("✅ Success! Response:")
    print(completion.choices[0].message.content)

except Exception as e:
    print(f"\n❌ FAILED. Error details:\n{e}")