# Component Diagrams

This directory contains Excalidraw diagrams for the SOW Extraction Agent architecture.

**Note:** These diagrams were created for the original pipeline architecture. The current system uses a **Knowledge-Base Driven Reasoning Agent**. For up-to-date architecture diagrams, see [ARCHITECTURE.md](../ARCHITECTURE.md) which contains Mermaid diagrams.

## Available Diagrams

### 1. extraction_pipeline.excalidraw
**Purpose:** Document processing and extraction flow.

**Shows:**
- Document parsing steps
- LLM interaction points
- Field extraction process
- Output validation

**Current Implementation:**
- [agents/reasoning_agent.py](../../agents/reasoning_agent.py) - SOWReasoningAgent
- [extractor/document_parser.py](../../extractor/document_parser.py) - Document parsing

---

### 2. llm_interaction.excalidraw
**Purpose:** LLM client architecture and interaction patterns.

**Shows:**
- Request/response flow
- Retry logic with exponential backoff
- Caching integration
- Response parsing
- Error handling

**Current Implementation:**
- [services/llm_client.py](../../services/llm_client.py)
- [services/cache_service.py](../../services/cache_service.py)

---

### 3. caching_strategy.excalidraw
**Purpose:** Cache implementation details and flow.

**Shows:**
- Cache key generation (MD5 hash)
- File-based storage structure (.cache/)
- TTL management
- Cache hit/miss flow

**Current Implementation:**
- [services/cache_service.py](../../services/cache_service.py)

---

### 4. confidence_scoring.excalidraw
**Purpose:** Completeness scoring approach.

**Shows:**
- Per-source completeness calculation
- Missing field identification
- Thresholds for complete/partial/incomplete

**Current Implementation:**
- [models/kb_models.py](../../models/kb_models.py) - ExtractedSource.completeness_score
- Calculation: `filled_fields / total_required_fields`

---

### 5. chain_resolution.excalidraw
**Purpose:** Source chain tracing for inheritance and gifts.

**Shows:**
- Chain link identification
- Recursive tracing logic
- Ultimate source determination

**Note:** Chain resolution is now handled by the reasoning agent's chain-of-thought prompting rather than a separate module.

**Current Implementation:**
- [agents/reasoning_agent.py](../../agents/reasoning_agent.py) - SOWReasoningAgent

---

## How to View Diagrams

### Option 1: Excalidraw Online
1. Visit [Excalidraw](https://excalidraw.com)
2. File > Open > Select .excalidraw file

### Option 2: VS Code Extension
Install [Excalidraw VS Code extension](https://marketplace.visualstudio.com/items?itemName=pomdtr.excalidraw-editor)

### Option 3: Export
Open in Excalidraw and export as PNG/SVG for documentation.

## Diagram Conventions

### Colors
- **Blue (#a5d8ff):** User-facing components (UI)
- **Green (#b2f2bb):** Core logic (agents, extraction)
- **Yellow (#ffec99):** External services (OpenAI, cache)
- **Purple (#e5dbff):** Data models
- **Orange (#ffc9c9):** Error handling

### Shapes
- **Rectangle:** Component/module
- **Diamond:** Decision point
- **Circle:** Start/end point
- **Arrow:** Data flow direction
- **Dashed line:** Optional/conditional flow

### Annotations
- **[Note]:** Documentation
- **[Warning]:** Important consideration
- **[Loop]:** Loop/iteration
- **[Error]:** Error path
- **[Success]:** Success path

## Up-to-Date Architecture

For current system architecture with Mermaid diagrams, see:

- [ARCHITECTURE.md](../ARCHITECTURE.md) - System architecture
- [SOLUTION_README.md](../../SOLUTION_README.md) - Solution overview
- [agents/AGENTS.md](../../agents/AGENTS.md) - Agent documentation

## Related Documentation

- [../ARCHITECTURE.md](../ARCHITECTURE.md) - Main architecture (Mermaid)
- [../../agents/AGENTS.md](../../agents/AGENTS.md) - Reasoning agent
- [../../models/MODELS.md](../../models/MODELS.md) - Data models
- [../../services/SERVICES.md](../../services/SERVICES.md) - Service layer
