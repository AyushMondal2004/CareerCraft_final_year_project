import sys
import uvicorn
import asyncio

if __name__ == "__main__":
    # 🛑 FORCE WINDOWS TO USE THE CORRECT EVENT LOOP 🛑
    # We do this here, BEFORE starting the server
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    # Start Uvicorn programmatically
    uvicorn.run(
        "app.main:app", 
        host="127.0.0.1", 
        port=8000, 
        reload=True
    )