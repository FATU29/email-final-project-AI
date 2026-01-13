# KIẾN TRÚC PHÂN LỚP - AI SERVICE

## Tổng Quan

AI Service trong đồ án Email Management sử dụng **Layered Architecture** (Kiến trúc phân lớp) tương tự như Backend, nhưng được tối ưu hóa cho các AI operations như email summarization, semantic search, và chat completions. Service này được xây dựng trên FastAPI (Python) và tích hợp với OpenAI API để cung cấp các tính năng AI-powered cho hệ thống.

Layered Architecture của AI Service chia thành **4 layers chính**:

```
┌─────────────────────────────────────────────────────┐
│           PRESENTATION LAYER (Router)                │
│    FastAPI Routers - HTTP Endpoints                 │
│    - Request validation                             │
│    - Response serialization                         │
│    - Error handling                                 │
└─────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────┐
│         BUSINESS LOGIC LAYER (Service)              │
│    Domain Services - AI Operations                  │
│    - Email summarization logic                      │
│    - Semantic search orchestration                  │
│    - Batch processing                               │
│    - Rate limiting & retries                        │
└─────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────┐
│       INTEGRATION LAYER (External Services)         │
│    OpenAI Service - API Client                      │
│    - Chat completions                               │
│    - Text generation                                │
│    - Embeddings generation                          │
└─────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────┐
│           UTILITY LAYER (Helpers)                   │
│    Utils & Schemas - Support Functions              │
│    - Prompt builders                                │
│    - Text processing                                │
│    - Data validation (Pydantic)                     │
└─────────────────────────────────────────────────────┘
```

### Đặc Điểm Kiến Trúc

- **Separation of Concerns**: Mỗi layer có trách nhiệm rõ ràng, không overlap
- **Dependency Direction**: Luôn từ trên xuống dưới (Router → Service → OpenAI → Utils)
- **Async/Await Pattern**: Tất cả operations đều async cho high performance
- **Type Safety**: Sử dụng Pydantic schemas để đảm bảo type safety và validation
- **Error Handling**: Hierarchical exception handling từ utils → services → routers
- **Stateless Design**: Không có database, chỉ process requests và return responses

---

## 1. PRESENTATION LAYER (Router)

### Vai Trò

Presentation Layer trong AI Service là nơi tiếp nhận HTTP requests từ clients (Backend service, Frontend), định nghĩa API endpoints với FastAPI routing system, validate input data thông qua Pydantic schemas để đảm bảo dữ liệu đầu vào hợp lệ trước khi xử lý, serialize responses thành JSON format chuẩn RESTful, và handle exceptions từ các layers bên dưới để convert thành HTTP error responses với status codes và error messages phù hợp. Layer này đóng vai trò như một "gatekeeper" - chỉ cho phép valid requests đi qua, reject invalid requests ngay lập tức với clear error messages, và đảm bảo API contract (OpenAPI/Swagger spec) được tuân thủ nghiêm ngặt. FastAPI tự động generate OpenAPI documentation từ route definitions và Pydantic schemas, giúp clients (như Backend Java service) dễ dàng integrate với AI service thông qua auto-generated API specs. Router layer cũng implement request logging để track incoming requests, monitor performance metrics (response time, success rate), và facilitate debugging khi có issues. Dependency injection được sử dụng extensively - service instances được inject vào router functions, giúp code testable và maintainable. CORS middleware được configure ở main.py để allow cross-origin requests từ Frontend (khi Frontend gọi AI service directly cho streaming responses), và global exception handler catch tất cả unhandled exceptions để prevent crashes và return consistent error responses.

### Cấu Trúc

```
routers/
├── __init__.py                → Router exports
├── email.py                   → Email AI endpoints
│   ├── POST /api/v1/email/summarize              → Single email summarization
│   ├── POST /api/v1/email/summarize/batch        → Batch summarization
│   ├── POST /api/v1/email/embedding              → Generate email embedding
│   ├── POST /api/v1/email/embedding/batch        → Batch embeddings
│   ├── POST /api/v1/email/search                 → Semantic search
│   └── POST /api/v1/email/embedding/search       → Embedding-based search
│
└── chat.py                    → Chat AI endpoints
    ├── POST /api/v1/chat/completion              → Chat completion
    └── POST /api/v1/chat/generate                → Text generation
```

### Trách Nhiệm Cụ Thể

