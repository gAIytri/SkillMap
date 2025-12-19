# SkillMap Version 2 - Complete Architectural Roadmap

**Date**: December 4, 2025
**Branch**: version2
**Status**: Planning Phase

---

## 🎯 VISION OVERVIEW

Transform SkillMap from a traditional resume tailoring tool into a **conversational AI-powered resume optimization platform** with:
- Real-time inline editing (no separate preview)
- Conversational chatbot-style tailoring with live match scores
- 10x faster performance through Azure optimization
- Professional-grade backend architecture
- Flexible database switching (SQLite dev → PostgreSQL prod)

---

## 📊 CURRENT STATE ANALYSIS

### Performance Bottlenecks Identified:
1. **Cold Start**: 8-12 seconds (heavy LangChain imports)
2. **Tailoring**: 15-25 seconds (LLM + PDF generation)
3. **PDF Generation**: 5-8 seconds (LibreOffice conversion)
4. **Monolithic Code**: projects.py (1,578 lines)
5. **No Database Indexes**: Slow queries on large datasets
6. **Synchronous I/O**: Blocking operations everywhere

### Dependencies Issues:
- 5 redundant PDF libraries (PyMuPDF, pypdf, PyPDF2, pdfplumber, pdf2image)
- Unused packages (docxcompose, docxtpl, PyLaTeX, pytesseract)
- Heavy LangChain stack (~50MB)

---

## 🏗️ ARCHITECTURE CHANGES

### 1. INLINE DOCX EDITOR (Replace PDF Preview)

#### Current Flow:
```
Edit JSON → Save → Generate DOCX → Convert to PDF → Display PDF → Repeat
```
**Issues**:
- 5-8 second lag per edit
- No real-time feedback
- PDF not editable
- Need separate "Extracted Data" panel

#### New Flow:
```
Edit Document Inline → Auto-save → Background PDF generation → Done
```

#### Technology Stack Options:

**Option A: OnlyOffice Document Server (RECOMMENDED)**
- **Pros**:
  - Full-featured DOCX editor in browser
  - Real-time collaboration ready
  - API for server-side manipulation
  - Self-hosted (control over data)
  - React SDK available
- **Cons**:
  - Requires separate Docker container (~500MB)
  - License required for >20 connections (Community Edition free)
- **Cost**: Free (Community Edition)
- **Performance**: Excellent (lazy loading, WebSocket)

**Option B: CKEditor with DOCX Plugin**
- **Pros**:
  - Lightweight (~1MB)
  - No server required
  - Excellent React integration
- **Cons**:
  - DOCX export limited (styles may not match)
  - Not true DOCX editing
- **Cost**: $99-299/month for premium plugins

**Option C: Google Docs API**
- **Pros**:
  - Zero maintenance
  - Excellent editor experience
- **Cons**:
  - Requires Google account linking
  - Data privacy concerns
  - API quota limits
- **Cost**: Free (with limits)

**RECOMMENDATION: OnlyOffice Community Edition**

#### Implementation Architecture:

```
┌─────────────────────────────────────────────────────┐
│                 Frontend (React)                     │
│                                                      │
│  ┌────────────────────────────────────────────┐   │
│  │   OnlyOffice Document Editor Component     │   │
│  │   - Loads DOCX from backend URL            │   │
│  │   - Edits inline                           │   │
│  │   - Auto-saves via callback                │   │
│  └────────────────────────────────────────────┘   │
│                       ↓ ↑                           │
│                  WebSocket / API                    │
│                       ↓ ↑                           │
└───────────────────────┼─┼───────────────────────────┘
                        ↓ ↑
┌───────────────────────┼─┼───────────────────────────┐
│                 OnlyOffice Server                    │
│              (Docker Container)                      │
│                                                      │
│  - Document editing engine                          │
│  - Format conversion (DOCX ↔ HTML)                  │
│  - Real-time collaboration                          │
│  - Callback API for saves                           │
└───────────────────────┼─┼───────────────────────────┘
                        ↓ ↑
┌───────────────────────┼─┼───────────────────────────┐
│              SkillMap Backend (FastAPI)             │
│                                                      │
│  POST /api/projects/{id}/document                   │
│    → Returns signed URL for OnlyOffice              │
│                                                      │
│  POST /api/onlyoffice/callback                      │
│    → Receives saves from OnlyOffice                 │
│    → Stores DOCX bytes                              │
│    → Triggers background PDF generation             │
│    → Updates resume_json from DOCX                  │
└─────────────────────────────────────────────────────┘
```

#### Backend Changes Required:

**New Files**:
```python
# backend/routers/onlyoffice.py
@router.post("/callback")
async def onlyoffice_callback(request: Request):
    """Receives document saves from OnlyOffice"""
    # Extract DOCX bytes
    # Parse DOCX → JSON (reverse of generation)
    # Update project.resume_json
    # Trigger background PDF generation
    pass

@router.get("/config/{project_id}")
async def get_onlyoffice_config(project_id: int):
    """Returns OnlyOffice configuration"""
    return {
        "documentType": "word",
        "document": {
            "fileType": "docx",
            "key": f"project_{project_id}_{timestamp}",
            "title": project.project_name,
            "url": f"{BACKEND_URL}/api/projects/{project_id}/docx?token={signed_token}"
        },
        "editorConfig": {
            "callbackUrl": f"{BACKEND_URL}/api/onlyoffice/callback",
            "mode": "edit",
            "user": {
                "id": user.id,
                "name": user.full_name
            }
        }
    }
```

**New Service**:
```python
# backend/services/docx_parser_service.py
async def parse_docx_to_json(docx_bytes: bytes) -> dict:
    """
    Reverse of docx_generation_service.py
    Extracts JSON structure from DOCX
    """
    # Use python-docx to parse sections
    # Extract personal info, summary, experience, etc.
    # Return structured JSON matching ResumeData schema
    pass
```

#### Frontend Changes:

**Remove**:
- `DocumentViewer.jsx` (PDF viewer)
- `ExtractedDataPanel.jsx` (JSON editor)
- PDF download logic (keep DOCX download)

**New Component**:
```jsx
// frontend/src/components/project-editor/OnlyOfficeEditor.jsx
import { DocumentEditor } from "@onlyoffice/document-editor-react";

const OnlyOfficeEditor = ({ projectId }) => {
  const [config, setConfig] = useState(null);

  useEffect(() => {
    // Fetch OnlyOffice config from backend
    projectService.getOnlyOfficeConfig(projectId).then(setConfig);
  }, [projectId]);

  const onDocumentReady = () => {
    console.log("Document loaded");
  };

  const onError = (event) => {
    console.error("Editor error:", event);
  };

  return (
    <Box sx={{ height: "100vh", width: "100%" }}>
      {config && (
        <DocumentEditor
          id="onlyoffice-editor"
          documentServerUrl="http://localhost:8080" // OnlyOffice server
          config={config}
          events_onDocumentReady={onDocumentReady}
          events_onError={onError}
        />
      )}
    </Box>
  );
};
```

**Simplified Layout**:
```
┌─────────────────────────────────────────────────┐
│  Navbar (Credits, Profile)                     │
├──────────┬──────────────────────────────────────┤
│          │                                      │
│  Action  │                                      │
│  Sidebar │     OnlyOffice Document Editor      │
│          │     (Full-width, editable)          │
│  - Back  │                                      │
│  - Tailor│                                      │
│  - DL    │                                      │
│          │                                      │
└──────────┴──────────────────────────────────────┘
```

