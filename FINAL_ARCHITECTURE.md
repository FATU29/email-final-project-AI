# AI Service - Final Architecture Documentation

## 🎯 Tổng Quan (Overview)

AI Service là microservice chuyên biệt xử lý các tác vụ trí tuệ nhân tạo cho ứng dụng email, được xây dựng bằng FastAPI và tích hợp OpenAI API. Đây là thành phần cốt lõi cung cấp các tính năng thông minh như tóm tắt email, tìm kiếm ngữ nghĩa, và chatbot hỗ trợ người dùng.

---

## 🤔 Tại Sao Phải Dùng AI Service? (Why Use This Service?)

### 1. **Tách Biệt Trách Nhiệm (Separation of Concerns)**

- **Lý do**: Các tác vụ AI thường tốn nhiều tài nguyên (CPU, Memory, API calls) và thời gian xử lý
- **Giải pháp**: Tách thành service riêng để không ảnh hưởng đến hiệu năng của Backend chính
- **Lợi ích**: Backend có thể xử lý request thông thường nhanh chóng, không bị block bởi AI tasks

### 2. **Khả Năng Mở Rộng Độc Lập (Independent Scalability)**

- **Tình huống**: Khi có nhiều request tóm tắt email hoặc semantic search
- **Giải pháp**: Scale riêng AI Service (tăng số instance) mà không cần scale toàn bộ Backend
- **Tiết kiệm**: Chỉ scale những gì cần thiết, giảm chi phí infrastructure

### 3. **Bảo Mật API Key (API Key Security)**

- **Vấn đề**: OpenAI API key rất nhạy cảm và đắt tiền
- **Giải pháp**: Giữ API key trong AI Service, không expose ra ngoài
- **Bảo vệ**: Backend chỉ gọi internal API của AI Service, không trực tiếp gọi OpenAI

### 4. **Công Nghệ Phù Hợp (Right Tool for the Job)**

- **Python + FastAPI**: Phù hợp với AI/ML ecosystem (OpenAI, embeddings, vector processing)
- **Spring Boot**: Tốt cho business logic, database, authentication
- **Kết quả**: Mỗi service dùng ngôn ngữ và framework phù hợp nhất

---

## 💡 Lợi Ích Cụ Thể (Specific Benefits)

### 1. **Hiệu Suất Cao**

- Async/await trong FastAPI xử lý concurrent requests hiệu quả
- Non-blocking I/O cho API calls tới OpenAI
- Response time nhanh cho các tác vụ đơn giản

### 2. **Dễ Bảo Trì**

- Code structure rõ ràng: routers → services → utils
- Cập nhật AI models/prompts không ảnh hưởng Backend
- Test riêng biệt, debug dễ dàng

### 3. **Chi Phí Tối Ưu**

- Cache kết quả tóm tắt email để tránh gọi OpenAI nhiều lần
- Rate limiting để kiểm soát chi phí API
- Monitoring usage để tối ưu prompts

### 4. **Tính Linh Hoạt**

- Dễ dàng thêm AI features mới (sentiment analysis, email categorization)
- Swap OpenAI với AI providers khác (Anthropic, Cohere)
- A/B testing các prompt strategies

---

## 🏗️ Kiến Trúc Chi Tiết (Detailed Architecture)

### **Cấu Trúc Thư Mục (Folder Structure)**

```
ai/
├── main.py                    # FastAPI application entry point
├── config.py                  # Centralized configuration & env variables
├── pyproject.toml            # Dependencies management (uv/pip)
├── Dockerfile                # Container image definition
│
├── routers/                   # 🔹 API Route Handlers (Controllers)
│   ├── __init__.py
│   ├── chat.py               # Chat endpoints - chatbot conversations
│   └── email.py              # Email AI endpoints - summarization & search
│
├── services/                  # 🔹 Business Logic Layer
│   ├── __init__.py
│   ├── openai_service.py     # OpenAI API client & prompt management
│   ├── email_service.py      # Email-specific AI operations
│   └── embedding_service.py  # Vector embeddings for semantic search
│
├── schemas/                   # 🔹 Data Validation (Pydantic Models)
│   ├── __init__.py
│   ├── chat.py               # Chat request/response schemas
│   └── email.py              # Email request/response schemas
│
└── utils/                     # 🔹 Shared Utilities
    ├── __init__.py
    ├── handlers.py           # Exception handlers
    └── logger.py             # Logging configuration
```

---

## 📁 Chi Tiết Từng Folder (Folder-by-Folder Breakdown)

### 1️⃣ **routers/ - Tầng API Endpoints**

**Mục đích**: Định nghĩa các HTTP endpoints và xử lý request/response

#### **chat.py** - Chatbot Endpoints

```python
# API Endpoints
@router.post("/chat")
async def send_message(request: ChatRequest) -> ChatResponse

@router.get("/chat/history")
async def get_history(session_id: str) -> List[ChatMessage]
```

**Trách nhiệm và Giải thích Chi tiết**:

File này đóng vai trò là điểm tiếp nhận (entry point) cho tất cả các HTTP requests liên quan đến chức năng chatbot AI. Đây là tầng API layer - tầng đầu tiên mà client (Frontend) tương tác.

**Nhiệm vụ cụ thể**:

- **Nhận và xử lý HTTP request**: Khi user gửi tin nhắn từ frontend, request sẽ đi qua CORS middleware, authentication filter (nếu có), rồi đến router này. Router sẽ parse HTTP body, query params, và headers.

- **Validation tự động**: Sử dụng Pydantic schemas để validate input data. Ví dụ ChatRequest phải có field `message` (string, không được empty), `session_id` (optional UUID). Nếu data không hợp lệ, FastAPI tự động return HTTP 422 với error details - không cần viết if/else manual.

- **Gọi service layer**: Sau khi data đã clean và valid, router forward request đến `ChatService` để xử lý business logic. Router không nên chứa logic phức tạp - chỉ là cầu nối giữa HTTP và business layer.

- **Format response**: Service trả về Python objects, router convert sang JSON response theo ChatResponse schema. FastAPI tự động serialize datetime, handle None values, và set correct Content-Type headers.

**Tại sao cần thiết**:

- **Separation of Concerns**: API layer chỉ lo HTTP concerns (parsing, validation, serialization). Business logic ở service layer. Nếu sau này muốn thêm gRPC API hay GraphQL, chỉ cần add thêm router mới mà không động đến services.

- **API Contract Management**: Thay đổi API (thêm field, đổi endpoint path, update response format) chỉ cần sửa ở router và schemas. Core logic không bị ảnh hưởng. Điều này cực kỳ quan trọng khi có nhiều client versions khác nhau.

- **Auto Documentation**: FastAPI tự động generate OpenAPI (Swagger) documentation từ router definitions và Pydantic schemas. Frontend developers có thể xem docs tại `/docs`, test API ngay trên browser, và generate TypeScript types tự động. Giảm miscommunication giữa frontend-backend.

#### **email.py** - Email AI Endpoints

```python
# Email AI Operations
@router.post("/email/summarize")
async def summarize_email(request: SummarizeRequest) -> SummaryResponse

@router.post("/email/semantic-search")
async def semantic_search(query: SearchQuery) -> SearchResults

@router.post("/email/generate-reply")
async def generate_reply(context: ReplyContext) -> ReplyOptions
```

**Trách nhiệm và Giải thích Chức năng**:

Router này chuyên xử lý các tác vụ AI liên quan đến email - đây là những tính năng "thông minh" giúp users làm việc hiệu quả hơn với email.

**Chi tiết từng endpoint**:

**1. Email Summarization (Tóm tắt Email)**:

- **Vấn đề thực tế**: Users nhận hàng chục emails dài (5-10 paragraphs) mỗi ngày. Đọc hết mất 20-30 phút. Nhiều khi chỉ cần nắm key points để quyết định có cần đọc chi tiết không.
- **Solution**: Endpoint này nhận full email content (có thể lên đến 5000 words), gửi lên OpenAI với optimized prompt, và trả về summary ngắn gọn (3-5 câu). User có thể chọn summary length: short (2-3 câu), medium (1 paragraph), long (bullet points chi tiết).
- **Kỹ thuật**: Prompt engineering để AI không bỏ sót thông tin quan trọng. Handling email với attachments, replies, forwards. Caching summary để tránh gọi API nhiều lần cho cùng email.
- **Impact**: Giảm 70% thời gian đọc email, giúp prioritize emails cần reply urgent.

**2. Semantic Search (Tìm kiếm Ngữ nghĩa)**:

- **Khác biệt với keyword search**: Traditional search chỉ match exact keywords. Ví dụ search "meeting" không tìm thấy emails chứa "discussion" hay "sync-up". Semantic search hiểu meaning - tìm emails related về concept "meeting" dù không chứa từ đó.
- **Cách hoạt động**: Convert user query thành embedding vector (768 dimensions) qua OpenAI Embeddings API. So sánh với embeddings của tất cả emails trong database (đã pre-computed). Return emails có cosine similarity > 0.7.
- **Use cases**: "Emails về project X deadline" sẽ tìm thấy cả emails mention "due date", "timeline", "deliverables" dù không có từ "deadline". "Important emails from CEO" understand "important" context.
- **Performance**: Embeddings được cache trong vector database (có thể dùng Pinecone, Weaviate). Search latency < 200ms cho 100k emails.