Presentation Layer có năm trách nhiệm chính được thực hiện một cách tự động và nhất quán thông qua FastAPI framework và Pydantic validation system. Trách nhiệm đầu tiên là Request Parsing & Validation - việc parse incoming HTTP requests (JSON body, query parameters, path parameters) thành Python objects và validate chúng theo schemas được định nghĩa. Khi một POST request đến `/api/v1/email/summarize` endpoint với JSON body, FastAPI tự động deserialize JSON thành EmailSummarizationRequest Pydantic model, trigger validation process kiểm tra required fields (subject, from_email, body) có tồn tại không, field types có đúng không (string, int, etc.), string lengths có trong giới hạn không (max_length phải >= 50 và <= 2000), email format có hợp lệ không nếu field được annotate với EmailStr, và các custom validators nếu có. Nếu validation fails, Pydantic throw ValidationError, FastAPI catch và automatically return HTTP 422 Unprocessable Entity response với detailed error information - field nào bị lỗi, lỗi gì, value nào được provided, giúp client dễ dàng debug và fix request. Validation ở Router layer này critical để prevent invalid data đi sâu vào system, avoid wasting OpenAI API calls với invalid inputs (tốn tiền), và provide immediate feedback cho clients. Trách nhiệm thứ hai là Service Orchestration - việc delegate business logic execution cho appropriate service layers. Router không chứa business logic, chỉ act như một thin wrapper gọi service methods với validated inputs. Ví dụ endpoint `/summarize` nhận EmailSummarizationRequest, validate xong thì call `await email_service.summarize_email(request)`, return EmailSummarizationResponse. Router decide service nào cần gọi based on endpoint logic - endpoint `/summarize/batch` gọi `email_service.summarize_emails_batch()` để process multiple emails concurrently, endpoint `/embedding` gọi `embedding_service.generate_embedding()` để generate vector embeddings. Async/await pattern được sử dụng extensively - tất cả service calls đều async, allowing FastAPI event loop handle multiple requests concurrently without blocking, critical cho performance khi mỗi OpenAI API call có thể mất 1-3 seconds. Router cũng handle timeouts - nếu service call không return trong configured timeout (60 seconds default), FastAPI raise TimeoutError và return 504 Gateway Timeout. Trách nhiệm thứ ba là Response Serialization - việc convert service layer returns (Python objects, Pydantic models) thành HTTP responses với proper status codes và JSON format. Service layer return EmailSummarizationResponse object, router specify `response_model=EmailSummarizationResponse` trong decorator, FastAPI automatically serialize object thành JSON using Pydantic's JSON encoder, set Content-Type header to application/json, và return với status code 200 OK. Response models define exactly những fields nào được exposed trong API - ví dụ internal fields như processing_time, api_call_count không được include trong response model nên clients không thấy, maintain clean API contract và avoid leaking implementation details. Status codes được set appropriately - 200 OK cho successful operations, 201 Created cho resource creation (không dùng nhiều trong AI service vì stateless), 400 Bad Request cho client errors, 500 Internal Server Error cho server errors, 502 Bad Gateway cho OpenAI API failures. Trách nhiệm thứ tư là Error Handling & Translation - việc catch exceptions từ service layer và convert thành meaningful HTTP error responses với proper status codes. Router wrap service calls trong try-except blocks, catch specific exception types (AIServiceError, InvalidRequestError, OpenAIAPIError, ConfigurationError) được define trong utils/exceptions.py, và map chúng tới appropriate HTTP responses. OpenAIAPIError (khi OpenAI API fails) được translate thành 502 Bad Gateway với message explaining external service issue, ConfigurationError (khi OpenAI API key missing) return 500 Internal Server Error vì đây là server configuration problem, InvalidRequestError (khi request data invalid sau khi pass schema validation - business rule violations) return 400 Bad Request với specific error message explaining what's wrong. Generic Exception catch-all ở cuối handle bất kỳ unexpected errors nào, log full stack trace cho debugging, nhưng return sanitized error message cho client để avoid exposing sensitive information như file paths, internal variable names, hay database schemas. Error responses follow consistent format - ErrorResponse Pydantic model với fields `error` (error type), `message` (human-readable description), `details` (optional additional info), ensuring clients có thể parse errors consistently across all endpoints. Trách nhiệm thứ năm là API Documentation - việc provide comprehensive, auto-generated API documentation thông qua OpenAPI/Swagger spec. FastAPI tự động generate OpenAPI schema từ route definitions, Pydantic models, docstrings, và type annotations. Developers access interactive API docs tại `/docs` (Swagger UI) hoặc `/redoc` (ReDoc), test endpoints directly từ browser, xem request/response schemas, examples, error responses. Docstrings trong router functions become endpoint descriptions trong API docs, helping clients understand purpose của mỗi endpoint. Pydantic Field descriptions và examples được include trong schema, making API self-documenting. Response status codes và error models được documented thông qua `responses` parameter trong route decorator, showing clients all possible responses từ endpoint. API versioning được implement thông qua URL prefix `/api/v1/`, allowing future versions `/api/v2/` without breaking existing clients.

### Code Example

```python
# routers/email.py
@router.post(
    "/summarize",
    response_model=EmailSummarizationResponse,
    status_code=status.HTTP_200_OK,
    responses={
        400: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
    },
)
async def summarize_email(request: EmailSummarizationRequest):
    """
    Generate a concise summary of an email using OpenAI.

    This endpoint takes email content and returns a brief, actionable summary
    optimized for Kanban card display.
    """
    try:
        # Delegate to service layer
        return await email_service.summarize_email(request)
    except AIServiceError as e:
        # Translate AI errors to HTTP errors
        raise handle_ai_service_error(e)
    except Exception as e:
        # Catch-all for unexpected errors
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unexpected error: {str(e)}",
        )
```

---

## 2. BUSINESS LOGIC LAYER (Service)

### Vai Trò

Business Logic Layer là trái tim của AI Service, nơi implement tất cả core AI operations và business rules, orchestrate complex workflows involving multiple external API calls, manage performance optimizations như batch processing và concurrency, và ensure service reliability thông qua error handling, retries, và fallback mechanisms. Layer này chứa ba service classes chính: EmailService handle email-specific AI operations (summarization, semantic search), OpenAIService là low-level client wrapper cho OpenAI API (chat completions, text generation), và EmbeddingService specialize trong generating text embeddings cho semantic search functionality. Services implement sophisticated logic không chỉ là simple pass-through calls tới OpenAI API mà còn include pre-processing (clean email bodies, truncate long texts, build optimized prompts), post-processing (parse OpenAI responses, extract relevant information, format results), performance optimization (batch multiple requests together, use asyncio.gather cho concurrent processing), cost optimization (minimize token usage thông qua smart truncation, cache frequently-used prompts), và error resilience (handle rate limits, implement exponential backoff retries, provide graceful degradation khi API unavailable). Business logic layer cũng enforce domain-specific constraints - ví dụ email summaries phải 2-3 sentences maximum cho Kanban card display, semantic search results phải có minimum relevance score 0.3 để filter out irrelevant results, batch operations limit 10 concurrent requests để avoid overwhelming OpenAI API. Services là stateless - không maintain state giữa requests, mỗi request được process independently, allowing horizontal scaling (run multiple instances of AI service) và easier debugging (no shared state bugs). Dependency injection pattern được sử dụng - OpenAIService và EmbeddingService được inject vào EmailService, facilitating testing (mock dependencies) và loose coupling between components.

### Cấu Trúc

```
services/
├── __init__.py                → Service exports
│
├── email_service.py           → Email AI operations (445 lines)
│   ├── summarize_email()                  → Single email summary
│   ├── summarize_emails_batch()           → Batch summarization
│   ├── semantic_search()                  → AI-powered search
│   ├── generate_embedding()               → Single embedding
│   ├── generate_embeddings_batch()        → Batch embeddings
│   └── embedding_search()                 → Vector similarity search
│
├── openai_service.py          → OpenAI API client (138 lines)
│   ├── chat_completion()                  → Chat API wrapper
│   └── generate_text()                    → Simple text generation
│
└── embedding_service.py       → Embedding operations (171 lines)
    ├── generate_embedding()               → Single embedding
    ├── generate_embeddings_batch()        → Batch embeddings
    └── calculate_similarity()             → Cosine similarity
```

### Trách Nhiệm Cụ Thể

