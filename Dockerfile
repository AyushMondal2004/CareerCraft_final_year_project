# 1. Use the official lightweight Python image
FROM python:3.11-slim

# 2. Set environment variables
# Prevents Python from writing .pyc files
ENV PYTHONDONTWRITEBYTECODE=1 
# Keeps Python from buffering stdout/stderr (so you see logs immediately)
ENV PYTHONUNBUFFERED=1

# 3. Set the working directory inside the container
WORKDIR /app

# 4. Install system dependencies
# (Required for some NLP libraries and PDF parsing tools)
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# 5. Install Python Dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 6. Download the spaCy AI Model (CRITICAL STEP)
# We bake this into the image so it doesn't fail at runtime
RUN pip install https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.7.1/en_core_web_sm-3.7.1-py3-none-any.whl

# 7. Copy your actual application code
COPY . .

# 8. Expose the port FastAPI runs on
EXPOSE 8000

# 9. The command to start the server
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]