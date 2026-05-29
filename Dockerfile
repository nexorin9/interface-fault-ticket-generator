# Build stage for Python API
FROM python:3.11-slim as python-stage

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy Python source
COPY src/ ./src/
COPY data/ ./data/

EXPOSE 8000

# Run FastAPI
CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]

# Build stage for Node.js CLI
FROM node:20-slim as node-stage

WORKDIR /app

# Install dependencies
COPY package*.json ./
RUN npm install && npm run build

# Copy TypeScript source and dist
COPY src/ ./src/
COPY dist/ ./dist/
COPY tsconfig.json ./

# CLI entrypoint
ENTRYPOINT ["node", "dist/cli.js"]