Business Logic Layer có sáu trách nhiệm cốt lõi making AI Service intelligent, efficient, và reliable. Trách nhiệm đầu tiên là Text Pre-processing & Optimization - việc clean, normalize, và optimize text inputs trước khi gửi đến OpenAI API để maximize quality của results và minimize costs. Email bodies thường chứa HTML tags, excessive whitespace, quoted replies, signatures, disclaimers - EmailService sử dụng clean_email_body() utility function để strip HTML tags using regex, remove consecutive newlines (\\n\\n\\n → \\n\\n), trim leading/trailing whitespace, remove email signatures (common patterns like "Sent from my iPhone", "Best regards"), và extract main content body by removing quoted text (lines starting with > or matching reply patterns). Sau khi clean, text được truncate nếu quá dài - MAX_EMAIL_BODY_LENGTH = 10000 characters để avoid hitting OpenAI's token limits (4096 tokens ≈ 16000 chars) và reduce API costs. Truncation logic intelligent - không cut giữa word hay sentence, tìm nearest sentence boundary để preserve readability. Prompt engineering cũng là part của optimization - EmailService sử dụng pre-built prompts từ utils/prompts.py, inject email subject/from/body vào template, và add specific instructions như "2-3 sentences maximum" hoặc "focus on action items" để guide OpenAI generate desired output format. Token calculation được implement - calculate_max_tokens(request.max_length) estimate số tokens needed based on requested summary length, set max_tokens parameter trong OpenAI call để avoid over-generation và reduce costs. Trách nhiệm thứ hai là Batch Processing & Concurrency - việc process multiple items simultaneously để dramatically improve performance và user experience. Khi Backend gửi 50 emails cần summarize (populate Kanban board), thay vì process sequentially (50 emails × 2 seconds/email = 100 seconds total), EmailService.summarize_emails_batch() sử dụng asyncio.gather() để process concurrently với MAX_CONCURRENT_REQUESTS = 10 limit. Implementation divide 50 emails thành 5 batches of 10, process mỗi batch concurrently using asyncio.gather(\*[summarize_email(email) for email in batch]), wait for all 10 summaries trong batch hoàn thành (takes 2-3 seconds - time của slowest request), rồi proceed với batch tiếp theo. Total time: 5 batches × 3 seconds = 15 seconds thay vì 100 seconds - 6.7x speedup. Concurrent limit 10 là critical để avoid overwhelming OpenAI API (rate limits), prevent connection pool exhaustion, và maintain stability. Error handling trong batch processing sophisticated - nếu 1 email trong batch fails (OpenAI timeout, invalid content), không fail entire batch mà catch exception cho email đó, log error, continue với remaining emails, và return partial results với error noted cho failed emails. Clients receive mix của successful summaries và error messages, có thể retry failed ones individually. Trách nhiệm thứ ba là Semantic Search Orchestration - việc implement AI-powered search functionality allowing users tìm emails using natural language queries không cần exact keyword matches. Semantic search workflow phức tạp: (1) User query "emails about project deadline extension" được convert thành embedding vector (1536 dimensions) using EmbeddingService, (2) EmailService retrieve embeddings của tất cả user's emails từ Backend (Backend store embeddings trong MongoDB sau khi generate lần đầu), (3) Calculate cosine similarity giữa query embedding và mỗi email embedding - similarity score 0-1 indicating relevance, (4) Filter results by MIN_RELEVANCE_SCORE = 0.3 để remove irrelevant emails, (5) Sort by similarity score descending, (6) Return top N results (typically 10-20). Optimization include caching query embeddings (same query multiple times không cần regenerate embedding), batch similarity calculations (vectorized operations using numpy faster than loops), và parallel processing (calculate similarities concurrently). Alternative approach using LLM-based search: thay vì embeddings, EmailService build prompt chứa query + email contexts (truncated email content), ask OpenAI LLM "which emails are most relevant to this query", LLM analyze semantic meaning và return ranked results with reasoning. Hybrid approach combine both - embeddings for fast filtering (reduce candidate set), LLM for fine-grained ranking (understand nuanced relevance). Trách nhiệm thứ tư là Prompt Engineering & Template Management - việc craft effective prompts để guide OpenAI models generate high-quality, consistent outputs matching specific requirements. Prompts được organize trong utils/prompts.py như reusable templates với system prompts và user prompt builders. EMAIL_SUMMARY_SYSTEM_PROMPT define persona ("You are an email assistant specialized in creating concise summaries for Kanban boards") và requirements ("2-3 sentences maximum", "action-oriented", "professional"), guiding model behavior. User prompts built dynamically - build_email_summary_prompt() take email subject/from/body, inject vào template format, add specific instructions. Prompt optimization include providing examples (few-shot learning - show model 2-3 example summaries), using clear structure (bullet points, numbered lists), specifying output format (JSON, plain text), và setting temperature (0.3 for deterministic summaries, 0.7 for creative text). Prompt versioning managed - khi improve prompts, version them (v1, v2) để A/B test quality, track which versions perform better, và rollback nếu new prompts degrade quality. Trách nhiệm thứ năm là Error Handling & Resilience - việc gracefully handle failures của external OpenAI API và provide reliable service despite transient issues. OpenAI API có thể fail vì nhiều reasons: rate limits (429 Too Many Requests khi exceed quota), server errors (500, 502, 503 khi OpenAI infrastructure issues), timeouts (requests taking > 30 seconds), authentication errors (401 invalid API key), quota exceeded (insufficient credits). EmailService implement multi-layer error handling: (1) Try-catch blocks wrap mỗi OpenAI call, (2) Exception types categorized - retryable errors (rate limits, timeouts, server errors) vs non-retryable (auth errors, invalid requests), (3) Retryable errors trigger exponential backoff retry - wait 1s, retry, nếu fail again wait 2s, retry, wait 4s, up to 3 retries, (4) After max retries, throw OpenAIAPIError với detailed error message, (5) Non-retryable errors fail immediately với clear explanation. Logging extensive - log mỗi API call (request params, response time, tokens used), log mỗi error (exception type, message, stack trace, request context), facilitating debugging production issues. Circuit breaker pattern có thể implement - nếu OpenAI API consistently failing (50% error rate trong 5 minutes), temporarily stop calling API (circuit open), return cached results hoặc error messages, periodically retry (circuit half-open) để check if API recovered. Fallback mechanisms provide graceful degradation - nếu summarization fails, return truncated email body (first 200 chars) as fallback summary, imperfect but better than nothing. Trách nhiệm thứ sáu là Cost & Performance Monitoring - việc track OpenAI API usage, costs, và performance metrics để optimize spending và maintain SLAs. OpenAI charges per token - input tokens (prompt) + output tokens (completion). EmailService track token usage from OpenAI response.usage object (prompt_tokens, completion_tokens, total_tokens), aggregate per endpoint, per day, per user nếu cần. Cost calculation: total_tokens × price_per_token (varies by model - GPT-4 expensive, GPT-3.5 cheaper), helping project budget và identify expensive operations (summarizing 1000 emails/day = $X/month). Performance metrics include latency (time from request to response), throughput (requests/second), error rate (failed requests / total requests), và cache hit rate (if caching implemented). Monitoring integrated với logging framework, metrics exported to monitoring tools (Prometheus, Grafana), alerts triggered khi anomalies detected (latency spike, error rate jump, cost surge).

