import certifi
from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings

class Database:
    client: AsyncIOMotorClient = None

db = Database()

async def get_database():
    return db.client["careercraft_db"]

async def connect_to_mongo():
    print("🔄 Connecting to MongoDB...")
    try:
        # STRATEGY: The "Windows Fix"
        # We allow invalid certificates and hostnames.
        # This bypasses the 'TLSV1_ALERT_INTERNAL_ERROR' completely.
        db.client = AsyncIOMotorClient(
            settings.MONGO_URI,
            tls=True,
            tlsAllowInvalidCertificates=True,  # Bypasses the SSL Handshake Block
            tlsAllowInvalidHostnames=True,     # Bypasses Hostname Mismatches
            serverSelectionTimeoutMS=5000
        )
        
        # Test connection
        await db.client.admin.command('ping')
        print("✅ Connected to MongoDB Atlas (Local Windows Mode)")
        
    except Exception as e:
        print(f"❌ Connection Failed: {e}")
        print("💡 TIP: Check your .env file or try a mobile hotspot.")

async def close_mongo_connection():
    if db.client:
        db.client.close()
        print("🛑 MongoDB connection closed")