**3. Smart Reply Generation**:

- **Context-aware**: Analyze entire email thread (không chỉ email cuối). Hiểu relationship (formal/casual), urgency, và expected response type (yes/no question, requires detailed answer, just acknowledgment).
- **Multiple options**: Generate 3 reply options với different tones: Professional (formal language), Friendly (casual but polite), Brief (1-2 sentences). User pick và edit trước khi send.
- **Learning**: Track which suggested replies users actually use để improve prompts over time.

**Lợi ích Business**:

- **Tiết kiệm thời gian**: Summarization giảm 70% reading time. Smart replies giảm 50% writing time. Tổng tiết kiệm ~2 hours/day cho knowledge workers.
- **Improve accuracy**: Semantic search tìm đúng email cần thiết, giảm missed information hay delayed responses.
- **Scalability**: Khi inbox tăng từ 100 → 1000 emails/day, AI features scale linearly. Manual reading không scale được.
- **Competitive advantage**: Feature này differentiate app với Gmail/Outlook basic. Attract power users và enterprise customers.

---

### 2️⃣ **services/ - Tầng Business Logic**

**Mục đích**: Chứa toàn bộ logic xử lý AI, tách biệt khỏi HTTP layer

#### **openai_service.py** - OpenAI Integration Core

```python
class OpenAIService:
    async def generate_completion(prompt: str, system: str) -> str
    async def generate_embeddings(texts: List[str]) -> List[Vector]
    async def stream_completion(prompt: str) -> AsyncIterator[str]
    def count_tokens(text: str) -> int
    def optimize_prompt(prompt: str, max_tokens: int) -> str
```

**Chức năng và Giải thích Kỹ thuật**:

Đây là service quan trọng nhất của AI microservice - nơi tương tác trực tiếp với OpenAI API. Mọi AI features (summarization, chat, search) đều phải đi qua service này.

**Kiến trúc và Implementation**:

**1. OpenAI Client Management**:

- **Singleton pattern**: Chỉ có 1 OpenAI client instance trong suốt app lifecycle. Tạo nhiều instances gây memory overhead và connection issues. Client được initialize lần đầu với API key từ environment variables (không hardcode).
- **Connection pooling**: OpenAI client internally maintain connection pool với default 10 concurrent connections. Điều chỉnh pool size dựa vào expected load. Production nên set PoolSize=50 cho high-traffic scenarios.
- **Async-first**: Tất cả methods là async để non-blocking I/O. Khi call OpenAI API (latency ~1-3 seconds), server không bị block - có thể xử lý concurrent requests khác. Critical cho scalability.

**2. Prompt Engineering & Optimization**:

- **System vs User prompts**: System prompt define AI's role và behavior ("You are a helpful email assistant that summarizes concisely"). User prompt là actual content cần process. Tách biệt để reusable system prompts.
- **Token optimization**: GPT-4 models charge theo tokens (input + output). Mỗi request phải optimize để không waste tokens. Ví dụ: remove redundant whitespace, strip HTML tags không cần thiết, truncate very long emails (>10k words) intelligently.
- **Prompt templates**: Maintain library of tested prompts cho different use cases. Template có placeholders ({email_content}, {desired_length}). Tested prompts give consistent output quality.
- **Few-shot learning**: Đối với complex tasks, include examples trong prompt để guide AI. Ví dụ summarization prompt bao gồm 2-3 example emails với good summaries.

**3. Error Handling Strategy**:

- **Retry với exponential backoff**: OpenAI API có thể fail do rate limits (429), server errors (500), hay timeout. Implement retry logic: lần 1 wait 1s, lần 2 wait 2s, lần 3 wait 4s. Max 3 retries. Prevent infinite loops.
- **Fallback mechanisms**: Nếu GPT-4 fail, fallback sang GPT-3.5-turbo (cheaper, faster, lower quality). Nếu vẫn fail, return cached result hay simple rule-based summary.
- **Circuit breaker pattern**: Nếu OpenAI API down (nhiều consecutive failures), "open circuit" - stop calling API 5-10 minutes để không waste resources. Return cached results hay error messages cho users.
- **Graceful degradation**: App vẫn functional nếu AI features down. Email listing, reading, sending vẫn work normally - chỉ mất summarization và smart features.

**4. Token Usage Tracking**:

- **Cost monitoring**: Track tokens used per request, per user, per day. Set budgets và alerts. Ví dụ nếu daily cost vượt $50, send alert đến admins.
- **Usage analytics**: Identify which features burn nhiều tokens nhất. Optimize those features first. Có thể discover users spam requests hay prompts inefficient.
- **User quotas**: Implement per-user limits để prevent abuse. Free users: 50 AI requests/day. Premium: unlimited. Track usage trong database.

**5. Caching Strategy**:

- **Response caching**: Email summaries không thay đổi - cache result với key = hash(email_content + summary_length). Subsequent requests cho same email instant response, zero API cost.
- **Embedding caching**: Email embeddings cực costly (768 floats per email). Compute once khi email arrive, store trong vector DB. Never recompute unless email content thay đổi.
- **Cache invalidation**: Clear cache khi email edited hay deleted. Use Redis với TTL = 7 days cho summaries, permanent storage cho embeddings.

**Tại sao Service này Quan trọng**:

- **Single point of integration**: Nếu muốn switch từ OpenAI sang Anthropic Claude hay Google Gemini, chỉ cần sửa OpenAIService. Không động đến routers hay other services. Đây là abstraction layer.
- **Cost optimization**: Với proper caching và prompt optimization, giảm được 60-70% API cost. Mỗi tháng tiết kiệm hàng nghìn dollars cho apps có thousands users.
- **Reliability**: Error handling và retry logic ensure 99.9% success rate despite OpenAI occasional hiccups. Users không thấy intermittent errors.
- **Performance monitoring**: Centralized tracking giúp identify bottlenecks. Nếu summarization chậm, có thể tune timeout settings hay optimize prompts.
- **Testing và debugging**: Mock OpenAIService trong unit tests để test business logic độc lập. Không cần actual API calls (costly và slow) trong test suite.

#### **email_service.py** - Email Business Logic

```python
class EmailService:
    async def summarize_email(content: str, length: str) -> SummaryResult
    async def analyze_sentiment(content: str) -> SentimentScore
    def extract_key_info(content: str) -> KeyInfo
    def clean_email_html(html: str) -> str
    async def generate_reply_suggestions(thread: EmailThread) -> List[Reply]
```

**Trách nhiệm và Chức năng Chi tiết**:

Service này là layer orchestration giữa routers và OpenAI service. Chuyên xử lý các tác vụ specific cho emails, không phải generic AI tasks.

**Email Content Preprocessing**:

**1. HTML Cleaning & Text Extraction**:

- **Vấn đề**: Emails từ Gmail API chứa HTML với inline styles, tracking pixels, signatures, quoted replies. Gửi trực tiếp cho AI waste tokens và reduce quality.
- **Solution**: Multi-step cleaning pipeline:
  - Remove `<script>`, `<style>`, `<iframe>` tags - không có useful content
  - Strip inline CSS (`style="..."`) - chỉ là visual formatting
  - Extract plain text from HTML, preserve paragraph structure
  - Remove email signatures (pattern matching "Sent from iPhone", "Best regards\n[Name]")
  - Strip quoted replies (`>` lines, `On [date], [person] wrote:` blocks)
  - Normalize whitespace - nhiều consecutive newlines → 2 newlines
- **Kết quả**: Từ 5000 chars HTML → 1000 chars clean text. Giảm 80% tokens, AI focus vào actual content.

**2. Key Information Extraction**:

- **Structured data extraction**: Tự động identify dates (meeting times, deadlines), names (people mentioned), action items ("Please review", "Need your approval"), links/attachments.
- **Regex + NLP**: Combine regex patterns (dates, emails, URLs) với simple NLP (verb phrases for actions). Không cần full NER model - too heavy.
- **Use case**: Show extracted info separate từ summary. User xem ngay "Meeting: Jan 15 2pm", "Deadline: Friday", "Action: Review document" mà không cần đọc full summary.

**3. Context-Aware Summarization**:

- **Length parameter**: User chọn summary length. Short (2-3 sentences, <50 words) cho quick scan. Medium (1 paragraph, ~100 words) for most cases. Long (bullet points, 150-200 words) cho complex emails.
- **Adaptive prompts**: Different prompts cho different email types:
  - **Newsletter/marketing**: Focus vào main offer, CTA
  - **Work emails**: Highlight action items, deadlines, decisions needed
  - **Thread replies**: Summarize new information, what changed from previous emails
  - **Automated notifications**: Extract key status update
- **Priority detection**: Identify high-priority emails (urgent keywords, CEO sender, specific subjects). Summaries for urgent emails include "Priority: High" flag.

**4. Sentiment Analysis**:

- **Tại sao cần**: Hiểu tone của email (angry customer complaint, happy feedback, neutral update). Giúp prioritize responses.
- **Implementation**: Light-weight approach - count positive/negative words, analyze punctuation (!!! vs .), detect caps lock. Không cần heavy ML model.
- **Output**: Score -1.0 (very negative) → +1.0 (very positive). Metadata cho UI để show indicators.