### Code Example

```python
# services/email_service.py
class EmailService:
    MAX_EMAIL_BODY_LENGTH = 10000
    MAX_CONCURRENT_REQUESTS = 10
    SUMMARY_TEMPERATURE = 0.3

    async def summarize_email(self, request: EmailSummarizationRequest) -> EmailSummarizationResponse:
        """Generate summary for single email."""
        try:
            # Pre-processing
            clean_body = clean_email_body(request.body, max_length=self.MAX_EMAIL_BODY_LENGTH)

            # Build optimized prompt
            prompt = build_email_summary_prompt(
                subject=request.subject,
                from_email=request.from_email,
                body=clean_body,
            )

            # Calculate max tokens
            max_tokens = calculate_max_tokens(request.max_length)

            # Call OpenAI
            summary = await openai_service.generate_text(
                prompt=prompt,
                system_prompt=EMAIL_SUMMARY_SYSTEM_PROMPT,
                temperature=self.SUMMARY_TEMPERATURE,
                max_tokens=max_tokens,
            )

            # Post-processing
            summary = truncate_text(summary.strip(), request.max_length)

            return EmailSummarizationResponse(summary=summary)
        except Exception as e:
            if isinstance(e, OpenAIAPIError):
                raise
            raise OpenAIAPIError(f"Failed to generate email summary: {str(e)}")

    async def summarize_emails_batch(self, request: BatchSummarizationRequest) -> BatchSummarizationResponse:
        """Process multiple emails concurrently."""
        summaries = []

        # Process in batches to avoid overwhelming API
        for i in range(0, len(request.emails), self.MAX_CONCURRENT_REQUESTS):
            batch = request.emails[i:i + self.MAX_CONCURRENT_REQUESTS]

            # Concurrent processing
            tasks = [
                self.summarize_email(EmailSummarizationRequest(
                    subject=email.subject,
                    from_email=email.from_email,
                    body=email.body,
                    max_length=request.max_length
                ))
                for email in batch
            ]

            # Wait for all tasks in batch
            results = await asyncio.gather(*tasks, return_exceptions=True)

            # Handle results and errors
            for email, result in zip(batch, results):
                if isinstance(result, Exception):
                    summaries.append({
                        "email_id": email.email_id,
                        "summary": None,
                        "error": str(result)
                    })
                else:
                    summaries.append({
                        "email_id": email.email_id,
                        "summary": result.summary
                    })

        return BatchSummarizationResponse(summaries=summaries)
```

---

## 3. INTEGRATION LAYER (External Services)

### Vai Trò

Integration Layer chịu trách nhiệm encapsulate tất cả interactions với OpenAI API, providing clean abstraction layer giữa business logic và external service, hiding complexity của OpenAI client library, API authentication, request formatting, response parsing, và error handling specific cho OpenAI. Layer này implement hai service classes: OpenAIService là general-purpose wrapper cho OpenAI chat completions và text generation, supporting flexible parameters (model selection, temperature, max tokens) cho different use cases, và EmbeddingService specialize trong generating text embeddings sử dụng OpenAI's embedding models (text-embedding-3-small với 1536 dimensions). Integration layer handle technical details như API key management (load từ environment variables, validate availability), client initialization (lazy initialization pattern - chỉ create client khi first use để avoid startup delays), connection pooling (OpenAI client internally manage HTTP connection pool), request retries (automatic retries cho network errors), timeout handling (set reasonable timeouts để avoid hanging requests), và rate limit respect (respect OpenAI's rate limits để avoid throttling). Services expose simple, domain-specific methods như chat_completion(), generate_text(), generate_embedding() thay vì force business logic interact directly với complex OpenAI client library, making code cleaner, more testable (mock integration layer trong tests), và easier to swap AI providers future (chỉ cần replace integration layer implementation, business logic unchanged). Logging được integrate extensively - log mỗi API call với request parameters, response status, token usage, latency, helping monitor costs và debug issues. Error translation là key responsibility - catch OpenAI-specific exceptions (openai.error.RateLimitError, openai.error.InvalidRequestError, openai.error.APIError), translate thành application-specific exceptions (OpenAIAPIError, ConfigurationError, InvalidRequestError) với meaningful messages, allowing upper layers handle errors consistently without knowing OpenAI implementation details.

### Cấu Trúc

```
services/
├── openai_service.py          → OpenAI Chat/Completion API
│   ├── __init__()                         → Lazy client initialization
│   ├── client property                    → OpenAI client getter
│   ├── chat_completion()                  → Multi-turn conversations
│   └── generate_text()                    → Single-turn text generation
│
└── embedding_service.py       → OpenAI Embedding API
    ├── __init__()                         → Lazy client initialization
    ├── client property                    → OpenAI client getter
    ├── is_available()                     → Check API key configured
    ├── generate_embedding()               → Single text embedding
    ├── generate_embeddings_batch()        → Batch embeddings
    └── calculate_similarity()             → Cosine similarity computation
```

### Trách Nhiệm Cụ Thể