#### Benefits:
- ✅ **10x faster**: No PDF regeneration delay
- ✅ **Real-time editing**: See changes instantly
- ✅ **Simpler UI**: Remove extracted data panel
- ✅ **Better UX**: Familiar Word-like interface
- ✅ **Scalable**: Ready for real-time collaboration

---

### 2. CONVERSATIONAL CHATBOT TAILORING SYSTEM

#### Current Flow:
```
1. Click "Tailor Resume"
2. Enter Job Description in drawer
3. Click "Start Tailoring"
4. See progress overlay with tool results
5. Wait for completion (15-25 seconds)
6. Resume updated, overlay closes
```

#### New Conversational Flow:

```
USER: "Here's a job description: [JD]"

BOT: "📝 Analyzing your job description..."
     ⏱️ 2 seconds

BOT: "✅ I found this is a Senior Software Engineer role focusing on:
     • Backend Development (Python, FastAPI)
     • Cloud Infrastructure (AWS, Docker)
     • Database Design (PostgreSQL)

     Let me match your resume against these requirements..."
     ⏱️ 3 seconds

BOT: "📊 Match Score: 68/100

     Your resume is good, but here's what we need to improve:

     🔴 Weak Areas:
     • Missing AWS/Docker keywords
     • Projects don't highlight backend scale
     • Skills section buried

     🟡 Medium Fit:
     • Work experience relevant but needs better wording
     • Education matches

     🟢 Strong Match:
     • Python & FastAPI experience clear
     • Database projects exist

     Shall I proceed with tailoring? I'll make these changes:
     1. Reorder sections (Skills → top)
     2. Enhance project descriptions with cloud/scale keywords
     3. Rewrite professional summary for backend focus
     4. Update work experience bullets"

USER: "Yes, go ahead"

BOT: "🚀 Starting optimization..."

     [Progress indicators appear on ACTUAL resume sections]

     "✏️ Updating Professional Summary..."
     → Section highlights in editor, text changes in real-time
     ⏱️ 3 seconds

     "✏️ Enhancing Work Experience..."
     → Experience section highlights, bullets update
     ⏱️ 4 seconds

     "✏️ Optimizing Projects..."
     → Projects section highlights, descriptions expand
     ⏱️ 3 seconds

     "🔄 Reordering sections..."
     → Sections animate to new positions
     ⏱️ 1 second

BOT: "✅ Done! Your resume is now optimized.

     📈 New Match Score: 89/100 (+21 points)

     Changes made:
     • Professional summary rewritten for backend focus
     • Added AWS, Docker, K8s keywords in 3 places
     • Projects now emphasize scale (1M users, 99.9% uptime)
     • Skills section moved to top
     • 12 bullets enhanced with metrics

     💡 Suggestions for even better results:
     • Add a "Cloud Architecture" section
     • Include AWS certifications if you have them
     • Mention specific database optimization techniques

     Would you like me to generate a cover letter for this role?"
```

#### Technical Architecture:

**New Backend Components**:

```python
# backend/services/conversational_agent_service.py
class ConversationalTailoringAgent:
    """
    Multi-step conversational agent for resume tailoring
    """

    async def analyze_job_description(self, jd: str, resume_json: dict):
        """Step 1: Analyze JD and calculate initial match score"""
        # Extract requirements
        # Compare with resume
        # Return match score + weak areas
        pass

    async def propose_changes(self, analysis: dict):
        """Step 2: Propose specific changes"""
        # Generate change plan
        # Explain why each change matters
        # Return structured change list
        pass

    async def apply_change_streaming(self, change: dict, project_id: int):
        """Step 3: Apply ONE change and stream result"""
        # Update specific section
        # Yield SSE events with highlighted section
        # Return updated JSON
        pass

    async def calculate_new_score(self, resume_json: dict, jd: str):
        """Step 4: Calculate post-tailoring match score"""
        pass

    async def suggest_improvements(self, resume_json: dict, jd: str):
        """Step 5: Suggest additional improvements"""
        pass
```

**New API Endpoints**:

```python
# backend/routers/chat.py
@router.post("/projects/{id}/chat")
async def chat_with_project(project_id: int, message: str):
    """Conversational interface for tailoring"""
    # Route to appropriate handler based on message
    # Return structured response for chat UI
    pass

@router.post("/projects/{id}/analyze-match")
async def analyze_match(project_id: int, jd: str):
    """Returns match score + analysis"""
    return {
        "match_score": 68,
        "weak_areas": [...],
        "medium_areas": [...],
        "strong_areas": [...],
        "recommended_changes": [...]
    }

@router.post("/projects/{id}/apply-changes-streaming")
async def apply_changes_streaming(project_id: int):
    """SSE stream that applies changes one by one"""
    async def event_generator():
        for change in changes:
            yield {"type": "change_start", "section": change.section}

            # Apply change to document
            updated_json = await apply_change(change)

            yield {"type": "change_complete", "section": change.section, "data": updated_json}

        yield {"type": "all_complete", "new_score": 89}

    return StreamingResponse(event_generator(), media_type="text/event-stream")
```

**Frontend Changes**:

```jsx
// frontend/src/components/project-editor/ChatbotPanel.jsx
const ChatbotPanel = ({ projectId, onSectionHighlight }) => {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [isProcessing, setIsProcessing] = useState(false);

  const handleSendMessage = async () => {
    const userMessage = { role: "user", content: input };
    setMessages([...messages, userMessage]);

    // Detect if message contains JD
    if (input.length > 200) {
      // Likely a job description
      setIsProcessing(true);

      // Step 1: Analyze match
      const analysis = await chatService.analyzeMatch(projectId, input);
      setMessages(prev => [...prev, {
        role: "bot",
        type: "analysis",
        data: analysis
      }]);

      setIsProcessing(false);
    }
  };

  const handleApplyChanges = async () => {
    setIsProcessing(true);

    // Stream changes with SSE
    const eventSource = chatService.applyChangesStreaming(projectId);

    eventSource.onmessage = (event) => {
      const data = JSON.parse(event.data);

      if (data.type === "change_start") {
        // Highlight section in editor
        onSectionHighlight(data.section);

        // Add bot message
        setMessages(prev => [...prev, {
          role: "bot",
          content: `✏️ Updating ${data.section}...`
        }]);
      }

      if (data.type === "change_complete") {
        // Update editor content (real-time via OnlyOffice)
        // Show completion message
        setMessages(prev => [...prev, {
          role: "bot",
          content: `✅ ${data.section} updated`
        }]);
      }

      if (data.type === "all_complete") {
        // Show final score
        setMessages(prev => [...prev, {
          role: "bot",
          type: "completion",
          data: {
            new_score: data.new_score,
            changes_made: data.changes
          }
        }]);
        setIsProcessing(false);
      }
    };
  };

  return (
    <Box sx={{ display: "flex", flexDirection: "column", height: "100%" }}>
      {/* Chat messages */}
      <Box sx={{ flex: 1, overflowY: "auto", p: 2 }}>
        {messages.map((msg, idx) => (
          <ChatMessage key={idx} message={msg} />
        ))}
      </Box>

      {/* Input */}
      <Box sx={{ p: 2, borderTop: 1 }}>
        <TextField
          fullWidth
          multiline
          rows={3}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Paste job description or ask a question..."
          disabled={isProcessing}
        />
        <Button onClick={handleSendMessage} disabled={isProcessing}>
          Send
        </Button>
      </Box>
    </Box>
  );
};
```