**5. Smart Reply Generation**:

- **Thread context**: Analyze full email thread (last 5 emails), không chỉ latest email. Hiểu conversation history để suggest relevant replies.
- **Tone matching**: Detect sender's formality level. Nếu sender dùng "Hi", "Thanks", suggest friendly tone. Nếu "Dear", "Regards", suggest formal.
- **Multiple suggestions**: Generate 3 replies:
  - **Positive/Accepting**: "Sounds great! I'll review by EOD."
  - **Neutral/Requesting**: "Thanks. Could you clarify [X]?"
  - **Declining/Pushing back**: "Unfortunately I'm not available. How about [alternative]?"
- **Template-based + AI**: Pre-defined templates cho common scenarios (meeting accept, document review) + AI customization for specific context. Balance quality và speed/cost.

**Lợi ích Kinh doanh**:

- **Improve UX**: Clean summaries giúp users quickly understand emails. Không overwhếelmed bởi information.
- **Save time**: Preprocessing đã done server-side. Frontend chỉ render results - no client-side processing needed.
- **Reduce errors**: Consistent cleaning logic ensure all emails processed same way. Không bị edge cases.
- **Extensible**: Easy add new features (categorization, spam detection, language translation) vì clean architecture.
- Context-aware processing

#### **embedding_service.py** - Semantic Search

```python
class EmbeddingService:
    def create_embeddings(self, texts):
        # Convert text to vector embeddings
        # Using OpenAI text-embedding-3-small

    def similarity_search(self, query, email_embeddings):
        # Cosine similarity calculation
        # Rank results by relevance
```

**Công dụng**:

- Tạo vector representations của emails
- So sánh ngữ nghĩa thay vì từ khóa
- Tìm emails liên quan ngay cả khi không có từ giống nhau

**Ví dụ thực tế**:

```
Query: "meeting about project deadline"
Tìm được: "discussion regarding delivery timeline"
→ Giống nghĩa nhưng không có từ nào trùng!
```

---

### 3️⃣ **schemas/ - Data Validation Layer**

**Mục đích**: Định nghĩa cấu trúc data và validation rules

#### **chat.py** - Chat Data Schemas

```python
class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str]

class ChatResponse(BaseModel):
    reply: str
    conversation_id: str
    tokens_used: int
```

**Pydantic Schemas - Tầng Validation Tự Động**:

**Tại sao cần Pydantic thay vì dictionaries thông thường**:

**1. Type Safety & Validation Tự Động**:

- **Vấn đề với dict**: Python dict không có type checking. Frontend có thể gửi `{"message": 123}` (number thay vì string) và code chạy bình thường cho đến khi crash ở runtime với cryptic error "int has no method upper()".
- **Pydantic solution**: Define `message: str` → FastAPI auto-reject requests với wrong types. Return 422 với clear message: "Field message: input should be a valid string". Frontend devs biết ngay lỗi ở đâu.
- **Field validators**: `Field(..., min_length=1, max_length=2000)` ensure message không empty và không quá dài. Prevent empty requests waste OpenAI tokens. Prevent 50k character messages crash system.
- **Optional fields**: `conversation_id: Optional[str] = None` cho phép field này missing. Flexible cho first message (no conversation yet) vs continuation.

**2. Data Coercion & Parsing**:

- **Auto conversion**: Frontend gửi `{"tokens_used": "150"}` (string) → Pydantic auto convert sang `150` (int). Convenient cho form inputs.
- **Datetime parsing**: Field với type `datetime` auto parse ISO strings, Unix timestamps, multiple formats. Không cần manual parsing.
- **Nested models**: `class ChatMessage(BaseModel): content: str; role: str` có thể nest trong `messages: List[ChatMessage]`. Complex data structures validated recursively.

**3. Security Benefits**:

- **Injection prevention**: Validation catch malicious inputs early. SQL injection strings, script tags, oversized payloads rejected before reaching business logic.
- **Data sanitization**: Combined với FastAPI, inputs automatically escaped. Prevent XSS attacks khi data returned to frontend.
- **Schema enforcement**: Unexpected fields ignored by default. Attacker không thể inject extra fields try to exploit vulnerabilities.

**4. Developer Experience**:

- **IDE autocomplete**: Define schemas → VSCode/PyCharm show available fields, types, constraints khi code. Reduce typos, speed up development.
- **Type checking**: Run `mypy` static type checker → catch type errors before runtime. "Argument message expected str, got int" errors found immediately.
- **Refactoring safety**: Change field name `message` → `text`. Type checker shows all places cần update. Safe refactoring across large codebase.

**5. Auto-Generated API Documentation**:

- **Swagger UI**: FastAPI reads schemas → generate interactive API docs at `/docs`. Developers see:
  - Required vs optional fields
  - Data types & constraints
  - Example requests/responses
  - Try it out directly trong browser
- **OpenAPI spec**: Export OpenAPI 3.0 JSON → generate TypeScript types cho frontend automatically. Single source of truth.

#### **email.py** - Email AI Schemas

```python
class EmailSummarizeRequest(BaseModel):
    email_id: str
    content: str
    length: Literal["short", "medium", "long"]

class SummaryResponse(BaseModel):
    summary: str
    key_points: List[str]
    sentiment: str
    metadata: SummaryMetadata
```

**Email-Specific Schema Design Rationale**:

**Request Schema Design**:

- **email_id**: Tracking purpose. Link summary back to specific email trong logs, caching. Type `str` (Gmail IDs are alphanumeric strings like "18c5f4a3b2d1e0f9").
- **content**: Email body. Max length 50,000 chars (GPT-4 context limit ~8k tokens ≈ 32k chars, but allow overhead). Prevent memory exhaustion from massive emails.
- **length parameter**: Enum `Literal["short", "medium", "long"]` instead of freeform string. Prevent typos ("shotr"), invalid values ("tiny"). Frontend dropdown maps directly to valid options. Type safety ensures only 3 values possible.

**Response Schema Architecture**:

- **summary**: Main output. String type (not array) for consistency. Frontend always gets single paragraph.
- **key_points**: Array cho structured data. Easier to render as bullet list. Each point is actionable insight.
- **sentiment**: Enum "positive"/"neutral"/"negative". Frontend uses này để show color indicators (green/gray/red icon).
- **metadata**: Nested object `{word_count_original, word_count_summary, reduction_percentage, processing_time_ms}`. Useful cho analytics và debugging. Separate từ main content to avoid cluttering response.

**Real-World Benefits**:

- **Frontend integration**: TypeScript type generation from schemas → zero manual type definitions. API contract guaranteed consistent.
- **Error prevention**: Schema catches bugs like missing fields early. "Field key_points required but missing" error trong development, not production.
- **Backwards compatibility**: Add new optional fields without breaking existing clients. Schema versioning possible.
- **Testing**: Mock responses using schemas ensure tests use realistic data structures.

---

### 4️⃣ **utils/ - Shared Utilities & Infrastructure**

**Mục đích**: Cross-cutting concerns không thuộc business logic nhưng critical cho production app

#### **handlers.py** - Global Exception Handling

```python
async def global_exception_handler(request, exc)
async def validation_exception_handler(request, exc)
async def http_exception_handler(request, exc)
```

**Exception Handling Strategy Chi Tiết**:

**Tại sao cần centralized error handling**:

**1. Consistency Across Application**:

- **Vấn đề**: Không có central handler → mỗi endpoint handle errors differently. Endpoint A return `{"error": "not found"}`, endpoint B return `{"message": "Error: not found"}`, endpoint C throw 500 Internal Server Error. Frontend developers confused, phải handle multiple error formats.
- **Giải pháp**: Global exception handler catch tất cả errors, format uniformly: `{"detail": "Error message", "code": "ERROR_CODE", "timestamp": "2026-01-12T10:30:00Z"}`. Mọi errors same structure.
- **Frontend benefit**: Single error handling logic. `if (response.detail) show error toast` works cho mọi errors.

**2. Security - Information Hiding**:

- **Danger**: Unhandled exceptions expose internal details. OpenAI API error might return `{"error": "Invalid API key sk-1234..."}`. Attacker sees partial API key, connection strings, file paths.
- **Solution**: Exception handler sanitize errors. Internal exceptions mapped to safe messages: `"AI service temporarily unavailable"`. Sensitive info logged server-side only, never sent to client.
- **Example transformation**:
  - Internal: `OpenAI API Error: RateLimitError on key sk-abc123xyz...`
  - Client sees: `"Too many requests, please try again later"`
  - Logs: Full error với stack trace, API key (masked), request details

**3. Logging & Monitoring Integration**:

- **Error tracking**: Handler automatically send errors đến monitoring service (Sentry, DataDog). Include context: user ID, request path, body, headers.
- **Alert thresholds**: Spike trong errors trigger alerts. 10 errors/minute → notify on-call engineer.
- **Error aggregation**: Group similar errors. "OpenAI timeout" happened 50 times last hour → identify systematic issue, not one-off bugs.

**4. Error Response Enrichment**:

- **Client-friendly messages**: Technical error "ValueError: invalid literal for int()" → user-friendly "Invalid input format".
- **Actionable guidance**: Instead of just "Error", include what user should do: "Invalid email format. Please use format: user@example.com".
- **Error codes**: Machine-readable codes cho frontend: `{"code": "RATE_LIMIT_EXCEEDED"}` → Frontend shows special UI (countdown timer until retry).
- **I18n support**: Error messages có thể translated based on Accept-Language header. Error codes stay same, messages localized.