Integration Layer có bốn trách nhiệm chính ensuring smooth, reliable interactions với OpenAI API. Trách nhiệm đầu tiên là API Client Management & Authentication - việc manage OpenAI client lifecycle, handle authentication, và ensure API key security. Services implement lazy initialization pattern - OpenAI client không được create trong **init**() mà trong client property getter khi first accessed. Khi business logic first call openai_service.generate_text(), code access self.client property, trigger getter function check if self.\_client is None, nếu None thì initialize: load API key từ settings.openai_api_key (config.py đọc từ environment variable OPENAI_API_KEY hoặc OPEN_AI_KEY), validate API key exists và not empty (nếu missing throw ConfigurationError với clear message guiding user set environment variable), create OpenAI(api_key=...) client instance, log "OpenAI client initialized" message, cache client trong self.\_client for reuse. Lazy initialization benefits: (1) Avoid startup failures - nếu API key missing, service vẫn start successfully, only fail khi actually try call OpenAI, allowing health checks pass, (2) Faster startup - không waste time initializing clients for unused services, (3) Environment-specific configs - different API keys for dev/staging/prod loaded at runtime. API key security critical - keys never logged, never included trong error messages exposed to clients, never committed to git (use .env files + .gitignore), rotate regularly, use separate keys cho different environments. Client reuse important - OpenAI client manage internal connection pool (HTTP persistent connections), creating new client mỗi request would waste connections và slow down, caching client enables connection reuse across requests. Trách nhiệm thứ hai là Request Formatting & Parameter Management - việc translate high-level business requests thành properly formatted OpenAI API calls với optimal parameters. OpenAI API có nhiều parameters affecting output: model (gpt-4, gpt-3.5-turbo, text-davinci-003 - different capabilities và costs), temperature (0.0-2.0 - lower = more deterministic, higher = more creative), max_tokens (maximum length of generated output), top_p (nucleus sampling parameter), frequency_penalty/presence_penalty (reduce repetition), stop sequences (strings to stop generation). OpenAIService methods accept optional parameters with sensible defaults from config: model defaults to settings.openai_model (configured as gpt-3.5-turbo), temperature defaults to settings.openai_temperature (0.7), max_tokens defaults to settings.openai_max_tokens (500), allowing callers override when needed. generate_text() method implement common pattern - accept prompt (user input) + system_prompt (instructions for model behavior), format them into messages format required by OpenAI chat API (system message first, then user message), call client.chat.completions.create() với formatted messages và parameters. EmbeddingService.generate_embedding() format text input properly - strip whitespace, truncate nếu exceed MAX_TEXT_LENGTH (8000 chars - OpenAI embedding model limit), call client.embeddings.create() với text và model parameter (text-embedding-3-small), extract embedding vector từ response.data[0].embedding. Parameter optimization based on use case - email summaries use temperature=0.3 (deterministic, consistent summaries), creative text generation use temperature=0.7-1.0 (more varied, interesting outputs), embeddings không có temperature (deterministic by nature). Trách nhiệm thứ ba là Response Parsing & Transformation - việc extract useful information từ OpenAI API responses và transform thành clean, easy-to-use formats cho business logic. OpenAI API responses complex - nested objects với metadata (id, created timestamp, model used), usage statistics (prompt_tokens, completion_tokens, total_tokens), và actual content. OpenAIService.chat_completion() parse response: extract response.id, response.model, iterate through response.choices extracting message content và finish_reason, extract usage statistics từ response.usage, construct clean dictionary với only relevant fields, return to caller. generate_text() method simplify further - từ chat_completion response extract chỉ text content của first choice (response["choices"][0]["message"]["content"]), strip whitespace, return plain string - caller không cần know về OpenAI response structure. EmbeddingService.generate_embedding() extract embedding vector từ response.data[0].embedding, return as List[float] - simple list of numbers representing text trong vector space. Response transformation include type conversions (OpenAI returns objects, convert to dicts/strings/lists), data cleanup (strip whitespace, normalize formats), và validation (check response có expected fields, handle missing data gracefully). Logging responses carefully - log summary info (tokens used, finish reason) useful for debugging, but never log full content (PII concerns, log size) unless debugging specific issue. Trách nhiệm thứ tư là Error Handling & Resilience - việc handle OpenAI API errors gracefully, provide meaningful error messages, và implement resilience patterns. OpenAI API có thể return nhiều loại errors: RateLimitError (exceeded requests/minute quota - TPM, RPM limits), APIError (OpenAI infrastructure issues - 500, 502, 503 status codes), Timeout (request took too long, default 60s timeout), InvalidRequestError (malformed request, invalid parameters, model not available), AuthenticationError (invalid API key, insufficient permissions), ServiceUnavailableError (OpenAI service down - planned maintenance hoặc outage). Integration layer catch these exceptions trong try-except blocks, translate into application-specific exceptions defined trong utils/exceptions.py: OpenAI RateLimitError → OpenAIAPIError("Rate limit exceeded"), OpenAI Timeout → OpenAIAPIError("Request timeout"), OpenAI APIError → OpenAIAPIError("OpenAI API error: {original message}"), OpenAI AuthenticationError → ConfigurationError("Invalid API key"). Each custom exception include original error details trong message, log full traceback for debugging, but expose sanitized message to callers. Resilience patterns include request timeouts (set reasonable timeout 30-60s to avoid hanging), retry logic for transient errors (implement ở business layer, not integration layer - separation of concerns), error context logging (log request parameters helping reproduce issues - prompt length, model used, temperature), và graceful degradation signals (throw specific exception types allowing business layer decide fallback strategy - return cached results, use simpler model, show error to user). Rate limit handling sophisticated - when hit rate limit, OpenAI returns Retry-After header indicating seconds to wait, integration layer could parse this header và include trong exception, business layer can respect it trong retry logic. Connection pooling managed by OpenAI client internally - reuse HTTP connections, handle connection failures and retries automatically, reducing latency and improving reliability.

### Code Example

```python
# services/openai_service.py
class OpenAIService:
    def __init__(self):
        """Initialize service (client created lazily)."""
        self._client = None
        self.model = settings.openai_model
        self.max_tokens = settings.openai_max_tokens
        self.temperature = settings.openai_temperature

    @property
    def client(self):
        """Lazy client initialization."""
        if self._client is None:
            if not settings.openai_api_key:
                raise ConfigurationError(
                    "OpenAI API key is required. Set OPENAI_API_KEY environment variable."
                )
            self._client = OpenAI(api_key=settings.openai_api_key)
            logger.info("OpenAI client initialized")
        return self._client

    async def generate_text(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """Generate text from prompt."""
        try:
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            response = self.client.chat.completions.create(
                model=model or self.model,
                messages=messages,
                temperature=temperature if temperature is not None else self.temperature,
                max_tokens=max_tokens or self.max_tokens,
            )

            logger.debug(f"Generated text. Tokens: {response.usage.total_tokens}")
            return response.choices[0].message.content.strip()

        except Exception as e:
            logger.error(f"OpenAI API error: {str(e)}", exc_info=True)
            raise OpenAIAPIError(f"OpenAI API error: {str(e)}")
```

---

## 4. UTILITY LAYER (Helpers)

### Vai Trò