**New Layout with Chat**:
```
┌─────────────────────────────────────────────────┐
│  Navbar (Credits, Profile)                     │
├──────────┬─────────────────────┬────────────────┤
│          │                     │                │
│  Action  │   OnlyOffice        │   Chatbot      │
│  Sidebar │   Document Editor   │   Panel        │
│          │   (Editable)        │                │
│  - Back  │                     │  [Messages]    │
│  - Chat  │   [Highlighted      │                │
│  - DL    │    sections]        │  [User: JD]    │
│          │                     │  [Bot: Score]  │
│          │                     │  [Apply?]      │
│          │                     │                │
└──────────┴─────────────────────┴────────────────┘
```

#### Benefits:
- ✅ **Transparent**: User sees WHY changes are made
- ✅ **Interactive**: Can approve/reject changes
- ✅ **Educational**: Explains match scoring
- ✅ **Real-time**: See changes as they happen
- ✅ **Engaging**: Conversation > progress bar

---

### 3. AZURE MIGRATION FOR 10X PERFORMANCE

#### Why Azure Over Current Setup?

**Current Stack**:
- Backend: Google Cloud Run (us-central1)
- Database: Neon PostgreSQL (serverless, us-east-1)
- Frontend: Vercel (global CDN)

**Issues**:
1. **Cross-region latency**: Backend in us-central1, DB in us-east-1 (~40-60ms)
2. **Cold starts**: Cloud Run scales to zero (8-12 second cold starts)
3. **Limited compute**: 1GB RAM, 1 vCPU (slow for PDF generation)
4. **No caching layer**: No Redis/Memcached

#### Azure Architecture (Using $1000 Credits):

```
┌─────────────────────────────────────────────────────────┐
│                    Azure Front Door                      │
│            (Global CDN + WAF + Load Balancer)           │
│                  - Edge caching                          │
│                  - DDoS protection                       │
└───────────────────────┬─────────────────────────────────┘
                        ↓
┌───────────────────────┼─────────────────────────────────┐
│              Azure App Service (Premium P1v3)           │
│                                                          │
│  - Always-on (no cold starts)                           │
│  - 2 vCPU, 8GB RAM                                      │
│  - Auto-scale: 2-5 instances                            │
│  - Region: East US (same as DB)                         │
│                                                          │
│  FastAPI Backend                                         │
│  - LibreOffice (PDF generation)                         │
│  - OnlyOffice integration                               │
│  - LangChain agents                                     │
└───────────────────────┬─────────────────────────────────┘
                        ↓
        ┌───────────────┴───────────────┐
        ↓                               ↓
┌───────────────────┐         ┌──────────────────┐
│ Azure Cache Redis │         │ Azure PostgreSQL │
│ (Basic, 1GB)      │         │ Flexible Server  │
│                   │         │ (B1ms, 2 vCPU)   │
│ - Session cache   │         │ - Same region    │
│ - Project cache   │         │ - Geo-redundant  │
│ - LLM responses   │         │ - Auto-backup    │
└───────────────────┘         └──────────────────┘
                                       ↓
                              ┌──────────────────┐
                              │ Azure Blob       │
                              │ Storage          │
                              │                  │
                              │ - DOCX files     │
                              │ - PDF files      │
                              │ - Hot tier       │
                              └──────────────────┘
```

#### Cost Breakdown (Monthly):

| Service | SKU | Cost | Purpose |
|---------|-----|------|---------|
| **App Service** | P1v3 (2 vCPU, 8GB) | ~$100 | Backend hosting |
| **PostgreSQL** | B1ms (2 vCPU, 4GB) | ~$50 | Database |
| **Redis Cache** | Basic (1GB) | ~$15 | Caching layer |
| **Blob Storage** | Hot tier (100GB) | ~$2 | File storage |
| **Front Door** | Standard tier | ~$35 | CDN + WAF |
| **Bandwidth** | 500GB egress | ~$40 | Data transfer |
| **Total** | | **~$242/month** | |

**With $1000 credits**: ~4 months of usage

#### Performance Improvements:

| Metric | Current | Azure | Improvement |
|--------|---------|-------|-------------|
| **Cold Start** | 8-12s | 0s (always-on) | ♾️ |
| **DB Query** | 50-80ms | 5-10ms (same region) | **8x faster** |
| **PDF Generation** | 5-8s | 2-3s (faster CPU) | **2.5x faster** |
| **Tailoring** | 15-25s | 8-12s (cache + CPU) | **2x faster** |
| **API Response** | 200-500ms | 50-100ms (Redis cache) | **4x faster** |

#### Azure-Specific Optimizations:

**1. Redis Caching Strategy**:
```python
# backend/services/cache_service.py
import redis
from functools import wraps

redis_client = redis.Redis(
    host=settings.REDIS_HOST,
    port=6379,
    password=settings.REDIS_PASSWORD,
    decode_responses=True
)

def cache_resume_json(ttl=3600):
    """Cache resume JSON for 1 hour"""
    def decorator(func):
        @wraps(func)
        async def wrapper(project_id: int, *args, **kwargs):
            cache_key = f"resume_json:{project_id}"

            # Try cache first
            cached = redis_client.get(cache_key)
            if cached:
                return json.loads(cached)

            # Cache miss - compute and store
            result = await func(project_id, *args, **kwargs)
            redis_client.setex(cache_key, ttl, json.dumps(result))
            return result
        return wrapper
    return decorator

@cache_resume_json(ttl=3600)
async def get_project_resume_json(project_id: int):
    # Expensive DB query
    pass
```

**2. Blob Storage for Files**:
```python
# backend/services/azure_storage_service.py
from azure.storage.blob import BlobServiceClient

blob_service = BlobServiceClient.from_connection_string(
    settings.AZURE_STORAGE_CONNECTION_STRING
)

async def store_docx(project_id: int, docx_bytes: bytes):
    """Store DOCX in Azure Blob Storage"""
    container = blob_service.get_container_client("resumes")
    blob = container.get_blob_client(f"{project_id}/resume.docx")
    blob.upload_blob(docx_bytes, overwrite=True)
    return blob.url

async def get_docx(project_id: int) -> bytes:
    """Retrieve DOCX from Blob Storage"""
    container = blob_service.get_container_client("resumes")
    blob = container.get_blob_client(f"{project_id}/resume.docx")
    return blob.download_blob().readall()
```

**3. Auto-scaling Configuration**:
```bash
# Scale based on CPU and memory
az appservice plan update \
  --name skillmap-plan \
  --resource-group skillmap-rg \
  --sku P1v3 \
  --number-of-workers 2

az webapp config set \
  --name skillmap-backend \
  --resource-group skillmap-rg \
  --always-on true \
  --auto-heal-enabled true
```

**4. Application Insights for Monitoring**:
```python
# backend/main.py
from opencensus.ext.azure.log_exporter import AzureLogHandler
from opencensus.ext.azure.trace_exporter import AzureExporter
from opencensus.trace.samplers import ProbabilitySampler
from opencensus.trace.tracer import Tracer

# Add telemetry
tracer = Tracer(
    exporter=AzureExporter(connection_string=settings.APPINSIGHTS_CONNECTION_STRING),
    sampler=ProbabilitySampler(1.0),
)

# Track every API call
@app.middleware("http")
async def add_telemetry(request: Request, call_next):
    with tracer.span(name=f"{request.method} {request.url.path}"):
        response = await call_next(request)
    return response
```

