import asyncio
from app.db.mongo import connect_to_mongo, close_mongo_connection, db

async def clear_materials():
    print("Connecting to DB...")
    await connect_to_mongo()
    
    print("🗑️  Deleting ALL cached study materials...")
    # This wipes the 'materials' collection clean so we force fresh searches
    await db.client["careercraft_db"]["materials"].delete_many({})
    
    print("✅ Cache cleared.")
    await close_mongo_connection()

if __name__ == "__main__":
    asyncio.run(clear_materials())