Utility Layer cung cấp reusable helper functions, data validation schemas, prompt templates, exception classes, và supporting utilities được sử dụng across tất cả layers, promoting code reuse, consistency, và maintainability. Layer này không chứa business logic mà provide foundational building blocks cho upper layers - text processing functions (clean, truncate, tokenize), prompt builders (template-based prompt generation), Pydantic schemas (request/response data validation), custom exceptions (typed error handling), và utility helpers (similarity calculations, token estimation). Utils được organize thành specialized modules based on functionality: email_processing.py chứa email-specific text operations, prompts.py centralize tất cả AI prompt templates, exceptions.py define exception hierarchy, handlers.py implement FastAPI exception handlers, và schemas/ folder chứa Pydantic models cho API validation. Utility layer fully stateless - all functions pure (same input → same output, no side effects), making them easy to test, debug, và reuse. Type hints extensive - all functions annotated với input/output types using Python type system (List, Dict, Optional, etc.), providing IDE autocomplete, catch type errors at development time, và serve as inline documentation. Testing utilities straightforward - pure functions với deterministic outputs perfect for unit tests, no dependencies on external services, no mocks needed. Utility layer also encapsulate domain knowledge - prompt engineering best practices captured trong prompt templates, email processing rules codified trong clean_email_body(), AI model limitations (token limits, context windows) handled trong calculate_max_tokens().

### Cấu Trúc

```
utils/
├── __init__.py                → Utility exports
│
├── email_processing.py        → Email text processing
│   ├── clean_email_body()                 → Remove HTML, signatures, quotes
│   ├── truncate_text()                    → Smart text truncation
│   ├── calculate_max_tokens()             → Token estimation
│   └── extract_email_metadata()           → Parse email headers
│
├── prompts.py                 → AI prompt templates
│   ├── EMAIL_SUMMARY_SYSTEM_PROMPT        → System instructions
│   ├── SEMANTIC_SEARCH_SYSTEM_PROMPT      → Search instructions
│   ├── build_email_summary_prompt()       → Summary prompt builder
│   └── build_semantic_search_prompt()     → Search prompt builder
│
├── exceptions.py              → Custom exception classes
│   ├── AIServiceError                     → Base AI exception
│   ├── OpenAIAPIError                     → OpenAI API errors
│   ├── InvalidRequestError                → Bad request errors
│   ├── ConfigurationError                 → Config errors
│   └── handle_ai_service_error()          → Error → HTTP exception
│
├── handlers.py                → FastAPI exception handlers
│   └── global_exception_handler()         → Catch-all handler
│
└── (other utilities)
    └── similarity calculations, token counting, etc.
```

### Trách Nhiệm Cụ Thể

Utility Layer có năm trách nhiệm chính providing essential supporting functionality. Trách nhiệm đầu tiên là Text Processing & Normalization - việc clean, normalize, và prepare text inputs cho AI processing ensuring optimal quality và avoiding common issues. clean_email_body() function implement comprehensive email cleaning pipeline: (1) Strip HTML tags using regex patterns (remove <script>, <style>, <html>, <body>, all other tags), (2) Decode HTML entities (&nbsp; → space, &lt; → <, &amp; → &), (3) Remove excessive whitespace (múltiple spaces → single space, múltiple newlines → max 2 newlines), (4) Extract main content body by removing quoted replies (lines starting with > or | or matching "On [date] [person] wrote:" patterns), (5) Remove email signatures (detect common signature markers like "Sent from my iPhone", "Best regards", "-- " separator, "Confidentiality notice"), (6) Remove disclaimers và legal notices (common corporate email footers), (7) Normalize Unicode characters (smart quotes → straight quotes, em dashes → regular dashes), (8) Truncate to max_length preserving sentence boundaries (find last sentence ending before max_length rather than cutting mid-sentence). truncate_text() utility implement smart truncation - truncate at word boundaries to avoid cutting words mid-character, prefer truncating at sentence endings (period, question mark, exclamation) to maintain readability, add ellipsis (...) to indicate text was truncated, respect max_length strictly (including ellipsis trong count). calculate_max_tokens() estimate OpenAI tokens needed for text - rough approximation 1 token ≈ 4 characters for English text, used to set max_tokens parameter in OpenAI calls ensuring responses fit within desired length. Text processing critical cho quality - poorly formatted input text leads to poor AI outputs (summaries missing context, embeddings not capturing meaning), cleaning ensures AI models receive high-quality input maximizing output quality. Trách nhiệm thứ hai là Prompt Engineering & Template Management - việc centralize và manage AI prompts trong reusable, version-controlled templates enabling consistent AI behavior và easy experimentation. prompts.py module define system prompts as constants - EMAIL_SUMMARY_SYSTEM_PROMPT sets persona và expectations ("You are an email assistant specialized in creating concise summaries for Kanban boards"), specifies output format ("2-3 sentences maximum"), lists requirements ("action-oriented", "focus on main purpose"), và provides examples implicitly through instructions. System prompts critical - they set context cho entire conversation, influence model's behavior across all requests, và should be carefully crafted và tested. User prompts built dynamically using builder functions - build_email_summary_prompt(subject, from_email, body) construct formatted prompt injecting email fields into template, adding instructions specific to task ("Generate a concise summary focusing on: 1. Main action or purpose 2. Key information needed for decision-making"). Prompt templates use f-strings for variable injection, maintain consistent formatting (clear sections, numbered lists), và include edge case handling (subject missing → use "(No Subject)", from_email empty → "Unknown"). Prompt versioning enabled through template organization - prompts can have v1, v2 suffixes allowing A/B testing different prompt formulations, measure impact on output quality (summary length, relevance, actionability), và rollback if new prompts perform worse. Prompt engineering knowledge captured - best practices like providing examples, using clear structure, specifying constraints, và setting appropriate temperature values documented trong code comments. Templates centralized trong one file making updates easy - improve prompt quality by editing template once, affects all usages immediately, versus prompts scattered throughout codebase requiring múltiple edits. Trách nhiệm thứ ba là Data Validation & Schema Definition - việc define comprehensive data models using Pydantic ensuring type safety, automatic validation, và clear API contracts. schemas/ folder organize models by domain - email.py defines email-related schemas (EmailSummarizationRequest, EmailSummarizationResponse, etc.), chat.py defines chat schemas (ChatCompletionRequest, etc.). Pydantic BaseModel subclasses define expected structure - Field() annotations specify field types, requirements (required vs optional), constraints (min/max lengths, regex patterns), descriptions (used trong API docs), và examples. EmailSummarizationRequest example: subject field type str, required (... trong Field), described as "Email subject", from_email type str required, body type str required, max_length type Optional[int] with constraints ge=50 (greater or equal) and le=2000 (less or equal) ensuring valid range. When FastAPI receives request, Pydantic automatically validates JSON matches schema - checks fields present, types correct, constraints satisfied - if validation fails, returns detailed error message listing all validation errors. Response schemas similarly defined ensuring consistent response format - EmailSummarizationResponse has single field summary: str, API always returns { "summary": "..." }, clients know exactly what to expect. Schema reuse promotes consistency - EmailItem model used trong múltiple requests (batch operations), defined once, referenced everywhere. Schema evolution supported - add new optional fields without breaking existing clients (optional fields have defaults, clients not sending them still valid), deprecate old fields gradually (mark as deprecated trong descriptions, maintain backward compatibility). Trách nhiệm thứ tư là Exception Handling & Error Types - việc define typed exception hierarchy enabling precise error handling và meaningful error messages. exceptions.py define base AIServiceError exception với common fields và methods, specialized exceptions subclass it: OpenAIAPIError for OpenAI API failures, InvalidRequestError for bad client requests, ConfigurationError for service misconfiguration. Each exception type include message describing error, optional details dict with additional context, và **str**() method for readable representation. handle_ai_service_error() utility function translate AI exceptions into FastAPI HTTPException với appropriate status codes - OpenAIAPIError → 502 Bad Gateway (external service issue), InvalidRequestError → 400 Bad Request (client error), ConfigurationError → 500 Internal Server Error (server config problem). Exception hierarchy allows granular error handling - caller can catch specific types (catch InvalidRequestError for client errors) or generic (catch AIServiceError for all AI errors), log different error types differently (client errors warning level, server errors error level), và retry logic based on exception type (retry OpenAIAPIError, don't retry InvalidRequestError). Custom exceptions also attach context - include original exception, request parameters, timestamp, enabling detailed error logging và debugging. Trách nhiệm thứ năm là Shared Utilities & Calculations - việc provide reusable utility functions cho common operations like similarity calculations, token counting, và data transformations. calculate_similarity() trong embedding_service compute cosine similarity giữa two vectors - widely used metric for vector similarity trong range [-1, 1] where 1 = identical, 0 = orthogonal, -1 = opposite. Implementation: (1) Calculate dot product của two vectors (sum of element-wise multiplication), (2) Calculate magnitude của each vector (square root of sum of squared elements), (3) Divide dot product by product of magnitudes. Used trong semantic search comparing query embedding với email embeddings. Token estimation utilities help predict OpenAI costs và optimize requests - rough estimates based on character counts (1 token ≈ 4 chars) sufficient for most cases, more accurate tokenization using tiktoken library if needed. Data transformation utilities include JSON parsing with error handling, datetime formatting, URL encoding, etc. All utilities thoroughly documented với docstrings explaining parameters, return values, edge cases, và usage examples, making them easy to discover và use correctly.