#### Migration Steps:

1. **Setup Azure Resources** (~30 minutes):
   ```bash
   # Create resource group
   az group create --name skillmap-rg --location eastus

   # Create App Service plan
   az appservice plan create \
     --name skillmap-plan \
     --resource-group skillmap-rg \
     --sku P1v3 \
     --is-linux

   # Create web app
   az webapp create \
     --name skillmap-backend \
     --resource-group skillmap-rg \
     --plan skillmap-plan \
     --runtime "PYTHON:3.12"

   # Create PostgreSQL
   az postgres flexible-server create \
     --name skillmap-db \
     --resource-group skillmap-rg \
     --location eastus \
     --sku-name Standard_B1ms \
     --version 14

   # Create Redis cache
   az redis create \
     --name skillmap-cache \
     --resource-group skillmap-rg \
     --location eastus \
     --sku Basic \
     --vm-size C1

   # Create storage account
   az storage account create \
     --name skillmapstorage \
     --resource-group skillmap-rg \
     --location eastus \
     --sku Standard_LRS
   ```

2. **Deploy Backend** (~15 minutes):
   ```bash
   cd backend

   # Deploy via local Git
   az webapp deployment source config-local-git \
     --name skillmap-backend \
     --resource-group skillmap-rg

   git remote add azure <GIT_URL>
   git push azure version2:master
   ```

3. **Migrate Database** (~10 minutes):
   ```bash
   # Dump Neon database
   pg_dump $NEON_DATABASE_URL > dump.sql

   # Import to Azure PostgreSQL
   psql $AZURE_DATABASE_URL < dump.sql
   ```

4. **Update Frontend** (~5 minutes):
   ```bash
   # Update Vercel env var
   VITE_API_URL=https://skillmap-backend.azurewebsites.net
   ```

**Total Migration Time**: ~1 hour

#### Benefits Summary:
- ✅ **Zero cold starts**: Always-on instances
- ✅ **8x faster DB queries**: Same region
- ✅ **2.5x faster PDF generation**: Better CPU
- ✅ **4x faster API**: Redis caching
- ✅ **Better monitoring**: Application Insights
- ✅ **Auto-scaling**: Handle traffic spikes
- ✅ **Geo-redundancy**: Automatic backups

---

### 4. DATABASE ABSTRACTION LAYER

#### Current Problem:
- Hardcoded SQLAlchemy sessions
- Direct `db.query()` calls everywhere
- Can't easily switch between SQLite (dev) and PostgreSQL (prod)
- No unified query interface

#### Solution: Repository Pattern + Factory

**Architecture**:
```
┌──────────────────────────────────────────────┐
│         Application Layer (Routers)          │
│                                              │
│  - auth.py                                   │
│  - projects.py                               │
│  - credits.py                                │
└────────────────────┬─────────────────────────┘
                     ↓
┌────────────────────┴─────────────────────────┐
│        Service Layer (Business Logic)        │
│                                              │
│  - project_service.py                        │
│  - credit_service.py                         │
│  - user_service.py                           │
└────────────────────┬─────────────────────────┘
                     ↓
┌────────────────────┴─────────────────────────┐
│      Repository Layer (Data Access)          │
│                                              │
│  - user_repository.py                        │
│  - project_repository.py                     │
│  - transaction_repository.py                 │
│                                              │
│  (Abstract interface - DB agnostic)          │
└────────────────────┬─────────────────────────┘
                     ↓
        ┌────────────┴─────────────┐
        ↓                          ↓
┌───────────────────┐    ┌──────────────────────┐
│ SQLAlchemy Impl   │    │  Direct SQL Impl     │
│ (PostgreSQL)      │    │  (SQLite)            │
│                   │    │                      │
│ - Uses ORM        │    │ - Uses raw SQL       │
│ - For production  │    │ - For dev/testing    │
└───────────────────┘    └──────────────────────┘
```

#### Implementation:

**Step 1: Abstract Repository Base**:
```python
# backend/repositories/base_repository.py
from abc import ABC, abstractmethod
from typing import Generic, TypeVar, Optional, List

T = TypeVar('T')

class BaseRepository(ABC, Generic[T]):
    """Abstract base repository - DB agnostic"""

    @abstractmethod
    async def get_by_id(self, id: int) -> Optional[T]:
        """Get entity by ID"""
        pass

    @abstractmethod
    async def get_all(self, skip: int = 0, limit: int = 100) -> List[T]:
        """Get all entities with pagination"""
        pass

    @abstractmethod
    async def create(self, entity: T) -> T:
        """Create new entity"""
        pass

    @abstractmethod
    async def update(self, id: int, updates: dict) -> T:
        """Update entity"""
        pass

    @abstractmethod
    async def delete(self, id: int) -> bool:
        """Delete entity"""
        pass

    @abstractmethod
    async def filter_by(self, **filters) -> List[T]:
        """Filter entities by criteria"""
        pass
```

**Step 2: Concrete Implementations**:

```python
# backend/repositories/sqlalchemy/user_repository.py
from repositories.base_repository import BaseRepository
from models.user import User
from sqlalchemy.orm import Session

class SQLAlchemyUserRepository(BaseRepository[User]):
    """SQLAlchemy implementation (PostgreSQL/SQLite)"""

    def __init__(self, db: Session):
        self.db = db

    async def get_by_id(self, id: int) -> Optional[User]:
        return self.db.query(User).filter(User.id == id).first()

    async def get_by_email(self, email: str) -> Optional[User]:
        return self.db.query(User).filter(User.email == email).first()

    async def create(self, user_data: dict) -> User:
        user = User(**user_data)
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    async def update(self, id: int, updates: dict) -> User:
        user = await self.get_by_id(id)
        for key, value in updates.items():
            setattr(user, key, value)
        self.db.commit()
        self.db.refresh(user)
        return user

    # ... other methods
```

```python
# backend/repositories/sqlite/user_repository.py
import sqlite3
from repositories.base_repository import BaseRepository
from models.user import User

class SQLiteUserRepository(BaseRepository[User]):
    """Direct SQLite implementation (for dev/testing)"""

    def __init__(self, db_path: str):
        self.db_path = db_path

    def _get_connection(self):
        return sqlite3.connect(self.db_path)

    async def get_by_id(self, id: int) -> Optional[User]:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id = ?", (id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return User(**dict(zip([col[0] for col in cursor.description], row)))
        return None

    async def get_by_email(self, email: str) -> Optional[User]:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return User(**dict(zip([col[0] for col in cursor.description], row)))
        return None

    # ... other methods
```

**Step 3: Repository Factory**:

```python
# backend/repositories/factory.py
from config.settings import settings
from repositories.base_repository import BaseRepository
from repositories.sqlalchemy.user_repository import SQLAlchemyUserRepository
from repositories.sqlite.user_repository import SQLiteUserRepository
# ... import other repositories

class RepositoryFactory:
    """Creates repositories based on database type"""

    @staticmethod
    def get_user_repository(db=None) -> BaseRepository:
        if settings.DATABASE_TYPE == "sqlite":
            return SQLiteUserRepository(settings.SQLITE_DB_PATH)
        elif settings.DATABASE_TYPE == "postgresql":
            if db is None:
                raise ValueError("Database session required for PostgreSQL")
            return SQLAlchemyUserRepository(db)
        else:
            raise ValueError(f"Unsupported database type: {settings.DATABASE_TYPE}")

    @staticmethod
    def get_project_repository(db=None) -> BaseRepository:
        # Similar logic for projects
        pass

    @staticmethod
    def get_transaction_repository(db=None) -> BaseRepository:
        # Similar logic for transactions
        pass
```