**5. Different Handler Types**:

- **ValidationException**: Pydantic validation errors (422). Extract field-level errors, format nicely: `{"errors": [{"field": "email", "message": "Invalid email format"}]}`.
- **HTTPException**: FastAPI's HTTP exceptions (401, 403, 404). Pass through với proper formatting.
- **OpenAIException**: Specific handler for AI service errors. Implement retry logic, fallback responses.
- **DatabaseException**: MongoDB errors. Handle connection failures gracefully, don't expose DB schema.
- **CatchAll**: Any unhandled exception → log full details, return generic 500 error.

#### **logger.py** - Structured Logging System

```python
class StructuredLogger:
    def setup_logging()
    def log_request(request, response, duration)
    def log_ai_usage(model, tokens, cost)
    def log_error(exc, context)
```

**Production-Grade Logging Architecture**:

**Tại sao structured logging critical**:

**1. Debugging & Troubleshooting**:

- **Scenario**: User reports "AI summary không hiển thị". Với basic `print()` statements, impossible tìm root cause trong millions log lines.
- **Structured logs**: Search by user_id, email_id, endpoint trong Elasticsearch. Filter logs cho that specific request: `user_id:"user123" AND endpoint:"/api/email/summarize" AND timestamp:[2026-01-12T10:00 TO 2026-01-12T11:00]`. Find exact sequence: Request received → Cleaned content → Called OpenAI → API timeout → Returned cached summary.
- **Correlation IDs**: Each request gets unique ID. All related logs tagged. Trace request through microservices (Frontend → Backend → AI Service → OpenAI).

**2. Performance Monitoring**:

- **Response time tracking**: Log duration của mỗi operation: `{"operation": "summarize_email", "duration_ms": 2340, "email_length": 5000}`. Identify slow operations.
- **Percentiles**: Calculate p50, p95, p99 latencies. "95% of summarization requests complete trong 3 seconds" → set SLA targets.
- **Bottleneck identification**: Logs show "OpenAI API takes 2200ms out of 2340ms total" → optimize by caching or parallel requests.

**3. Cost Tracking & Optimization**:

- **Token usage logging**: Every OpenAI call logged: `{"model": "gpt-4o-mini", "input_tokens": 1500, "output_tokens": 200, "cost_usd": 0.0034}`. Aggregate daily costs.
- **Per-user tracking**: Which users consume most tokens? Premium users reasonable, but free users abusing? Implement quotas.
- **Feature analysis**: Summarization uses 70% of tokens, chat 20%, search 10% → prioritize optimizing summarization prompts.
- **Budget alerts**: Daily spending exceeds $50 → alert triggered, investigate spike or attack.

**4. Security Auditing**:

- **Authentication logs**: Track login attempts, failures, IP addresses. Detect brute force attacks.
- **Access logs**: Who accessed what emails? Critical cho compliance (GDPR, HIPAA). "User X accessed email Y at timestamp Z".
- **Suspicious activity**: Failed authentication from 10 IPs in 1 minute → potential credential stuffing attack.

**5. Log Formats & Destinations**:

- **JSON format**: Structured logs in JSON easily parsed by log aggregators. `{"level": "ERROR", "timestamp": "...", "message": "...", "context": {...}}`.
- **Multiple outputs**: Console (development), files (production), Elasticsearch (analytics), Sentry (errors), CloudWatch (AWS).
- **Log levels**: DEBUG (detailed), INFO (important events), WARNING (concerning), ERROR (failures), CRITICAL (system down). Production typically INFO+.
- **Log rotation**: Prevent disk fill. Rotate daily, compress old logs, delete after 30 days (or send to cold storage).

---

## 🔄 Luồng Xử Lý (Request Flow)

### **Ví Dụ: Tóm Tắt Email**

```
1. Frontend → POST /api/email/summarize
   Body: { email_id: "123", content: "..." }

2. Router (email.py)
   ├─ Validate request với EmailSummarizeRequest schema
   ├─ Check authentication (nếu có)
   └─ Call email_service.summarize()

3. Service (email_service.py)
   ├─ Clean HTML & formatting
   ├─ Build optimization prompt
   ├─ Call openai_service.generate()
   └─ Parse & structure response

4. OpenAI Service (openai_service.py)
   ├─ Prepare API request
   ├─ Call OpenAI API
   ├─ Handle rate limits/errors
   └─ Return completion

5. Router returns response
   └─ EmailSummarizeResponse with summary data

6. Frontend displays summary to user
```

**Tổng thời gian**: ~2-5 giây (phụ thuộc OpenAI response time)

---

## 🔌 Tích Hợp Với Backend (Backend Integration)

### **Backend gọi AI Service như thế nào?**

```java
// Backend Spring Boot code
@Service
public class AIServiceClient {
    private final RestTemplate restTemplate;
    private final String aiServiceUrl = "http://ai:8000";

    public EmailSummary summarizeEmail(String emailId, String content) {
        var request = new SummarizeRequest(emailId, content);
        var response = restTemplate.postForObject(
            aiServiceUrl + "/api/email/summarize",
            request,
            EmailSummaryResponse.class
        );
        return response;
    }
}
```

**Ưu điểm**:

- Backend không cần biết OpenAI API
- Dễ thay đổi AI provider
- Service-to-service communication qua Docker network

---

## 🐳 Deployment với Docker

### **Dockerfile**

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml ./
RUN pip install uv && uv sync
COPY . .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### **Docker Compose**

```yaml
services:
  ai:
    build: ./ai
    ports:
      - "8000:8000"
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
    networks:
      - email-network
```

**Lợi ích**:

- Consistent environment (dev = production)
- Easy scaling (docker-compose scale ai=3)
- Isolated dependencies

---

## 📊 Monitoring & Performance

### **Key Metrics**

1. **API Performance**

   - Average response time: <3s
   - Error rate: <1%
   - Throughput: 100 req/min

2. **OpenAI Usage**

   - Tokens per request: ~500-1000
   - Cost per request: $0.001-0.005
   - Monthly budget: Track & alert

3. **Cache Hit Rate**
   - Summary cache: 60%+
   - Embedding cache: 80%+
   - Cost savings: 50%+

---

## 🔐 Security Best Practices

1. **API Key Management**

   - Never commit keys to git
   - Use environment variables
   - Rotate keys regularly

2. **Rate Limiting**

   - Prevent abuse
   - Control costs
   - Per-user quotas

3. **Input Validation**

   - Sanitize all inputs
   - Max length limits
   - Type checking

4. **Error Handling**
   - Don't expose internal errors
   - Log sensitive errors separately
   - User-friendly messages

---

## 🚀 Future Enhancements

### **Planned Features**

1. **Advanced AI Capabilities**

   - Email categorization (important/spam/promotional)
   - Sentiment analysis
   - Auto-labeling suggestions

2. **Performance Optimizations**

   - Redis caching for summaries
   - Batch processing for embeddings
   - Response streaming for long generations

3. **Multi-Model Support**

   - Claude 3 for long contexts
   - Local models for privacy
   - Cost-optimized routing

4. **Analytics Dashboard**
   - Usage statistics
   - Cost tracking
   - Performance metrics

---

---

## 🧪 Testing Strategy (Chiến Lược Testing)

### **1. Unit Testing Strategy**

#### **Testing Services Layer**

```python
# tests/test_openai_service.py
class TestOpenAIService:
    def test_generate_summary_success(...)
    def test_summarize_empty_content(...)
    def test_handle_openai_error(...)
    def test_token_counting(...)
    def test_prompt_optimization(...)
```

**Chiến lược Unit Testing Chi tiết**:

**Mục tiêu Unit Tests**:

- **Isolation**: Test từng function/method độc lập, không phụ thuộc external services (OpenAI API, database). Mock tất cả dependencies.
- **Speed**: Unit tests phải chạy nhanh (<1ms per test). Entire suite 1000+ tests chạy trong <10 seconds. Fast feedback loop cho developers.
- **Coverage**: Target 85%+ code coverage. Cover happy paths, edge cases, error scenarios. Focus vào business logic critical.

**Mock Strategy cho OpenAI API**:

**Tại sao phải mock**:

- OpenAI API calls costly ($0.002 per request). Chạy test suite 100 lần/ngày = $200/month chỉ cho testing. Mock = free.
- API slow (1-3 seconds latency). Tests với real API chạy 100x chậm hơn. Developer experience tệ.
- API có rate limits (3500 requests/minute). Tests spam requests = hit limits, CI/CD pipelines fail.
- Tests phải deterministic. OpenAI responses có randomness (temperature > 0) = flaky tests. Mock return fixed responses.

**Mock implementation**:

```python
@patch('openai.ChatCompletion.create')  # Replace real API call
def test_summarize(self, mock_api):
    # Control what API returns
    mock_api.return_value = MockResponse(content="Mocked summary")

    result = service.summarize("Long text...")

    # Verify function logic works correctly
    assert result == "Mocked summary"
    # Verify API called với correct parameters
    assert mock_api.called_with(model="gpt-4o-mini", messages=[...])
```