### Code Example

```python
# utils/email_processing.py
def clean_email_body(body: str, max_length: int = 10000) -> str:
    """
    Clean email body by removing HTML, signatures, and quotes.

    Args:
        body: Raw email body text
        max_length: Maximum length to truncate to

    Returns:
        Cleaned email body
    """
    import re

    # Remove HTML tags
    body = re.sub(r'<[^>]+>', '', body)

    # Remove quoted replies (lines starting with >)
    lines = body.split('\n')
    lines = [line for line in lines if not line.strip().startswith('>')]
    body = '\n'.join(lines)

    # Remove signatures (common patterns)
    signature_markers = [
        'Sent from my',
        'Best regards',
        'Kind regards',
        '-- ',
        'Confidentiality notice',
    ]
    for marker in signature_markers:
        if marker in body:
            body = body.split(marker)[0]

    # Remove excessive whitespace
    body = re.sub(r'\n{3,}', '\n\n', body)
    body = re.sub(r' {2,}', ' ', body)

    # Truncate if needed
    if len(body) > max_length:
        body = truncate_text(body, max_length)

    return body.strip()


def truncate_text(text: str, max_length: int) -> str:
    """Truncate text at word/sentence boundary."""
    if len(text) <= max_length:
        return text

    # Try to truncate at sentence boundary
    truncated = text[:max_length]
    last_period = truncated.rfind('.')
    if last_period > max_length * 0.8:  # If period is reasonably close
        return truncated[:last_period + 1]

    # Otherwise truncate at word boundary
    last_space = truncated.rfind(' ')
    if last_space > 0:
        return truncated[:last_space] + '...'

    return truncated + '...'

# utils/prompts.py
EMAIL_SUMMARY_SYSTEM_PROMPT = """You are an email assistant specialized in creating concise summaries for Kanban boards.
Generate summaries that are:
- 2-3 sentences maximum
- Action-oriented (highlight what needs to be done)
- Focus on main purpose and key information
- Professional and scannable
- Suitable for display on Kanban cards

Format: Start with the main action or purpose, then provide key details."""

def build_email_summary_prompt(subject: str, from_email: str, body: str) -> str:
    """Build prompt for email summarization."""
    return f"""Email Subject: {subject or "(No Subject)"}
From: {from_email or "Unknown"}

Email Content:
{body}

Generate a concise summary (2-3 sentences) for a Kanban card. Focus on:
1. Main action or purpose
2. Key information needed for decision-making
3. Any deadlines or urgency indicators

Make it scannable and actionable."""
```

---

## So Sánh Với Backend Layered Architecture

| Khía Cạnh                  | Backend (Spring Boot)                      | AI Service (FastAPI)                           |
| -------------------------- | ------------------------------------------ | ---------------------------------------------- |
| **Layers**                 | 3 layers (Controller, Service, Repository) | 4 layers (Router, Service, Integration, Utils) |
| **Database**               | Yes - MongoDB với Repository Pattern       | No - Stateless service                         |
| **External Services**      | Gmail API, AI Service                      | OpenAI API only                                |
| **Transaction Management** | Yes - @Transactional annotations           | No - No database transactions                  |
| **Authentication**         | Complex - JWT, OAuth2, Spring Security     | Simple - API key từ Backend                    |
| **State Management**       | Stateful - user sessions, cache            | Stateless - no state between requests          |
| **Primary Operations**     | CRUD + business logic                      | AI operations (summarize, search)              |
| **Performance Focus**      | Database queries, caching                  | API call optimization, concurrency             |
| **Error Handling**         | Domain exceptions + Global handler         | AI exceptions + FastAPI handlers               |
| **Async Processing**       | Optional - @Async methods                  | Required - async/await everywhere              |

