# SpecGraph Platform

> AI-Agentic Implementation of Specification-Driven Development (SDD)

[![Phase 1](https://img.shields.io/badge/Phase%201-75%25-yellow)](spec/tracking/phase-1-progress.md)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

## Vision

Enable developers to build complex software systems through natural conversation with AI agents that understand and maintain a living knowledge graph of specifications, ensuring every implementation is traceable, verifiable, and aligned with architectural intent.

## The Problem

Current AI coding assistants fail because they lack structured context. Developers waste time:
- Explaining system architecture repeatedly
- Manually keeping documentation synchronized with code
- Onboarding new developers (14+ days to first feature)
- Verifying implementations match specifications

**Result**: Documentation becomes outdated immediately, technical debt accumulates, and AI assistance is limited to isolated code snippets.

## The Solution

SpecGraph operationalizes the **Specification-Driven Development (SDD)** framework through:

1. **Knowledge Graph** - Stores all specifications across 6 SDD levels with typed relationships
2. **AI Agents** - Specialized agents help build, navigate, and maintain specifications
3. **Semantic Search** - Vector embeddings enable natural language queries over specs
4. **Automated Verification** - Validate implementations against specifications programmatically
5. **Context Curation** - Build optimal context cones for AI-powered implementation

### Key Metrics (Target)

| Metric | Before | After | Improvement |
|--------|--------|-------|-------------|
| Feature Spec Creation | 2+ hours | 20 minutes | **6x faster** |
| Spec-Implementation Alignment | ~60% | 90%+ | **+50% accuracy** |
| Time to First Feature (New Dev) | 14 days | 3 days | **4.6x faster** |
| Documentation Drift | 30-50% | <5% | **10x reduction** |

## What is SDD?

Specification-Driven Development is a 6-level hierarchy for organizing system knowledge:

```
Level 1: Project Context       → Vision, success criteria, glossary
Level 2: Architecture Decisions → ADRs, technology choices
Level 3: Domain Concepts        → Entities, workflows, business rules
Level 4: Data Contracts         → API schemas, event formats
Level 5: Standards              → Coding conventions, patterns
Level 6: Feature Specifications → Detailed requirements, acceptance criteria
```

**Key Principle**: Every feature spec (L6) traces up through all levels, providing complete context for implementation.

## Project Structure

```
sdd-dev/
├── README.md                          # This file
├── spec/                              # SDD specifications
│   ├── overall-prd.md                 # Complete product spec
│   ├── phased-development-plan.md     # 5-phase roadmap
│   ├── phases/
│   │   ├── phase-1-core-infrastructure.md
│   │   ├── phase-2-agent-system.md
│   │   └── ...
│   └── tracking/
│       ├── overall-progress.md
│       └── phase-1-progress.md        # Current phase tracking
│
└── specgraph-backend/                 # Phase 1: Backend API
    ├── src/
    │   ├── api/                       # FastAPI routes
    │   ├── services/                  # Business logic
    │   ├── models/                    # Data models
    │   └── utils/                     # Utilities
    ├── config/                        # Configuration files
    ├── sample-data/                   # 10 sample SDD specs
    ├── docker-compose.yaml            # Service orchestration
    └── README.md                      # Backend-specific docs
```

## Quick Start

### Prerequisites

- Docker & Docker Compose
- Python 3.11+ (for local development)
- OpenRouter API key ([Get one here](https://openrouter.ai/))

### 1. Clone & Setup

```bash
git clone <your-repo-url>
cd sdd-dev/specgraph-backend

# Copy environment template
cp .env.example .env

# Edit .env and add your OpenRouter API key
nano .env  # or use your preferred editor
```

### 2. Start the Platform

```bash
# Start Neo4j database and backend API
docker-compose up

# Wait for services to be healthy (~30 seconds)
# Backend API: http://localhost:3000
# API Docs: http://localhost:3000/docs
# Neo4j Browser: http://localhost:7474
```

### 3. Load Sample Data

```bash
# In another terminal
cd specgraph-backend
python sample-data/load_sample_data.py
```

### 4. Test the API

```bash
# Health check
curl http://localhost:3000/api/v1/health \
  -H "X-API-Key: dev-dev_key_1"

# Semantic search
curl -X POST http://localhost:3000/api/v1/search \
  -H "Content-Type: application/json" \
  -H "X-API-Key: dev-dev_key_1" \
  -d '{
    "query": "How do we handle bulk operations?",
    "top_k": 5
  }'
```

Visit **http://localhost:3000/docs** for interactive API documentation.

## Development Roadmap

| Phase | Focus | Status | Duration |
|-------|-------|--------|----------|
| **Phase 1** | Core Infrastructure | 🟡 75% Complete | 4-6 weeks |
| **Phase 2** | Agent System | ⚪ Not Started | 5-7 weeks |
| **Phase 3** | Context & Verification | ⚪ Not Started | 5-7 weeks |
| **Phase 4** | Advanced Features | ⚪ Not Started | 6-8 weeks |
| **Phase 5** | Developer Tools | ⚪ Not Started | 5-6 weeks |

**Total Timeline**: 6-8 months

### Phase 1: Core Infrastructure ✅ (Current)

**What's Built:**
- Neo4j Knowledge Graph with 6 SDD node types
- REST API for CRUD operations (FastAPI)
- Embedding service (OpenRouter integration)
- Semantic search over specifications
- Configuration management system
- Docker Compose development environment
- 10+ sample SDD specifications

**What's Remaining:**
- CLI tool for import/export
- Unit test coverage (80% target)
- Performance testing

[View Phase 1 Progress →](spec/tracking/phase-1-progress.md)

### Phase 2: Agent System (Next)

- SpecArchitectAgent for conversational spec building
- Web UI for agent interaction
- Context retrieval system
- Agent prompt versioning

[View Phase 2 Plan →](spec/phases/phase-2-agent-system.md)

## Architecture (Phase 1)

```
┌─────────────┐
│  Developer  │
└──────┬──────┘
       │ HTTP/REST
       ▼
┌─────────────────────────────────────────┐
│       SpecGraph Backend (Phase 1)       │
│                                         │
│  ┌──────────────┐    ┌──────────────┐   │
│  │   REST API   │◄──►│   Neo4j KG   │   │
│  │  (FastAPI)   │    │   Database   │   │
│  └──────┬───────┘    └──────────────┘   │
│         │                               │
│         ▼                               │
│  ┌──────────────┐                       │
│  │  Embedding   │                       │
│  │   Service    │                       │
│  └──────┬───────┘                       │
│         │                               │
└─────────┼───────────────────────────────┘
          │
          ▼
   ┌────────────┐
   │ OpenRouter │
   │    API     │
   └────────────┘
```

### Technology Stack

- **Backend**: Python 3.11 + FastAPI
- **Database**: Neo4j 5.x (graph database with vector search)
- **Embeddings**: OpenRouter API (text-embedding-3-small, 1536-dim)
- **Configuration**: YAML with environment variable substitution
- **Deployment**: Docker Compose (development)
- **Testing**: Pytest (target: 80% coverage)

## 📖 Key Concepts

### Knowledge Graph Schema

**6 Node Types** (SDD Levels):
- `ProjectContext` - Vision, success criteria, glossary
- `ArchitectureDecision` - ADRs, technology choices
- `DomainConcept` - Entities, workflows, invariants
- `DataContract` - API schemas, event formats
- `Standard` - Coding conventions, patterns
- `FeatureSpec` - Requirements, acceptance criteria

**6 Relationship Types**:
- `REFERENCES` - Generic reference between specs
- `CONFORMS_TO` - Spec conforms to a Standard
- `USES_CONTRACT` - Spec uses a DataContract
- `PART_OF` - Hierarchical relationship
- `SUPERSEDES` - Version replacement
- `IMPACTS` - Change propagation

### Context Cone

The transitive closure of all specs relevant to a feature, built by:
1. Graph traversal (REFERENCES, CONFORMS_TO, USES_CONTRACT)
2. Semantic search (similar features for pattern reuse)
3. Token optimization (fit within LLM context budget)

**Example**: Implementing "Bulk Ticket Assignment" pulls in:
- Support domain model (DomainConcept)
- Bulk operations pattern (ArchitectureDecision)
- API design standards (Standard)
- Ticket API contract (DataContract)
- Similar bulk features (FeatureSpec)

## 🔌 API Reference

### Core Endpoints

**Health Check**
```http
GET /api/v1/health
```

**Create Spec Node**
```http
POST /api/v1/nodes
X-API-Key: <your-api-key>
Content-Type: application/json

{
  "type": "FeatureSpec",
  "content": "# Feature: ...",
  "author": "you@example.com",
  "version": "1.0.0"
}
```

**Semantic Search**
```http
POST /api/v1/search
X-API-Key: <your-api-key>
Content-Type: application/json

{
  "query": "How do we handle authentication?",
  "node_types": ["ArchitectureDecision", "Standard"],
  "top_k": 5,
  "min_similarity": 0.7
}
```

**Get Spec Node**
```http
GET /api/v1/nodes/{node_id}
X-API-Key: <your-api-key>
```

[Full API Documentation →](http://localhost:3000/docs) (when running)

## Documentation

### Specifications
- [Complete Product Specification](spec/overall-prd.md)
- [Phased Development Plan](spec/phased-development-plan.md)
- [Phase 1 Specification](spec/phases/phase-1-core-infrastructure.md)

### Progress Tracking
- [Overall Progress](spec/tracking/overall-progress.md)
- [Phase 1 Progress](spec/tracking/phase-1-progress.md)

### Technical Docs
- [Backend API README](specgraph-backend/README.md)
- [Configuration Guide](specgraph-backend/config/README.md) _(coming soon)_

## Testing

```bash
cd specgraph-backend

# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/unit/test_neo4j_service.py

# View coverage report
open htmlcov/index.html
```

**Coverage Target**: ≥80% for core logic

## Contributing

This is currently a development project. Contribution guidelines coming soon.


## Acknowledgments

- **Neo4j** - Graph database platform
- **OpenRouter** - LLM and embedding API aggregator
- **FastAPI** - Modern Python web framework
- **Anthropic Claude** - AI assistant used for development