**Test Categories**:

**1. Happy Path Tests** (normal usage):

- Test với valid input, expect successful response
- `test_summarize_success`: Email content valid → summary returned
- `test_embeddings_generation`: Text array → vector array
- Cover 80% use cases

**2. Edge Case Tests** (boundary conditions):

- `test_summarize_empty_content`: Empty string → ValueError
- `test_very_long_email`: 50k words → truncate then summarize
- `test_special_characters`: HTML, emojis, unicode → handle gracefully
- `test_null_values`: None inputs → proper error messages

**3. Error Handling Tests**:

- `test_openai_rate_limit`: API returns 429 → retry với backoff
- `test_openai_timeout`: API timeout → fallback mechanism
- `test_invalid_api_key`: Wrong key → authentication error
- `test_network_failure`: Connection error → circuit breaker opens

**Coverage Metrics**:

- **Line coverage**: 90%+ (most code paths executed)
- **Branch coverage**: 80%+ (if/else branches covered)
- **Function coverage**: 95%+ (all functions tested)
- Tools: `pytest-cov`, generate HTML reports, CI fails if coverage drops

#### **Testing Routers Layer**

```python
# tests/test_email_router.py
class TestEmailRouter:
    def test_summarize_endpoint_success(...)
    def test_summarize_invalid_input(...)
    def test_summarize_unauthorized(...)
    def test_rate_limiting(...)
```

**Router Testing Strategy**:

**FastAPI TestClient**: Simulate HTTP requests without running actual server. No network overhead, pure Python calls.

**Test scenarios**:

**1. Request Validation** (Pydantic schemas):

- `test_missing_required_fields`: Request without `content` → 422 Unprocessable Entity
- `test_invalid_field_types`: Send number instead string → validation error với detailed message
- `test_extra_fields_ignored`: Unknown fields trong JSON → ignored, không break
- FastAPI auto-validate, tests ensure schemas correct

**2. Response Format**:

- `test_success_response_structure`: Verify response có correct fields (`summary`, `key_points`, `metadata`)
- `test_status_codes`: Success = 200, validation error = 422, server error = 500
- `test_response_headers`: Content-Type application/json, CORS headers present

**3. Authentication & Authorization**:

- `test_missing_auth_header`: No Authorization header → 401 Unauthorized
- `test_invalid_token`: Bad JWT → 401 với error "Invalid token"
- `test_expired_token`: Expired JWT → 401 với error "Token expired"
- Mock authentication middleware

**4. Error Scenarios**:

- `test_service_layer_error`: Service throws exception → 500 Internal Server Error
- `test_timeout_handling`: Service takes too long → 504 Gateway Timeout
- Ensure errors logged properly, don't expose internal details trong response

### **2. Integration Testing**

```python
# tests/integration/test_email_flow.py
class TestEmailIntegration:
    async def test_full_summarization_flow(...)
    async def test_semantic_search_flow(...)
    async def test_chat_conversation_flow(...)

            # Search for "quarterly results"
            response = await client.post(
                "/api/email/semantic-search",
                json={
                    "query": "quarterly results",
                    "emails": emails
                }
            )

            results = response.json()["results"]
            # Should rank financial emails higher
            assert results[0]["id"] in ["1", "2"]
```

### **3. Load Testing**

```python
# tests/load/locustfile.py
from locust import HttpUser, task, between

class AIServiceUser(HttpUser):
    wait_time = between(1, 3)

    @task(3)
    def summarize_email(self):
        self.client.post(
            "/api/email/summarize",
            json={
                "email_id": f"load_test_{self.user_id}",
                "content": "Long email content " * 100,
                "length": "short"
            }
        )

    @task(1)
    def chat_message(self):
        self.client.post(
            "/api/chat",
            json={
                "message": "Help me understand this email",
                "conversation_id": f"conv_{self.user_id}"
            }
        )

# Run: locust -f tests/load/locustfile.py --host=http://localhost:8000
# Target: 100 users, 5 req/s sustained
```

### **4. Test Coverage Goals**

- **Unit Tests**: 85%+ coverage
- **Integration Tests**: All critical paths
- **Load Tests**: 100 concurrent users, <3s response time
- **Security Tests**: OWASP Top 10 vulnerabilities

---

## 🚀 Advanced Implementation Patterns

### **1. Prompt Engineering Best Practices**

#### **Structured Prompts**

```python
class PromptTemplates:
    EMAIL_SUMMARY_SYSTEM = """You are an expert email summarizer.
    Your task is to create concise, actionable summaries.

    Guidelines:
    - Focus on key information and action items
    - Use bullet points for clarity
    - Keep language professional
    - Highlight deadlines and important dates
    - Identify the main purpose of the email
    """

    EMAIL_SUMMARY_USER_SHORT = """Summarize this email in 2-3 sentences:

Email: {email_content}

Summary:"""

    EMAIL_SUMMARY_USER_DETAILED = """Provide a detailed summary with:
1. Main topic
2. Key points (3-5 bullets)
3. Action items required
4. Deadlines mentioned
5. People involved

Email: {email_content}"""

    SEMANTIC_SEARCH_SYSTEM = """You are a semantic search expert.
    Compare the search query with email content and return a relevance score.
    Consider synonyms, context, and intent, not just keyword matches."""

    CHAT_ASSISTANT_SYSTEM = """You are a helpful email assistant.
    You can help users:
    - Understand their emails
    - Draft replies
    - Organize their inbox
    - Find specific information

    Be concise, professional, and actionable."""

class PromptBuilder:
    @staticmethod
    def build_summary_prompt(
        content: str,
        style: str = "short",
        focus_areas: list[str] = None
    ) -> dict:
        """Build optimized summary prompt"""
        system_msg = PromptTemplates.EMAIL_SUMMARY_SYSTEM

        if style == "short":
            user_msg = PromptTemplates.EMAIL_SUMMARY_USER_SHORT.format(
                email_content=content
            )
        else:
            user_msg = PromptTemplates.EMAIL_SUMMARY_USER_DETAILED.format(
                email_content=content
            )

        if focus_areas:
            user_msg += f"\n\nPay special attention to: {', '.join(focus_areas)}"

        return {
            "messages": [
                {"role": "system", "content": system_msg},
                {"role": "user", "content": user_msg}
            ],
            "temperature": 0.3,  # Lower for more consistent summaries
            "max_tokens": 500 if style == "short" else 1000
        }
```

#### **Token Optimization**

```python
class TokenOptimizer:
    @staticmethod
    def truncate_content(content: str, max_tokens: int = 3000) -> str:
        """Intelligently truncate content to fit token limit"""
        import tiktoken

        encoder = tiktoken.encoding_for_model("gpt-4")
        tokens = encoder.encode(content)

        if len(tokens) <= max_tokens:
            return content

        # Truncate from middle, keep beginning and end
        keep_start = max_tokens // 2
        keep_end = max_tokens - keep_start

        truncated = tokens[:keep_start] + tokens[-keep_end:]
        return encoder.decode(truncated)

    @staticmethod
    def estimate_cost(prompt: str, completion: str, model: str = "gpt-4o-mini"):
        """Estimate API call cost"""
        import tiktoken

        encoder = tiktoken.encoding_for_model("gpt-4")
        prompt_tokens = len(encoder.encode(prompt))
        completion_tokens = len(encoder.encode(completion))

        # Pricing (as of 2024)
        prices = {
            "gpt-4o-mini": {"input": 0.00015, "output": 0.0006},  # per 1K tokens
            "gpt-4": {"input": 0.03, "output": 0.06}
        }

        price = prices.get(model, prices["gpt-4o-mini"])
        cost = (
            (prompt_tokens / 1000) * price["input"] +
            (completion_tokens / 1000) * price["output"]
        )

        return {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
            "estimated_cost_usd": round(cost, 6)
        }
```

### **2. Caching Strategy**

```python
from functools import lru_cache
from datetime import datetime, timedelta
import hashlib
import json

class CacheService:
    """In-memory + Redis caching for AI responses"""

    def __init__(self, redis_client=None):
        self.redis = redis_client
        self.memory_cache = {}
        self.cache_ttl = timedelta(hours=24)

    def _generate_key(self, email_id: str, operation: str, params: dict) -> str:
        """Generate unique cache key"""
        param_str = json.dumps(params, sort_keys=True)
        content = f"{email_id}:{operation}:{param_str}"
        return f"ai_cache:{hashlib.md5(content.encode()).hexdigest()}"

    async def get_or_compute(
        self,
        email_id: str,
        operation: str,
        compute_fn,
        params: dict = None,
        ttl: int = 86400  # 24 hours
    ):
        """Get from cache or compute and cache"""
        params = params or {}
        cache_key = self._generate_key(email_id, operation, params)

        # Try memory cache first
        if cache_key in self.memory_cache:
            cached_data, cached_time = self.memory_cache[cache_key]
            if datetime.now() - cached_time < self.cache_ttl:
                return cached_data

        # Try Redis cache
        if self.redis:
            cached = await self.redis.get(cache_key)
            if cached:
                return json.loads(cached)

        # Compute result
        result = await compute_fn()

        # Store in both caches
        self.memory_cache[cache_key] = (result, datetime.now())
        if self.redis:
            await self.redis.setex(
                cache_key,
                ttl,
                json.dumps(result)
            )

        return result

    async def invalidate(self, email_id: str = None, operation: str = None):
        """Invalidate cache entries"""
        if email_id and operation:
            # Invalidate specific entry
            pattern = f"ai_cache:*{email_id}*{operation}*"
        elif email_id:
            # Invalidate all for email
            pattern = f"ai_cache:*{email_id}*"
        else:
            # Invalidate all
            pattern = "ai_cache:*"

        if self.redis:
            keys = await self.redis.keys(pattern)
            if keys:
                await self.redis.delete(*keys)

        # Clear memory cache
        self.memory_cache.clear()

# Usage in service
class EmailService:
    def __init__(self):
        self.cache = CacheService()
        self.openai = OpenAIService()

    async def summarize_with_cache(self, email_id: str, content: str):
        return await self.cache.get_or_compute(
            email_id=email_id,
            operation="summary",
            compute_fn=lambda: self.openai.summarize(content),
            params={"length": "short"}
        )
```