**Step 4: Environment Configuration**:

```python
# backend/config/settings.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Database configuration
    DATABASE_TYPE: str = "sqlite"  # or "postgresql"

    # SQLite config (development)
    SQLITE_DB_PATH: str = "./skillmap.db"

    # PostgreSQL config (production)
    DATABASE_URL: str = None

    # Auto-detect based on DATABASE_URL
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if self.DATABASE_URL and self.DATABASE_URL.startswith("postgresql"):
            self.DATABASE_TYPE = "postgresql"
        else:
            self.DATABASE_TYPE = "sqlite"

    class Config:
        env_file = ".env"
```

**Step 5: Usage in Routers**:

```python
# backend/routers/users.py
from repositories.factory import RepositoryFactory
from fastapi import Depends
from config.database import get_db

@router.get("/me")
async def get_current_user(
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    # Factory automatically picks correct implementation
    user_repo = RepositoryFactory.get_user_repository(db)
    user = await user_repo.get_by_id(user_id)
    return user

@router.put("/me")
async def update_profile(
    updates: UserUpdate,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    user_repo = RepositoryFactory.get_user_repository(db)
    updated_user = await user_repo.update(user_id, updates.dict(exclude_unset=True))
    return updated_user
```

**Step 6: Easy Database Switching**:

```bash
# Development (local SQLite)
DATABASE_TYPE=sqlite
SQLITE_DB_PATH=./skillmap.db

# Production (Azure PostgreSQL)
DATABASE_TYPE=postgresql
DATABASE_URL=postgresql://user:pass@skillmap-db.postgres.database.azure.com/skillmap
```

#### Migration Script:

```python
# backend/scripts/migrate_db.py
"""
Migrate data from SQLite to PostgreSQL (or vice versa)
"""
from repositories.factory import RepositoryFactory
from config.settings import settings

async def migrate_sqlite_to_postgresql(
    sqlite_path: str,
    postgres_url: str
):
    """Copy all data from SQLite to PostgreSQL"""

    # Source (SQLite)
    settings.DATABASE_TYPE = "sqlite"
    settings.SQLITE_DB_PATH = sqlite_path
    source_user_repo = RepositoryFactory.get_user_repository()
    source_project_repo = RepositoryFactory.get_project_repository()

    # Destination (PostgreSQL)
    settings.DATABASE_TYPE = "postgresql"
    settings.DATABASE_URL = postgres_url
    dest_user_repo = RepositoryFactory.get_user_repository(db_session)
    dest_project_repo = RepositoryFactory.get_project_repository(db_session)

    # Migrate users
    users = await source_user_repo.get_all()
    for user in users:
        await dest_user_repo.create(user.__dict__)

    # Migrate projects
    projects = await source_project_repo.get_all()
    for project in projects:
        await dest_project_repo.create(project.__dict__)

    print(f"Migrated {len(users)} users and {len(projects)} projects")

if __name__ == "__main__":
    import asyncio
    asyncio.run(migrate_sqlite_to_postgresql(
        sqlite_path="./skillmap.db",
        postgres_url="postgresql://user:pass@localhost/skillmap"
    ))
```

#### Benefits:
- ✅ **Easy switching**: Change one env var
- ✅ **Testable**: Use SQLite for fast tests
- ✅ **Clean separation**: Business logic doesn't know about DB
- ✅ **Migration support**: Built-in data transfer
- ✅ **Multiple DB support**: Can add MongoDB, etc.

---

### 5. BACKEND OPTIMIZATION & CLEANUP

#### Refactoring Plan:

**Phase 1: Remove Unused Dependencies**

```bash
# Remove from requirements.txt
docxcompose==1.4.0          # Not used
docxtpl==0.16.7             # Not used
PyLaTeX==1.4.2              # Rarely used (LaTeX endpoint)
pypandoc==1.12              # Only for LaTeX
reportlab==4.0.9            # Not found in code
pypdf==6.3.0                # Redundant (have PyMuPDF)
PyPDF2==3.0.1               # Redundant
pdfplumber==0.11.8          # Redundant
pdf2image==1.17.0           # Used for OCR only
pytesseract==0.3.10         # OCR (can keep if needed)
```

**Keep only**:
```
# PDF processing
PyMuPDF==1.24.0
PyMuPDFb==1.24.0

# DOCX processing
python-docx==1.1.0
docx2txt==0.8

# Optional: OCR (if needed)
pdf2image==1.17.0
pytesseract==0.3.10
```

**Savings**: ~15MB package size, ~2-3s cold start improvement

---

**Phase 2: Split Monolithic Files**

**2.1. Refactor `routers/projects.py` (1,578 lines → 4 files)**:

```python
# backend/routers/projects.py (NEW - 300 lines)
"""
Project CRUD endpoints only
"""
from services.project_service import ProjectService

@router.get("/", response_model=List[ProjectResponse])
async def get_all_projects(
    skip: int = 0,
    limit: int = 50,
    user: User = Depends(get_current_verified_user),
    project_service: ProjectService = Depends()
):
    return await project_service.list_projects(user.id, skip, limit)

@router.post("/", response_model=ProjectResponse)
async def create_project(
    project: ProjectCreate,
    user: User = Depends(get_current_verified_user),
    project_service: ProjectService = Depends()
):
    return await project_service.create(user.id, project)

# ... other CRUD endpoints
```

```python
# backend/services/project_service.py (NEW - 400 lines)
"""
Business logic for project operations
"""
from repositories.factory import RepositoryFactory

class ProjectService:
    def __init__(self, db: Session):
        self.db = db
        self.project_repo = RepositoryFactory.get_project_repository(db)
        self.user_repo = RepositoryFactory.get_user_repository(db)

    async def list_projects(self, user_id: int, skip: int, limit: int):
        """Get user's projects with pagination"""
        return await self.project_repo.filter_by(
            user_id=user_id,
            skip=skip,
            limit=limit,
            order_by="updated_at DESC"
        )

    async def create(self, user_id: int, project_data: dict):
        """Create new project"""
        # Check if base resume exists
        user = await self.user_repo.get_by_id(user_id)
        if not user.base_resume_id:
            raise HTTPException(400, "No base resume found")

        # Create project
        project = await self.project_repo.create({
            **project_data,
            "user_id": user_id
        })
        return project

    # ... other methods
```

```python
# backend/services/version_service.py (NEW - 200 lines)
"""
Version history management
"""
class VersionService:
    @staticmethod
    async def create_version(
        project: Project,
        section_name: str,
        new_data: any
    ):
        """Create new version for a section"""
        if section_name not in project.version_history:
            project.version_history[section_name] = {}

        current_version = project.current_versions.get(section_name, 0)
        new_version = current_version + 1

        project.version_history[section_name][str(new_version)] = new_data
        project.current_versions[section_name] = new_version

        return new_version

    @staticmethod
    async def restore_version(
        project: Project,
        section_name: str,
        version_number: int
    ):
        """Restore a specific version"""
        if section_name not in project.version_history:
            raise HTTPException(404, "Section not found")

        if str(version_number) not in project.version_history[section_name]:
            raise HTTPException(404, "Version not found")

        # Get version data
        version_data = project.version_history[section_name][str(version_number)]

        # Create new version from old data
        return await VersionService.create_version(
            project, section_name, version_data
        )
```

