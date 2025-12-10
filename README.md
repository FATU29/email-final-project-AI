# AI Service - FastAPI Backend

A production-ready FastAPI backend for AI services with OpenAI integration.

## Architecture

This project follows best practices with a clean, flat structure (no `app` folder):

```
ai/
├── main.py                 # FastAPI application entry point
├── config.py              # Configuration and environment variables
├── services/              # Business logic layer
│   ├── __init__.py
│   └── openai_service.py  # OpenAI API integration
├── routers/               # API route handlers
│   ├── __init__.py
│   ├── chat.py           # Chat endpoints
│   └── email.py          # Email AI endpoints (summarization, semantic search)
├── schemas/               # Pydantic models for validation
│   ├── __init__.py
│   ├── chat.py           # Chat request/response schemas
│   └── email.py          # Email request/response schemas
├── utils/                 # Utility functions
│   ├── __init__.py
│   └── exceptions.py     # Exception handlers
├── pyproject.toml         # Dependencies and project config
└── .env.example          # Environment variables template
```

## Setup

1. **Install dependencies:**
   ```bash
   uv sync
   ```

2. **Create `.env` file:**
   ```bash
   cp .env.example .env
   ```

3. **Set your OpenAI API key:**
   ```env
   OPEN_AI_KEY=your_openai_api_key_here
   ```

## Running the Server

### Development Mode
```bash
uv run fastapi dev
```

### Production Mode
```bash
uv run python main.py
```

The server will start on `http://localhost:8000`

## API Endpoints

### Health Check
- `GET /` - Root endpoint
- `GET /health` - Health check

### Chat Endpoints
- `POST /api/v1/chat/completion` - Chat completion with full message history
- `POST /api/v1/chat/generate` - Simple text generation from a prompt

### Email AI Endpoints
- `POST /api/v1/email/summarize` - Generate a concise summary of a single email (optimized for Kanban cards)
- `POST /api/v1/email/summarize/batch` - Generate summaries for multiple emails concurrently
- `POST /api/v1/email/search/semantic` - Perform semantic search to find relevant emails based on query intent

## API Documentation

Once the server is running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Example Usage

### Chat Completion
```bash
curl -X POST "http://localhost:8000/api/v1/chat/completion" \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [
      {"role": "system", "content": "You are a helpful assistant."},
      {"role": "user", "content": "Hello, how are you?"}
    ]
  }'
```

### Text Generation
```bash
curl -X POST "http://localhost:8000/api/v1/chat/generate" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Explain quantum computing in simple terms",
    "system_prompt": "You are a science teacher."
  }'
```

### Email Summarization
```bash
curl -X POST "http://localhost:8000/api/v1/email/summarize" \
  -H "Content-Type: application/json" \
  -d '{
    "subject": "Meeting Tomorrow",
    "from_email": "colleague@example.com",
    "body": "Hi, we need to discuss the project timeline...",
    "max_length": 200
  }'
```

### Batch Email Summarization
```bash
curl -X POST "http://localhost:8000/api/v1/email/summarize/batch" \
  -H "Content-Type: application/json" \
  -d '{
    "emails": [
      {
        "email_id": "123",
        "subject": "Meeting Tomorrow",
        "from_email": "colleague@example.com",
        "body": "Email content here..."
      }
    ],
    "max_length": 200
  }'
```

### Semantic Email Search
```bash
curl -X POST "http://localhost:8000/api/v1/email/search/semantic" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "emails about project deadlines",
    "emails": [
      {
        "email_id": "123",
        "subject": "Project Update",
        "from_email": "manager@example.com",
        "body": "The deadline is approaching..."
      }
    ],
    "top_k": 5
  }'
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `OPEN_AI_KEY` | OpenAI API key (required) | - |
| `OPENAI_MODEL` | OpenAI model to use | `gpt-4o-mini` |
| `OPENAI_MAX_TOKENS` | Maximum tokens to generate | `1000` |
| `OPENAI_TEMPERATURE` | Sampling temperature | `0.7` |
| `DEBUG` | Enable debug mode | `false` |
| `HOST` | Server host | `0.0.0.0` |
| `PORT` | Server port | `8000` |

## Project Structure Principles

1. **Flat Structure**: No `app` folder - all modules at root level
2. **Separation of Concerns**: Services, routers, schemas, and utils are separated
3. **Type Safety**: Pydantic models for request/response validation
4. **Error Handling**: Global exception handlers for consistent error responses
5. **Configuration**: Centralized config management with environment variables
6. **Async/Await**: All API operations are async for better performance

## Adding New Features

1. **New Service**: Add to `services/` directory
2. **New Endpoint**: Create router in `routers/` and include in `main.py`
3. **New Schema**: Add Pydantic models to `schemas/`
4. **New Utility**: Add helper functions to `utils/`