### **3. Rate Limiting Implementation**

```python
from datetime import datetime, timedelta
from collections import defaultdict
import asyncio

class RateLimiter:
    """Token bucket rate limiter"""

    def __init__(
        self,
        max_requests: int = 100,
        time_window: int = 60,  # seconds
        max_burst: int = 10
    ):
        self.max_requests = max_requests
        self.time_window = time_window
        self.max_burst = max_burst
        self.buckets = defaultdict(lambda: {
            "tokens": max_requests,
            "last_update": datetime.now()
        })

    def _refill_bucket(self, bucket: dict):
        """Refill tokens based on elapsed time"""
        now = datetime.now()
        elapsed = (now - bucket["last_update"]).total_seconds()

        # Refill rate: max_requests per time_window
        refill_rate = self.max_requests / self.time_window
        tokens_to_add = elapsed * refill_rate

        bucket["tokens"] = min(
            self.max_requests,
            bucket["tokens"] + tokens_to_add
        )
        bucket["last_update"] = now

    async def acquire(self, user_id: str, cost: int = 1) -> bool:
        """Try to acquire tokens"""
        bucket = self.buckets[user_id]
        self._refill_bucket(bucket)

        if bucket["tokens"] >= cost:
            bucket["tokens"] -= cost
            return True

        return False

    def get_wait_time(self, user_id: str, cost: int = 1) -> float:
        """Calculate wait time until tokens available"""
        bucket = self.buckets[user_id]
        self._refill_bucket(bucket)

        if bucket["tokens"] >= cost:
            return 0.0

        tokens_needed = cost - bucket["tokens"]
        refill_rate = self.max_requests / self.time_window
        wait_time = tokens_needed / refill_rate

        return wait_time

# Middleware implementation
from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse

rate_limiter = RateLimiter(max_requests=100, time_window=60)

@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    # Extract user ID from request (JWT, API key, etc.)
    user_id = request.headers.get("X-User-ID", "anonymous")

    # Different costs for different operations
    cost_map = {
        "/api/email/summarize": 5,
        "/api/email/semantic-search": 10,
        "/api/chat": 2
    }
    cost = cost_map.get(request.url.path, 1)

    if not await rate_limiter.acquire(user_id, cost):
        wait_time = rate_limiter.get_wait_time(user_id, cost)
        return JSONResponse(
            status_code=429,
            content={
                "error": "Rate limit exceeded",
                "retry_after": int(wait_time),
                "message": f"Please wait {int(wait_time)} seconds"
            },
            headers={"Retry-After": str(int(wait_time))}
        )

    response = await call_next(request)
    return response
```

### **4. Error Handling & Retry Logic**

```python
import asyncio
from functools import wraps
from typing import TypeVar, Callable
import logging

T = TypeVar('T')
logger = logging.getLogger(__name__)

class RetryConfig:
    def __init__(
        self,
        max_retries: int = 3,
        initial_delay: float = 1.0,
        max_delay: float = 60.0,
        exponential_base: float = 2.0,
        jitter: bool = True
    ):
        self.max_retries = max_retries
        self.initial_delay = initial_delay
        self.max_delay = max_delay
        self.exponential_base = exponential_base
        self.jitter = jitter

def async_retry(config: RetryConfig = None):
    """Decorator for async functions with exponential backoff retry"""
    config = config or RetryConfig()

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> T:
            last_exception = None

            for attempt in range(config.max_retries + 1):
                try:
                    return await func(*args, **kwargs)

                except Exception as e:
                    last_exception = e

                    if attempt == config.max_retries:
                        logger.error(
                            f"Failed after {config.max_retries} retries: {func.__name__}",
                            exc_info=True
                        )
                        raise

                    # Calculate delay with exponential backoff
                    delay = min(
                        config.initial_delay * (config.exponential_base ** attempt),
                        config.max_delay
                    )

                    # Add jitter to prevent thundering herd
                    if config.jitter:
                        import random
                        delay *= (0.5 + random.random())

                    logger.warning(
                        f"Attempt {attempt + 1} failed for {func.__name__}, "
                        f"retrying in {delay:.2f}s: {str(e)}"
                    )

                    await asyncio.sleep(delay)

            raise last_exception

        return wrapper
    return decorator

# Usage
class OpenAIService:
    @async_retry(RetryConfig(max_retries=3, initial_delay=2.0))
    async def call_openai_api(self, messages: list) -> str:
        """Call OpenAI with automatic retry"""
        try:
            response = await self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                temperature=0.7,
                max_tokens=1000
            )
            return response.choices[0].message.content

        except openai.RateLimitError as e:
            logger.warning("Rate limit hit, will retry")
            raise

        except openai.APIError as e:
            logger.error(f"OpenAI API error: {e}")
            raise

        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            raise

class CircuitBreaker:
    """Circuit breaker pattern for external services"""

    def __init__(
        self,
        failure_threshold: int = 5,
        timeout: int = 60,
        expected_exception = Exception
    ):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.expected_exception = expected_exception
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN

    def call(self, func, *args, **kwargs):
        if self.state == "OPEN":
            if datetime.now() - self.last_failure_time > timedelta(seconds=self.timeout):
                self.state = "HALF_OPEN"
            else:
                raise Exception("Circuit breaker is OPEN")

        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result

        except self.expected_exception as e:
            self._on_failure()
            raise

    def _on_success(self):
        self.failure_count = 0
        self.state = "CLOSED"

    def _on_failure(self):
        self.failure_count += 1
        self.last_failure_time = datetime.now()

        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"
            logger.error(f"Circuit breaker opened after {self.failure_count} failures")
```

---

## 📊 Monitoring & Observability

### **1. Application Metrics**

```python
from prometheus_client import Counter, Histogram, Gauge
import time

# Define metrics
request_count = Counter(
    'ai_service_requests_total',
    'Total AI service requests',
    ['endpoint', 'status']
)

request_duration = Histogram(
    'ai_service_request_duration_seconds',
    'Request duration',
    ['endpoint']
)

openai_api_calls = Counter(
    'openai_api_calls_total',
    'Total OpenAI API calls',
    ['model', 'status']
)

openai_tokens_used = Counter(
    'openai_tokens_used_total',
    'Total tokens consumed',
    ['model', 'type']  # type: prompt or completion
)

openai_cost = Counter(
    'openai_cost_usd_total',
    'Total cost in USD',
    ['model']
)

cache_hits = Counter(
    'cache_hits_total',
    'Total cache hits',
    ['operation']
)

cache_misses = Counter(
    'cache_misses_total',
    'Total cache misses',
    ['operation']
)

active_requests = Gauge(
    'ai_service_active_requests',
    'Number of active requests'
)

# Middleware to track metrics
@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    active_requests.inc()
    start_time = time.time()

    try:
        response = await call_next(request)
        status = "success"
        status_code = response.status_code
    except Exception as e:
        status = "error"
        status_code = 500
        raise
    finally:
        duration = time.time() - start_time

        request_count.labels(
            endpoint=request.url.path,
            status=status
        ).inc()

        request_duration.labels(
            endpoint=request.url.path
        ).observe(duration)

        active_requests.dec()

    return response

# Service-level metrics
class MetricsService:
    @staticmethod
    def track_openai_call(model: str, prompt_tokens: int, completion_tokens: int):
        openai_api_calls.labels(model=model, status="success").inc()
        openai_tokens_used.labels(model=model, type="prompt").inc(prompt_tokens)
        openai_tokens_used.labels(model=model, type="completion").inc(completion_tokens)

        # Calculate cost
        cost = TokenOptimizer.estimate_cost("", "", model)["estimated_cost_usd"]
        openai_cost.labels(model=model).inc(cost)

    @staticmethod
    def track_cache(operation: str, hit: bool):
        if hit:
            cache_hits.labels(operation=operation).inc()
        else:
            cache_misses.labels(operation=operation).inc()

# Expose metrics endpoint
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST

@app.get("/metrics")
async def metrics():
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )
```

### **2. Logging Configuration**