```python
# backend/services/pdf_service.py (NEW - 300 lines)
"""
PDF/DOCX generation and caching
"""
import asyncio
from functools import lru_cache

class PDFService:
    @staticmethod
    async def generate_resume_pdf(project: Project) -> bytes:
        """Generate PDF from project resume JSON"""
        # Run in thread to avoid blocking
        docx_bytes = await asyncio.to_thread(
            generate_resume_from_json,
            project.resume_json,
            project.original_docx
        )

        pdf_bytes = await asyncio.to_thread(
            convert_docx_to_pdf,
            docx_bytes
        )

        return pdf_bytes

    @staticmethod
    @lru_cache(maxsize=100)
    async def get_cached_pdf(project_id: int, updated_at: str) -> bytes:
        """Cache PDF for 1 hour (using updated_at as cache key)"""
        # This caches in memory (LRU)
        # For Redis caching, use cache_service.py instead
        pass
```

---

**2.2. Refactor `services/docx_generation_service.py` (1,377 lines → 5 files)**:

```python
# backend/services/docx/generator.py (400 lines)
"""Main DOCX generation orchestrator"""
from services.docx.sections import SectionBuilder
from services.docx.styles import StyleManager

def generate_resume_from_json(resume_json: dict, template_bytes: bytes) -> bytes:
    """Main entry point"""
    doc = load_template(template_bytes)

    # Build sections
    builder = SectionBuilder(doc)
    builder.add_personal_info(resume_json["personal_info"])
    builder.add_professional_summary(resume_json["professional_summary"])
    builder.add_experience(resume_json["experience"])
    # ... etc

    return save_document(doc)
```

```python
# backend/services/docx/sections.py (500 lines)
"""Section builders (modular)"""
class SectionBuilder:
    def __init__(self, doc: Document):
        self.doc = doc
        self.style_manager = StyleManager(doc)

    def add_personal_info(self, personal_info: dict):
        """Build personal info section"""
        pass

    def add_professional_summary(self, summary: str):
        """Build summary section"""
        pass

    def add_experience(self, experiences: List[dict]):
        """Build experience section"""
        pass

    # ... other sections
```

```python
# backend/services/docx/styles.py (200 lines)
"""Styling constants and helpers"""
from docx.shared import Pt, Inches, RGBColor

class StyleManager:
    # Font sizes
    FONT_NAME = "Calibri"
    FONT_SIZE_NORMAL = Pt(11)
    FONT_SIZE_SMALL = Pt(10)
    FONT_SIZE_HEADER = Pt(18)

    # Margins
    MARGIN_TOP = Inches(0.5)
    MARGIN_BOTTOM = Inches(0.5)
    MARGIN_LEFT = Inches(0.5)
    MARGIN_RIGHT = Inches(0.5)

    # Colors
    COLOR_PRIMARY = RGBColor(7, 45, 31)  # Dark green
    COLOR_ACCENT = RGBColor(41, 183, 112)  # Bright green

    @staticmethod
    def apply_heading_style(paragraph, text: str):
        """Apply heading style"""
        pass

    @staticmethod
    def apply_bullet_style(paragraph, text: str):
        """Apply bullet point style"""
        pass
```

```python
# backend/services/docx/utils.py (150 lines)
"""Utility functions (sanitization, helpers)"""
def sanitize_text(text: str) -> str:
    """Remove invalid XML characters"""
    pass

def sanitize_hyphens(text: str) -> str:
    """Replace hyphens with spaces, preserve URLs"""
    pass

def add_hyperlink(paragraph, url: str, text: str):
    """Add clickable hyperlink"""
    pass
```

---

**Phase 3: Make Operations Async**

**3.1. Async File I/O**:

```python
# backend/services/async_file_service.py (NEW)
import aiofiles
import asyncio

class AsyncFileService:
    @staticmethod
    async def save_file(path: str, content: bytes):
        """Save file asynchronously"""
        async with aiofiles.open(path, 'wb') as f:
            await f.write(content)

    @staticmethod
    async def read_file(path: str) -> bytes:
        """Read file asynchronously"""
        async with aiofiles.open(path, 'rb') as f:
            return await f.read()

    @staticmethod
    async def generate_pdf_async(docx_bytes: bytes) -> bytes:
        """Wrap LibreOffice in async thread"""
        return await asyncio.to_thread(
            convert_docx_to_pdf,
            docx_bytes
        )
```

**3.2. Background Tasks for Heavy Operations**:

```python
# backend/routers/projects.py
from fastapi import BackgroundTasks

@router.post("/{id}/tailor")
async def tailor_project(
    project_id: int,
    jd: str,
    background_tasks: BackgroundTasks,
    user: User = Depends(get_current_verified_user)
):
    # Start tailoring in background
    background_tasks.add_task(
        tailor_resume_background,
        project_id, jd, user.id
    )

    return {"message": "Tailoring started", "project_id": project_id}

async def tailor_resume_background(project_id: int, jd: str, user_id: int):
    """Run tailoring in background"""
    # No need to stream - just complete the task
    # Send webhook/notification when done
    pass
```

---

**Phase 4: Add Database Indexes**

```python
# backend/migrations/add_performance_indexes.py
from sqlalchemy import text

def upgrade_indexes(engine):
    """Add missing indexes for performance"""
    with engine.connect() as conn:
        # Projects table
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_projects_user_id
            ON projects(user_id);
        """))

        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_projects_user_updated
            ON projects(user_id, updated_at DESC);
        """))

        # Transactions table
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_transactions_user_id
            ON credit_transactions(user_id);
        """))

        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_transactions_user_created
            ON credit_transactions(user_id, created_at DESC);
        """))

        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_transactions_type
            ON credit_transactions(transaction_type);
        """))

        # Users table
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_users_verification_token
            ON users(verification_token);
        """))

        print("✅ Performance indexes created")

if __name__ == "__main__":
    from config.database import engine
    upgrade_indexes(engine)
```

---

**Phase 5: Extract Duplicate Code**

**5.1. Unified Tailoring Workflow**:

```python
# backend/services/resume_workflow_service.py (NEW)
class ResumeWorkflowService:
    """
    Unified workflow for tailoring and editing
    Eliminates 80% duplicate code between tailor and edit endpoints
    """

    @staticmethod
    async def process_resume_update(
        project: Project,
        new_resume_json: dict,
        workflow_type: str,  # "tailor" or "edit"
        db: Session
    ):
        """
        Unified workflow:
        1. Save current version to history (selective)
        2. Update project.resume_json
        3. Trigger background PDF generation
        4. Deduct credits (if tailor)
        5. Return updated project
        """
        # Version control
        for section in ["professional_summary", "experience", "projects", "skills"]:
            if section in new_resume_json:
                old_data = project.resume_json.get(section)
                new_data = new_resume_json[section]

                if old_data != new_data:
                    await VersionService.create_version(project, section, new_data)

        # Update project
        project.resume_json = new_resume_json
        project.updated_at = datetime.utcnow()
        db.commit()

        # Background PDF generation
        background_tasks.add_task(PDFService.generate_resume_pdf, project)

        # Credit deduction (only for tailoring)
        if workflow_type == "tailor":
            await CreditService.deduct_credits(project.user_id, tokens_used)

        return project
```

---

#### Summary of Optimizations:

| Area | Before | After | Improvement |
|------|--------|-------|-------------|
| **projects.py** | 1,578 lines | 300 lines (4 files) | **81% reduction** |
| **docx_generation_service.py** | 1,377 lines | 400 lines (5 files) | **71% reduction** |
| **Dependencies** | 106 packages | ~85 packages | **20% reduction** |
| **Database queries** | No indexes | 7 key indexes | **5-10x faster** |
| **File I/O** | Synchronous | Async | **Non-blocking** |
| **Duplicate code** | ~1,200 lines duplicated | Consolidated | **Eliminated** |

---

### 6. COMPREHENSIVE IMPLEMENTATION ROADMAP

#### PHASE 0: Preparation (1-2 days)

**Goal**: Set up version2 branch with clean slate

**Tasks**:
1. ✅ Create fresh version2 branch
2. Create SQLite database for local development
3. Set up local OnlyOffice server (Docker)
4. Install Azure CLI and authenticate
5. Update requirements.txt (remove unused)

**Deliverables**:
- Clean branch ready for refactoring
- Local dev environment with SQLite
- OnlyOffice running on localhost:8080

---

#### PHASE 1: Database Abstraction Layer (2-3 days)

**Goal**: Enable easy switching between SQLite and PostgreSQL

**Tasks**:
1. Create repository pattern structure:
   - `repositories/base_repository.py`
   - `repositories/sqlalchemy/user_repository.py`
   - `repositories/sqlalchemy/project_repository.py`
   - `repositories/factory.py`

2. Update settings.py for database switching

3. Refactor routers to use repositories:
   - auth.py
   - users.py
   - projects.py (CRUD only)
   - credits.py

4. Create migration script (SQLite ↔ PostgreSQL)

5. Add database indexes migration

**Testing**:
- Run all endpoints with SQLite
- Migrate data to PostgreSQL
- Run all endpoints with PostgreSQL
- Verify same results

**Deliverables**:
- ✅ Repository pattern implemented
- ✅ Easy database switching via env var
- ✅ Migration script working
- ✅ All tests passing on both DBs

---

#### PHASE 2: Backend Refactoring & Optimization (3-4 days)

**Goal**: Clean, fast, professional backend architecture

**Tasks**:
1. **Day 1**: Split projects.py
   - Extract ProjectService
   - Extract VersionService
   - Extract PDFService
   - Update routers

2. **Day 2**: Split docx_generation_service.py
   - Create docx/generator.py
   - Create docx/sections.py
   - Create docx/styles.py
   - Create docx/utils.py

3. **Day 3**: Make operations async
   - Add async_file_service.py
   - Wrap LibreOffice in async threads
   - Add background tasks for PDF generation
   - Update all I/O operations

4. **Day 4**: Extract duplicate code
   - Create resume_workflow_service.py
   - Consolidate tailor and edit workflows
   - Add unified error handling
   - Add logging and monitoring

**Testing**:
- Run all endpoints
- Measure performance improvements
- Check for regressions

**Deliverables**:
- ✅ 60% code reduction
- ✅ All operations async
- ✅ No duplicate code
- ✅ Faster response times

---

#### PHASE 3: OnlyOffice Integration ✅ **COMPLETED** (December 8, 2025)

**Goal**: Replace PDF preview with inline editor

**Status**: ✅ **FULLY IMPLEMENTED**

**What Was Built**:

1. **Backend** ✅:
   - ✅ Added `onlyoffice.py` router with all endpoints
   - ✅ Implemented callback endpoint for auto-save
   - ✅ HMAC-signed token authentication (no JWT needed for OnlyOffice)
   - ✅ Document type support (resume, cover_letter, email)
   - ✅ Empty template generation for cover letter/email
   - ✅ Text extraction from DOCX → saves to database fields

2. **Frontend** ✅:
   - ✅ Installed @onlyoffice/document-editor-react
   - ✅ Created `OnlyOfficeEditor.jsx` component
   - ✅ Created `TailorSidebar.jsx` with document switching tabs
   - ✅ Created `ProjectTailor.jsx` separate testing page
   - ✅ Fixed React StrictMode double-mount issue
   - ✅ Custom CSS overrides for clean UI

3. **Docker** ✅:
   - ✅ Set up OnlyOffice server (docker-compose.yml)
   - ✅ Configured CORS for localhost:8080
   - ✅ Fixed Docker networking (host.docker.internal)
   - ✅ Disabled private IP blocking for local dev

**Features Implemented**:
- ✅ **3-Tab Document Switcher**: Resume | Cover Letter | Email
- ✅ **Auto-save functionality**: OnlyOffice → Backend callback
- ✅ **Signed tokens**: Secure document access without JWT
- ✅ **Empty templates**: Shows placeholder text when no data
- ✅ **Text extraction**: DOCX edits → database fields
- ✅ **Clean UI**: Minimal sidebar, no clutter
- ✅ **Unsaved changes warning**: When switching tabs

**Testing Results**:
- ✅ Resume DOCX loads and edits perfectly
- ✅ Cover letter tab works (empty or from data)
- ✅ Email tab works (empty or from data)
- ✅ Changes auto-save to correct database fields
- ✅ Tab switching reloads document correctly
- ✅ No page scrolling issues
- ✅ Toolbar simplified and clean

