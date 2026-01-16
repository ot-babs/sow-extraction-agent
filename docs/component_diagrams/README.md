# Component Diagrams

This directory contains detailed Excalidraw diagrams for each major component of the SOW Extraction Agent.

## Available Diagrams

### 1. extraction_pipeline.excalidraw
**Purpose:** Detailed flow of the extraction pipeline from document upload to final output.

**Shows:**
- Document parsing steps
- LLM interaction points
- Field extraction process
- Chain resolution logic
- Confidence scoring calculation
- Output validation

**Related Code:**
- [extractor/sow_extractor.py](../../extractor/sow_extractor.py)
- [extractor/field_extractor.py](../../extractor/field_extractor.py)
- [extractor/chain_resolver.py](../../extractor/chain_resolver.py)

**Related Tests:**
- [tests/test_sow_extractor.py](../../tests/test_sow_extractor.py)
- Training cases: case_01, case_05, case_09

---

### 2. llm_interaction.excalidraw
**Purpose:** Details of LLM client architecture and interaction patterns.

**Shows:**
- Request/response flow
- Retry logic with exponential backoff
- Caching integration
- Response parsing
- Error handling

**Related Code:**
- [services/llm_client.py](../../services/llm_client.py)
- [services/cache_service.py](../../services/cache_service.py)

**Related Tests:**
- [tests/test_llm_client.py](../../tests/test_llm_client.py)

---

### 3. caching_strategy.excalidraw
**Purpose:** Cache implementation details and flow.

**Shows:**
- Cache key generation
- File-based storage structure
- TTL management
- Cache hit/miss flow
- Cleanup process

**Related Code:**
- [services/cache_service.py](../../services/cache_service.py)

**Related Tests:**
- [tests/test_llm_client.py](../../tests/test_llm_client.py) (caching tests)

---

### 4. confidence_scoring.excalidraw
**Purpose:** Confidence scoring algorithm and decision tree.

**Shows:**
- Per-field confidence calculation
- High/medium/low thresholds
- Completeness score formula
- Missing field identification

**Related Code:**
- [extractor/field_extractor.py](../../extractor/field_extractor.py)
- [models/confidence.py](../../models/confidence.py)

**Related Tests:**
- [tests/test_field_extractor.py](../../tests/test_field_extractor.py)
- Training cases: case_01 (high confidence), case_11 (low confidence)

---

### 5. chain_resolution.excalidraw
**Purpose:** Source chain tracing for inheritance and gifts.

**Shows:**
- Chain link identification
- Recursive tracing logic
- Ultimate source determination
- Multi-generational handling

**Related Code:**
- [extractor/chain_resolver.py](../../extractor/chain_resolver.py)

**Related Tests:**
- [tests/test_chain_resolver.py](../../tests/test_chain_resolver.py)
- Training cases: case_06 (gift chain), case_09 (inheritance chain)

---

## How to Use These Diagrams

### 1. View Online
Visit [Excalidraw](https://excalidraw.com) and open the .excalidraw files.

### 2. VS Code Extension
Install the [Excalidraw VS Code extension](https://marketplace.visualstudio.com/items?itemName=pomdtr.excalidraw-editor) to view and edit diagrams directly in VS Code.

### 3. Export as PNG/SVG
Open in Excalidraw and export for documentation purposes.

## Diagram Conventions

### Colors
- **Blue (#a5d8ff):** User-facing components (UI)
- **Green (#b2f2bb):** Core logic components (extractors)
- **Yellow (#ffec99):** External services (OpenAI, cache)
- **Purple (#e5dbff):** Data models
- **Orange (#ffc9c9):** Error handling/validation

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

## Maintenance

### When to Update Diagrams

1. **Architecture changes:** New components or major refactoring
2. **Flow modifications:** Changes to extraction pipeline
3. **Integration updates:** New external services
4. **Algorithm changes:** Confidence scoring, chain resolution

### Update Checklist

- [ ] Update relevant .excalidraw file
- [ ] Update this README if new diagram added
- [ ] Update ARCHITECTURE.md references
- [ ] Export PNG/SVG for documentation
- [ ] Link to related code changes

## Examples from Training Cases

Each diagram includes annotations linking to specific test cases:

- **Simple Flow:** case_01 (employment only)
- **Complex Flow:** case_07 (multiple sources, HNW)
- **Chain Example:** case_06 (multi-generational gift)
- **Edge Case:** case_11 (vague narrative, low confidence)

## Related Documentation

- [../ARCHITECTURE.md](../ARCHITECTURE.md) - Main architecture document
- [../../extractor/EXTRACTOR.md](../../extractor/EXTRACTOR.md) - Extraction components
- [../../services/SERVICES.md](../../services/SERVICES.md) - Service layer
- [../../tests/TESTS.md](../../tests/TESTS.md) - Test mapping to diagrams