```python
import logging
import sys
from logging.handlers import RotatingFileHandler
import json
from datetime import datetime

class JSONFormatter(logging.Formatter):
    """Format logs as JSON for easy parsing"""

    def format(self, record):
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno
        }

        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        # Add extra fields
        if hasattr(record, 'user_id'):
            log_data["user_id"] = record.user_id
        if hasattr(record, 'request_id'):
            log_data["request_id"] = record.request_id

        return json.dumps(log_data)

def setup_logging(app_name: str = "ai-service", level: str = "INFO"):
    """Configure application logging"""

    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, level.upper()))

    # Console handler (for development)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.DEBUG)
    console_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    console_handler.setFormatter(console_formatter)

    # File handler with rotation (for production)
    file_handler = RotatingFileHandler(
        f'{app_name}.log',
        maxBytes=10*1024*1024,  # 10MB
        backupCount=5
    )
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(JSONFormatter())

    # Add handlers
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)

    # Silence noisy libraries
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("openai").setLevel(logging.WARNING)

    return root_logger

# Usage in application
logger = setup_logging()

# Log with context
logger.info(
    "Email summarized successfully",
    extra={
        "user_id": "user123",
        "email_id": "email456",
        "summary_length": 150,
        "tokens_used": 500
    }
)
```

### **3. Distributed Tracing**

```python
from opentelemetry import trace
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

def setup_tracing(app):
    """Setup distributed tracing with Jaeger"""

    # Create tracer provider
    resource = Resource(attributes={
        "service.name": "ai-service"
    })

    provider = TracerProvider(resource=resource)

    # Configure Jaeger exporter
    jaeger_exporter = JaegerExporter(
        agent_host_name="localhost",
        agent_port=6831,
    )

    provider.add_span_processor(
        BatchSpanProcessor(jaeger_exporter)
    )

    trace.set_tracer_provider(provider)

    # Instrument FastAPI
    FastAPIInstrumentor.instrument_app(app)

    return trace.get_tracer(__name__)

tracer = setup_tracing(app)

# Use in services
class EmailService:
    async def summarize(self, email_id: str, content: str):
        with tracer.start_as_current_span("summarize_email") as span:
            span.set_attribute("email_id", email_id)
            span.set_attribute("content_length", len(content))

            # Check cache
            with tracer.start_as_current_span("check_cache"):
                cached = await self.cache.get(email_id)
                if cached:
                    span.set_attribute("cache_hit", True)
                    return cached

            # Call OpenAI
            with tracer.start_as_current_span("call_openai"):
                summary = await self.openai.summarize(content)
                span.set_attribute("summary_length", len(summary))

            # Store in cache
            with tracer.start_as_current_span("store_cache"):
                await self.cache.set(email_id, summary)

            return summary
```

---

## 🔧 Deployment & DevOps

### **1. Docker Configuration**

```dockerfile
# Dockerfile.production
FROM python:3.12-slim as builder

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN pip install uv && uv sync --frozen --no-dev

# Production stage
FROM python:3.12-slim

# Create non-root user
RUN useradd -m -u 1000 appuser

# Copy dependencies from builder
COPY --from=builder /app/.venv /app/.venv

# Copy application code
WORKDIR /app
COPY . .

# Set ownership
RUN chown -R appuser:appuser /app

# Switch to non-root user
USER appuser

# Environment variables
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8000/health')"

# Expose port
EXPOSE 8000

# Run application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

### **2. Docker Compose for Development**

```yaml
# docker-compose.yml
version: "3.8"

services:
  ai-service:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: email-ai-service
    ports:
      - "8000:8000"
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - REDIS_URL=redis://redis:6379
      - LOG_LEVEL=INFO
      - ENVIRONMENT=production
    volumes:
      - ./logs:/app/logs
    depends_on:
      - redis
    networks:
      - email-network
    restart: unless-stopped
    deploy:
      resources:
        limits:
          cpus: "2"
          memory: 2G
        reservations:
          cpus: "1"
          memory: 1G

  redis:
    image: redis:7-alpine
    container_name: email-redis
    ports:
      - "6379:6379"
    volumes:
      - redis-data:/data
    networks:
      - email-network
    command: redis-server --appendonly yes
    restart: unless-stopped

  prometheus:
    image: prom/prometheus:latest
    container_name: email-prometheus
    ports:
      - "9090:9090"
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus-data:/prometheus
    networks:
      - email-network
    command:
      - "--config.file=/etc/prometheus/prometheus.yml"
      - "--storage.tsdb.path=/prometheus"
    restart: unless-stopped

  grafana:
    image: grafana/grafana:latest
    container_name: email-grafana
    ports:
      - "3001:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
    volumes:
      - grafana-data:/var/lib/grafana
      - ./grafana/dashboards:/etc/grafana/provisioning/dashboards
    networks:
      - email-network
    restart: unless-stopped

networks:
  email-network:
    driver: bridge

volumes:
  redis-data:
  prometheus-data:
  grafana-data:
```

### **3. Kubernetes Deployment**

```yaml
# k8s/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ai-service
  namespace: email-app
spec:
  replicas: 3
  selector:
    matchLabels:
      app: ai-service
  template:
    metadata:
      labels:
        app: ai-service
        version: v1.0.0
    spec:
      containers:
        - name: ai-service
          image: your-registry/ai-service:latest
          ports:
            - containerPort: 8000
              name: http
          env:
            - name: OPENAI_API_KEY
              valueFrom:
                secretKeyRef:
                  name: ai-service-secrets
                  key: openai-api-key
            - name: REDIS_URL
              value: "redis://redis-service:6379"
          resources:
            requests:
              memory: "512Mi"
              cpu: "500m"
            limits:
              memory: "2Gi"
              cpu: "2000m"
          livenessProbe:
            httpGet:
              path: /health
              port: 8000
            initialDelaySeconds: 30
            periodSeconds: 10
          readinessProbe:
            httpGet:
              path: /health
              port: 8000
            initialDelaySeconds: 5
            periodSeconds: 5
          volumeMounts:
            - name: logs
              mountPath: /app/logs
      volumes:
        - name: logs
          emptyDir: {}

---
apiVersion: v1
kind: Service
metadata:
  name: ai-service
  namespace: email-app
spec:
  selector:
    app: ai-service
  ports:
    - port: 80
      targetPort: 8000
      protocol: TCP
  type: ClusterIP

---
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: ai-service-hpa
  namespace: email-app
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: ai-service
  minReplicas: 2
  maxReplicas: 10
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 70
    - type: Resource
      resource:
        name: memory
        target:
          type: Utilization
          averageUtilization: 80
```

### **4. CI/CD Pipeline**

```yaml
# .github/workflows/deploy.yml
name: Deploy AI Service

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: "3.12"

      - name: Install dependencies
        run: |
          pip install uv
          uv sync

      - name: Run linter
        run: |
          uv run ruff check .

      - name: Run type checker
        run: |
          uv run mypy .

      - name: Run tests
        run: |
          uv run pytest --cov=. --cov-report=xml

      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          file: ./coverage.xml

  build:
    needs: test
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    steps:
      - uses: actions/checkout@v3

      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v2

      - name: Login to Docker Registry
        uses: docker/login-action@v2
        with:
          registry: ${{ secrets.DOCKER_REGISTRY }}
          username: ${{ secrets.DOCKER_USERNAME }}
          password: ${{ secrets.DOCKER_PASSWORD }}

      - name: Build and push
        uses: docker/build-push-action@v4
        with:
          context: .
          push: true
          tags: |
            ${{ secrets.DOCKER_REGISTRY }}/ai-service:latest
            ${{ secrets.DOCKER_REGISTRY }}/ai-service:${{ github.sha }}
          cache-from: type=gha
          cache-to: type=gha,mode=max

  deploy:
    needs: build
    runs-on: ubuntu-latest
    steps:
      - name: Deploy to Kubernetes
        uses: azure/k8s-deploy@v4
        with:
          manifests: |
            k8s/deployment.yaml
            k8s/service.yaml
          images: |
            ${{ secrets.DOCKER_REGISTRY }}/ai-service:${{ github.sha }}
          namespace: email-app
```

---

## 🎓 Advanced Topics & Best Practices

### **1. Multi-Model Strategy**

```python
from enum import Enum
from typing import Optional

class AIModel(Enum):
    GPT4O_MINI = "gpt-4o-mini"  # Fast, cheap
    GPT4O = "gpt-4o"            # Balanced
    GPT4_TURBO = "gpt-4-turbo"  # Most capable
    CLAUDE_HAIKU = "claude-3-haiku"  # Anthropic alternative
    CLAUDE_SONNET = "claude-3-sonnet"

class ModelRouter:
    """Intelligent model selection based on task"""

    @staticmethod
    def select_model(
        task_type: str,
        content_length: int,
        priority: str = "balanced",
        budget_remaining: float = None
    ) -> AIModel:
        """
        Select optimal model based on:
        - Task complexity
        - Content length
        - Cost constraints
        - Quality requirements
        """

        # Short, simple tasks → cheapest model
        if content_length < 500 and task_type in ["summary_short", "classification"]:
            return AIModel.GPT4O_MINI

        # Long content → model with large context
        if content_length > 10000:
            return AIModel.GPT4_TURBO

        # Budget constraints
        if budget_remaining and budget_remaining < 0.01:
            return AIModel.GPT4O_MINI

        # High priority, quality-critical
        if priority == "high" and task_type in ["legal_review", "complex_analysis"]:
            return AIModel.GPT4_TURBO

        # Default: balanced option
        return AIModel.GPT4O