---

## Request Flow Example

### Email Summarization Request Flow

```
1. Client Request (Backend Java service)
   POST /api/v1/email/summarize
   {
     "subject": "Project deadline extension",
     "from_email": "manager@company.com",
     "body": "Hi team, due to unforeseen...",
     "max_length": 200
   }
   ↓

2. Router Layer (routers/email.py)
   - Parse JSON → EmailSummarizationRequest (Pydantic)
   - Validate fields (required fields present, types correct, max_length in range)
   - Call: await email_service.summarize_email(request)
   ↓

3. Service Layer (services/email_service.py)
   - Clean email body: clean_email_body(request.body)
     • Remove HTML tags
     • Strip signatures
     • Remove quoted replies
     • Truncate to 10000 chars
   - Build prompt: build_email_summary_prompt(subject, from, cleaned_body)
   - Calculate tokens: calculate_max_tokens(request.max_length)
   - Call: await openai_service.generate_text(prompt, system_prompt, temp=0.3)
   ↓

4. Integration Layer (services/openai_service.py)
   - Format messages: [{"role": "system", "content": system_prompt}, {"role": "user", "content": prompt}]
   - Call OpenAI: client.chat.completions.create(model="gpt-3.5-turbo", messages=messages)
   - Wait for response (1-3 seconds)
   - Parse response: extract content từ choices[0].message.content
   - Return: plain string summary
   ↓

5. Service Layer (post-processing)
   - Truncate: truncate_text(summary, request.max_length)
   - Create response: EmailSummarizationResponse(summary=summary)
   - Return to router
   ↓

6. Router Layer (response)
   - Serialize: Pydantic model → JSON
   - Return: HTTP 200 OK
   {
     "summary": "Manager requesting project deadline extension due to unforeseen circumstances. Team needs to review timeline and provide feedback by Friday."
   }
   ↓

7. Client receives response
   Total time: ~2-3 seconds (mostly OpenAI API call)
```

---

## Best Practices

### 1. Async/Await Usage

- **Tất cả I/O operations phải async**: OpenAI API calls, file I/O, network requests
- **Use asyncio.gather() cho concurrent operations**: Batch processing multiple items
- **Avoid blocking calls**: Không dùng time.sleep(), requests library (use httpx async)
- **Set timeouts**: Tất cả external calls phải có timeout để avoid hanging

### 2. Error Handling

- **Catch specific exceptions**: Handle OpenAIAPIError khác với InvalidRequestError
- **Log với context**: Include request params, user info, timestamp trong logs
- **Sanitize error messages**: Không expose API keys, internal paths trong errors
- **Provide fallbacks**: Graceful degradation khi OpenAI unavailable

### 3. Cost Optimization

- **Token usage tracking**: Monitor prompt_tokens + completion_tokens
- **Smart truncation**: Truncate long inputs trước khi send to OpenAI
- **Batch operations**: Process multiple items trong single batch thay vì individual calls
- **Cache results**: Cache summaries, embeddings để avoid regenerating

### 4. Performance Optimization

- **Lazy initialization**: Initialize OpenAI client khi first use, not at startup
- **Connection pooling**: Reuse HTTP connections thông qua OpenAI client
- **Concurrent processing**: Use asyncio.gather() với reasonable concurrency limits
- **Pre-processing optimization**: Clean text trước khi send to API, reduce token usage

### 5. Security

- **API key management**: Store trong environment variables, never hardcode
- **Input validation**: Validate tất cả inputs thông qua Pydantic schemas
- **Rate limiting**: Implement rate limits để prevent abuse
- **CORS configuration**: Restrict allowed origins trong production

### 6. Testing

- **Unit tests**: Test pure functions (utils) với simple assertions
- **Integration tests**: Mock OpenAI client, test service logic
- **End-to-end tests**: Test actual API endpoints với test fixtures
- **Performance tests**: Measure latency, throughput, concurrent request handling

---

## Lợi Ích Của Layered Architecture Trong AI Service

1. **Clear Separation**: Router handle HTTP, Service handle business logic, Integration handle OpenAI, Utils provide helpers - mỗi layer focused responsibility

2. **Testability**: Mock integration layer trong service tests, mock services trong router tests, unit test utils independently

3. **Maintainability**: Change OpenAI API implementation without touching business logic, update prompt templates without changing service code

4. **Scalability**: Stateless design allows horizontal scaling, async operations allow high concurrency trong single instance

5. **Cost Efficiency**: Centralized optimization logic (truncation, batching, caching) reduces OpenAI API costs across all operations

6. **Flexibility**: Easy to swap AI providers (replace OpenAI với local model, Anthropic, etc.) by changing integration layer only

7. **Error Isolation**: Errors contained trong appropriate layers, don't cascade - OpenAI errors handled trong integration layer không affect router

8. **Code Reuse**: Utilities và prompt templates reused across múltiple services, avoid duplication

---

## Anti-Patterns Cần Tránh

❌ **Business Logic trong Router**: Router chỉ handle HTTP, không xử lý business rules

❌ **Direct OpenAI Calls từ Router**: Luôn đi qua service layer để ensure consistent error handling và optimization

❌ **Blocking I/O Operations**: Không dùng synchronous I/O trong async functions (breaks event loop)

❌ **Hardcoded Prompts**: Centralize prompts trong utils/prompts.py để easy updates và versioning

❌ **Ignoring Token Limits**: Luôn truncate inputs và set max_tokens để avoid hitting limits và excessive costs

❌ **Missing Error Handling**: Mọi OpenAI calls phải wrapped trong try-except với appropriate error translation

❌ **No Request Validation**: Luôn validate inputs thông qua Pydantic schemas before processing

❌ **Logging Sensitive Data**: Never log API keys, user PII, full email contents trong production logs

---

## Kết Luận

Layered Architecture trong AI Service provides clean, maintainable structure cho AI-powered operations, ensuring high performance thông qua async operations và batch processing, cost efficiency thông qua smart optimization strategies, và reliability thông qua comprehensive error handling. Architecture này optimized cho stateless AI operations, making it perfect cho microservice deployments và easy to scale horizontally. Clear separation of concerns giữa HTTP handling, business logic, external integrations, và utilities makes codebase easy to understand, test, và evolve as requirements change.
