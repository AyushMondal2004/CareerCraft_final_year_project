import os
from pymongo import MongoClient
import certifi
from dotenv import load_dotenv

load_dotenv()

def test_sync_connection():
    uri = os.getenv("MONGO_URI")
    print(f"Testing Synchronous Connection to: {uri.split('@')[1] if '@' in uri else 'MongoDB'}...")
    
    try:
        # Pymongo (Synchronous) is often more stable on Windows than Motor
        client = MongoClient(
            uri,
            tls=True,
            tlsAllowInvalidCertificates=True,
            serverSelectionTimeoutMS=5000
        )
        
        # Force a command to check connection
        client.admin.command('ping')
        print("✅ SUCCESS! Synchronous connection works.")
        print("If this works, the issue is 100% Python's AsyncIO on Windows.")
        
    except Exception as e:
        print(f"❌ FAIL: {e}")

if __name__ == "__main__":
    test_sync_connection()