class MultiModelService:
    """Support multiple AI providers"""

    def __init__(self):
        self.openai_client = OpenAI()
        self.anthropic_client = Anthropic()  # Fallback
        self.model_router = ModelRouter()

    async def generate(
        self,
        messages: list,
        task_type: str,
        content_length: int,
        **kwargs
    ):
        # Select best model
        model = self.model_router.select_model(
            task_type=task_type,
            content_length=content_length,
            priority=kwargs.get("priority", "balanced")
        )

        try:
            if "gpt" in model.value:
                return await self._call_openai(model, messages)
            elif "claude" in model.value:
                return await self._call_anthropic(model, messages)

        except Exception as e:
            logger.error(f"Model {model} failed: {e}")
            # Fallback to cheaper model
            return await self._call_openai(
                AIModel.GPT4O_MINI,
                messages
            )

    async def _call_openai(self, model: AIModel, messages: list):
        response = await self.openai_client.chat.completions.create(
            model=model.value,
            messages=messages
        )
        return response.choices[0].message.content

    async def _call_anthropic(self, model: AIModel, messages: list):
        # Convert to Anthropic format
        system_msg = next((m["content"] for m in messages if m["role"] == "system"), None)
        user_msgs = [m for m in messages if m["role"] == "user"]

        response = await self.anthropic_client.messages.create(
            model=model.value,
            system=system_msg,
            messages=user_msgs
        )
        return response.content[0].text
```

### **2. Streaming Responses**

```python
from fastapi.responses import StreamingResponse
import asyncio

class StreamingService:
    """Stream AI responses in real-time"""

    async def stream_summary(self, content: str):
        """Stream summary as it's generated"""
        async def generate():
            stream = await self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a summarizer"},
                    {"role": "user", "content": f"Summarize: {content}"}
                ],
                stream=True
            )

            async for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield f"data: {chunk.choices[0].delta.content}\n\n"

            yield "data: [DONE]\n\n"

        return StreamingResponse(
            generate(),
            media_type="text/event-stream"
        )

# Router endpoint
@router.post("/email/summarize/stream")
async def summarize_stream(request: SummarizeRequest):
    return await streaming_service.stream_summary(request.content)

# Frontend usage (JavaScript)
"""
const eventSource = new EventSource('/api/email/summarize/stream');
let summary = '';

eventSource.onmessage = (event) => {
    if (event.data === '[DONE]') {
        eventSource.close();
        return;
    }
    summary += event.data;
    updateUI(summary);
};
"""
```

### **3. Batch Processing**

```python
from typing import List
import asyncio

class BatchProcessor:
    """Process multiple items efficiently"""

    def __init__(self, batch_size: int = 10, max_concurrent: int = 5):
        self.batch_size = batch_size
        self.semaphore = asyncio.Semaphore(max_concurrent)

    async def process_batch(
        self,
        items: List[dict],
        process_fn: callable
    ) -> List[dict]:
        """Process items in parallel batches"""
        results = []

        for i in range(0, len(items), self.batch_size):
            batch = items[i:i + self.batch_size]

            # Process batch items concurrently
            async with self.semaphore:
                batch_results = await asyncio.gather(
                    *[process_fn(item) for item in batch],
                    return_exceptions=True
                )

            # Filter out exceptions
            for j, result in enumerate(batch_results):
                if isinstance(result, Exception):
                    logger.error(f"Failed to process item {i+j}: {result}")
                    results.append({"id": batch[j]["id"], "error": str(result)})
                else:
                    results.append(result)

        return results

# Usage
batch_processor = BatchProcessor(batch_size=10, max_concurrent=5)

@router.post("/email/bulk-summarize")
async def bulk_summarize(requests: List[SummarizeRequest]):
    """Summarize multiple emails efficiently"""

    async def summarize_one(req):
        return await email_service.summarize(req.email_id, req.content)

    results = await batch_processor.process_batch(
        [r.dict() for r in requests],
        summarize_one
    )

    return {"results": results}
```

---

## 📝 Documentation & Knowledge Transfer

### **1. API Documentation**

````python
from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

app = FastAPI(
    title="AI Service API",
    description="""
    # Email AI Service

    This service provides AI-powered features for email management:

    ## Features

    * **Email Summarization**: Generate concise summaries of long emails
    * **Semantic Search**: Find emails by meaning, not just keywords
    * **Smart Reply**: AI-assisted email composition
    * **Chat Assistant**: Interactive help with email management

    ## Authentication

    All endpoints require authentication via Bearer token:
    ```
    Authorization: Bearer <your-token>
    ```

    ## Rate Limiting

    * 100 requests per minute per user
    * Burst limit: 10 requests
    * Different operations have different costs

    ## Error Handling

    Standard HTTP status codes:
    * 200: Success
    * 400: Bad request (validation error)
    * 401: Unauthorized
    * 429: Rate limit exceeded
    * 500: Internal server error

    ## Support

    Contact: support@email-app.com
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )

    # Add security scheme
    openapi_schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT"
        }
    }

    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi
````

### **2. Code Documentation Standards**

````python
from typing import List, Optional, Dict
from pydantic import BaseModel, Field

class EmailSummarizeRequest(BaseModel):
    """
    Request model for email summarization.

    Attributes:
        email_id: Unique identifier for the email
        content: Full email content (HTML or plain text)
        length: Desired summary length (short/medium/long)
        focus_areas: Optional list of topics to emphasize
        language: Output language (default: 'en')

    Example:
        ```python
        request = EmailSummarizeRequest(
            email_id="abc123",
            content="Dear team, this is a long email...",
            length="short",
            focus_areas=["deadlines", "action items"]
        )
        ```
    """
    email_id: str = Field(..., description="Unique email identifier")
    content: str = Field(..., min_length=10, max_length=50000, description="Email content")
    length: str = Field(default="short", regex="^(short|medium|long)$")
    focus_areas: Optional[List[str]] = Field(default=None, description="Topics to emphasize")
    language: str = Field(default="en", description="Output language code")

    class Config:
        schema_extra = {
            "example": {
                "email_id": "email_12345",
                "content": "Dear John, I wanted to discuss the Q4 project timeline...",
                "length": "short",
                "focus_areas": ["timeline", "deliverables"],
                "language": "en"
            }
        }

class OpenAIService:
    """
    Service for interacting with OpenAI API.

    This service handles all communication with OpenAI's API, including:
    - Prompt construction and optimization
    - Token management and cost tracking
    - Error handling and retries
    - Response parsing and validation

    Attributes:
        client: OpenAI API client instance
        model: Default model to use (can be overridden)
        max_retries: Maximum number of retry attempts
        timeout: Request timeout in seconds

    Example:
        ```python
        service = OpenAIService()
        summary = await service.summarize_email(
            content="Long email content...",
            style="short"
        )
        ```
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gpt-4o-mini",
        max_retries: int = 3,
        timeout: int = 30
    ):
        """
        Initialize OpenAI service.

        Args:
            api_key: OpenAI API key (uses env var if not provided)
            model: Model to use for completions
            max_retries: Number of retry attempts on failure
            timeout: Request timeout in seconds

        Raises:
            ValueError: If API key is not provided and not in environment
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OpenAI API key is required")

        self.client = OpenAI(api_key=self.api_key, timeout=timeout)
        self.model = model
        self.max_retries = max_retries

    async def summarize_email(
        self,
        content: str,
        style: str = "short",
        focus_areas: Optional[List[str]] = None
    ) -> Dict[str, any]:
        """
        Generate email summary using OpenAI.

        This method constructs an optimized prompt, calls the OpenAI API,
        and parses the response into a structured format.

        Args:
            content: Email content to summarize
            style: Summary style ('short', 'medium', 'long')
            focus_areas: Optional topics to emphasize in summary

        Returns:
            Dictionary containing:
                - summary (str): Generated summary
                - key_points (List[str]): Bullet points
                - sentiment (str): Detected sentiment
                - word_count_reduction (int): Reduction percentage

        Raises:
            OpenAIError: If API call fails after retries
            ValueError: If content is empty or too long

        Example:
            ```python
            result = await service.summarize_email(
                content="Long email...",
                style="short",
                focus_areas=["deadlines"]
            )
            print(result["summary"])
            # "Project deadline moved to Q4..."
            ```
        """
        # Implementation
        pass
````

---

## 📝 Conclusion

AI Service là thành phần quan trọng mang lại trí tuệ cho ứng dụng email. Việc tách biệt thành microservice riêng không chỉ tốt cho architecture mà còn giúp:

- ✅ **Scalability**: Dễ scale khi cần
- ✅ **Maintainability**: Code sạch, dễ maintain
- ✅ **Security**: Bảo vệ API keys tốt
- ✅ **Cost-Effective**: Optimize OpenAI usage
- ✅ **Flexibility**: Dễ thêm features mới
- ✅ **Performance**: Fast response với caching
- ✅ **Reliability**: Retry logic, circuit breaker
- ✅ **Observability**: Comprehensive monitoring
- ✅ **Testability**: Well-tested với high coverage
- ✅ **Production-Ready**: Docker, K8s, CI/CD

Document này cung cấp foundation vững chắc cho việc phát triển, deploy, và maintain AI Service trong môi trường production!