**Key Technical Decisions**:
- **Separate page approach**: `/projects/:id/tailor` (doesn't touch existing editor)
- **15% sidebar, 85% editor**: Optimized layout
- **Document type in signed tokens**: `project_id:user_id:type:timestamp:signature`
- **Callback with type parameter**: Saves to correct field based on document type

**Files Created**:
- `backend/routers/onlyoffice.py` (400+ lines)
- `frontend/src/components/project-editor/TailorSidebar.jsx`
- `frontend/src/components/project-editor/OnlyOfficeEditor.jsx`
- `frontend/src/pages/ProjectTailor.jsx`
- `frontend/src/styles/onlyoffice-overrides.css`
- `docker-compose.yml`

**Deliverables**:
- ✅ OnlyOffice editor fully functional
- ✅ Real-time editing working
- ✅ Auto-save to backend operational
- ✅ 3 document types supported
- ✅ Clean, production-ready UI

---

#### PHASE 4: Conversational Chatbot System (3-4 days)

**Goal**: Replace drawer with interactive chat

**Tasks**:
1. **Backend**:
   - Create conversational_agent_service.py
   - Implement match scoring algorithm
   - Create chat.py router
   - Add SSE streaming for step-by-step updates

2. **Frontend**:
   - Create ChatbotPanel.jsx
   - Implement message UI
   - Add progress indicators
   - Connect SSE stream
   - Add section highlighting

3. **Agent Logic**:
   - Step 1: Analyze JD
   - Step 2: Calculate match score
   - Step 3: Propose changes
   - Step 4: Apply changes (streaming)
   - Step 5: Recalculate score
   - Step 6: Suggest improvements

**Testing**:
- Test with various job descriptions
- Verify match scoring accuracy
- Check real-time updates
- Test error handling

**Deliverables**:
- ✅ Chatbot UI functional
- ✅ Match scoring working
- ✅ Step-by-step updates
- ✅ Real-time section highlighting

---

#### PHASE 5: Azure Migration (1-2 days)

**Goal**: 10x performance via Azure services

**Tasks**:
1. **Day 1 Morning**: Create Azure resources
   - Resource group
   - App Service (P1v3)
   - PostgreSQL Flexible Server
   - Redis Cache
   - Blob Storage
   - Application Insights

2. **Day 1 Afternoon**: Deploy backend
   - Push code to Azure App Service
   - Configure environment variables
   - Enable always-on
   - Set up auto-scaling

3. **Day 2 Morning**: Migrate database
   - Dump SQLite/current DB
   - Import to Azure PostgreSQL
   - Run migrations
   - Verify data integrity

4. **Day 2 Afternoon**: Add caching layer
   - Implement cache_service.py
   - Add Redis caching for projects
   - Cache LLM responses
   - Add blob storage for files

5. **Final**: Update frontend
   - Change VITE_API_URL to Azure
   - Test all flows
   - Monitor performance

**Testing**:
- Load test with 100 concurrent users
- Measure response times
- Check auto-scaling
- Verify caching works

**Deliverables**:
- ✅ Backend on Azure App Service
- ✅ Database on Azure PostgreSQL
- ✅ Redis caching functional
- ✅ 10x performance improvement

---

#### PHASE 6: Testing & Polish (2-3 days)

**Goal**: Production-ready system

**Tasks**:
1. **End-to-end testing**:
   - User registration → verification
   - Resume upload
   - Project creation
   - Conversational tailoring
   - Inline editing
   - Download resume
   - Credits system

2. **Performance testing**:
   - Load test API endpoints
   - Test cold start (should be 0s)
   - Measure tailoring speed
   - Check PDF generation time

3. **UI/UX polish**:
   - Add loading states
   - Error messages
   - Tooltips
   - Responsive design
   - Accessibility

4. **Documentation**:
   - Update API docs
   - User guide for chatbot
   - Developer setup guide
   - Azure deployment guide

**Deliverables**:
- ✅ All flows tested
- ✅ Performance benchmarks met
- ✅ UI polished
- ✅ Documentation complete

---

## 📈 EXPECTED PERFORMANCE IMPROVEMENTS

| Metric | Current | Version 2 | Improvement |
|--------|---------|-----------|-------------|
| **Cold Start** | 8-12s | 0s (always-on) | ♾️ |
| **Resume Editing** | 5-8s (PDF regen) | 0s (inline) | **Instant** |
| **Tailoring** | 15-25s | 8-12s | **2x faster** |
| **Match Analysis** | N/A | 3-5s | **New feature** |
| **DB Queries** | 50-80ms | 5-10ms | **8x faster** |
| **API Response** | 200-500ms | 50-100ms | **4x faster** |
| **Code Complexity** | 2,900 lines (2 files) | 1,100 lines (9 files) | **62% reduction** |
| **User Experience** | Traditional | Conversational | **10x better** |

---

## 💰 COST ANALYSIS

### Current Setup (Monthly):
- Backend: Google Cloud Run (~$20)
- Database: Neon PostgreSQL (~$0-20)
- Frontend: Vercel (~$0)
- **Total: ~$20-40/month**

### Version 2 with Azure (Monthly):
- App Service P1v3: ~$100
- PostgreSQL B1ms: ~$50
- Redis Basic: ~$15
- Blob Storage: ~$2
- Front Door: ~$35
- Bandwidth: ~$40
- **Total: ~$242/month**

### With $1000 Azure Credits:
- **~4 months free**
- After credits: Consider scaling down or optimizing

### ROI:
- **Performance**: 10x improvement
- **User Experience**: Much better
- **Scalability**: Handle 100x more users
- **Professional**: Production-grade infrastructure

**Recommendation**: Use Azure credits for initial launch, then optimize costs based on actual traffic.

---

## 🚀 QUICK START GUIDE

Once roadmap is approved, here's how to start:

```bash
# 1. Create version2 branch
cd "/Users/sidharthraj/Gaiytri projects/SkillMap"
git checkout -b version2

# 2. Set up SQLite database
cd backend
source venv/bin/activate
python -c "
from config.database import engine, Base
from models.user import User
from models.project import Project
from models.base_resume import BaseResume
from models.credit_transaction import CreditTransaction
Base.metadata.create_all(bind=engine)
print('✓ SQLite database created!')
"

# 3. Update .env for local development
cat > backend/.env << EOF
DATABASE_TYPE=sqlite
SQLITE_DB_PATH=./skillmap.db
FRONTEND_URL=http://localhost:5173
# ... other vars
EOF

# 4. Start OnlyOffice server
docker run -i -t -d -p 8080:80 \
  -e JWT_ENABLED=false \
  onlyoffice/documentserver

# 5. Test backend
uvicorn main:app --reload

# 6. Test frontend
cd ../frontend
npm run dev
```

---

## 🎯 SUCCESS CRITERIA

**Phase 1 Complete When**:
- ✅ Can switch between SQLite and PostgreSQL via env var
- ✅ All endpoints work on both databases
- ✅ Migration script successfully transfers data

**Phase 2 Complete When**:
- ✅ projects.py reduced from 1,578 to <400 lines
- ✅ docx_generation_service.py split into 5 modules
- ✅ All I/O operations are async
- ✅ Database queries 5x faster (with indexes)

**Phase 3 Complete When**:
- ✅ Can edit resume inline in OnlyOffice
- ✅ Changes auto-save to backend
- ✅ JSON structure stays in sync
- ✅ PDF preview removed

**Phase 4 Complete When**:
- ✅ Chatbot UI functional
- ✅ Match scoring accurate
- ✅ Step-by-step tailoring works
- ✅ Sections highlight during updates

**Phase 5 Complete When**:
- ✅ Backend deployed to Azure
- ✅ Database migrated to Azure PostgreSQL
- ✅ Redis caching operational
- ✅ Performance benchmarks met

**Phase 6 Complete When**:
- ✅ All end-to-end tests pass
- ✅ Performance goals achieved
- ✅ UI/UX polished
- ✅ Documentation complete

---

## 📊 RISK ASSESSMENT

### High Risk:
1. **OnlyOffice Integration** - Complex, might have edge cases
   - **Mitigation**: Test thoroughly with various resumes

2. **DOCX → JSON Parsing** - Reverse engineering generation
   - **Mitigation**: Use python-docx carefully, validate output

3. **Azure Costs** - Could exceed $1000 credits
   - **Mitigation**: Monitor daily, set budget alerts

### Medium Risk:
4. **Match Scoring Accuracy** - New algorithm, might be off
   - **Mitigation**: Test with 50+ JD/resume pairs

5. **Database Migration** - Data loss risk
   - **Mitigation**: Backup everything, test on staging first

### Low Risk:
6. **Backend Refactoring** - Well-understood changes
   - **Mitigation**: Comprehensive tests

7. **Repository Pattern** - Standard design pattern
   - **Mitigation**: Follow best practices

---

## 🎉 FINAL THOUGHTS

This is an ambitious but **achievable** roadmap that will transform SkillMap into a world-class product. The key improvements are:

1. **10x Faster**: Zero cold starts, async operations, Redis caching
2. **Better UX**: Inline editing, conversational AI, real-time feedback
3. **Cleaner Code**: 60% reduction, professional architecture
4. **Flexible DB**: Easy switching, better testing
5. **Scalable**: Azure infrastructure ready for growth

**Total Timeline**: 14-18 days (3-4 weeks)
**Total Cost**: $1000 Azure credits (4 months coverage)
**Expected ROI**: 10x performance, much better user experience

Let's make SkillMap the **fastest, most intuitive** AI resume platform! 🚀

---

**Ready to start?** Let me know which phase you'd like to tackle first! I recommend:
1. Phase 1 (Database abstraction) - Foundation for everything else
2. Phase 2 (Backend refactoring) - Clean code makes next phases easier
3. Phase 3-6 in sequence

What do you think?
