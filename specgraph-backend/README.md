# SpecGraph Backend API

Phase 1: Core Infrastructure for the SpecGraph Platform

## Overview

SpecGraph Backend provides the foundational infrastructure for the Specification-Driven Development (SDD) platform, including:

- **Knowledge Graph Storage**: Neo4j-based graph database for SDD specifications
- **REST API**: FastAPI service for CRUD operations on spec nodes
- **Embedding Service**: OpenRouter integration for semantic search capabilities
- **Configuration Management**: YAML-based hierarchical configuration system

## Quick Start

### Prerequisites

- Docker & Docker Compose
- Python 3.11+ (for local development)
- OpenRouter API key (for embeddings)

### 1. Clone and Setup

```bash
cd specgraph-backend
cp .env.example .env
# Edit .env with your configuration
```

### 2. Start Services

```bash
docker-compose up
```

The system will start:
- Neo4j database at http://localhost:7474 (browser) and bolt://localhost:7687
- Backend API at http://localhost:3000
- API documentation at http://localhost:3000/docs

### 3. Initialize Schema

The Neo4j schema will be automatically initialized on first startup with:
- 6 SDD node types (ProjectContext, ArchitectureDecision, DomainConcept, DataContract, Standard, FeatureSpec)
- 6 relationship types (REFERENCES, CONFORMS_TO, USES_CONTRACT, PART_OF, SUPERSEDES, IMPACTS)
- Constraints and indexes
- Vector index for embeddings (1536 dimensions)

## Architecture

```
specgraph-backend/
├── src/
│   ├── api/              # FastAPI routes and middleware
│   ├── services/         # Business logic (Neo4j, embeddings, config)
│   ├── models/           # Data models (SpecNode, SpecRelationship)
│   ├── types/            # Type definitions
│   └── utils/            # Utilities (logging, validation)
├── tests/                # Test suites
├── config/               # Configuration files
└── docker-compose.yaml   # Service orchestration
```

## API Endpoints

### Health Check
- `GET /api/v1/health` - Service health status

### Spec Nodes
- `POST /api/v1/nodes` - Create a spec node
- `GET /api/v1/nodes/:id` - Retrieve a spec node
- `PUT /api/v1/nodes/:id` - Update a spec node
- `DELETE /api/v1/nodes/:id` - Delete a spec node

### Search
- `POST /api/v1/search` - Semantic search over spec nodes

Full API documentation available at `/docs` when running.

## Configuration

Configuration is loaded in order (later overrides earlier):
1. `config/defaults.yaml` - System defaults
2. `config/development.yaml` or `config/production.yaml` - Environment-specific
3. Environment variables (e.g., `NEO4J_PASSWORD`)

Key configuration sections:
- **server**: API server settings (host, port, CORS)
- **neo4j**: Database connection settings
- **embedding**: OpenRouter API configuration
- **logging**: Structured logging configuration
- **security**: API authentication settings
- **sdd**: SDD schema definition

## Development

### Local Setup (without Docker)

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run Neo4j separately
docker run -p 7474:7474 -p 7687:7687 -e NEO4J_AUTH=neo4j/yourpassword neo4j:5.16-community

# Run application
uvicorn src.api.server:app --reload --host 0.0.0.0 --port 3000
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/unit/test_config_service.py
```

### Code Quality

```bash
# Format code
black src tests

# Lint code
ruff check src tests

# Type checking
mypy src
```

## Phase 1 Success Criteria

- [x] All 6 SDD node types can be created via API
- [ ] Graph relationships (6 types) correctly stored and queryable
- [ ] Embeddings generated within 5 seconds per node
- [ ] Configuration system supports 3+ environment profiles
- [ ] System starts with `docker-compose up` in <2 minutes
- [ ] Sample dataset loaded (10+ nodes across all levels)
- [ ] API response time <100ms (p95) for simple queries
- [ ] Unit test coverage ≥80% for core logic

## Documentation

- [Phase 1 Specification](../spec/phases/phase-1-core-infrastructure.md)
- [Overall PRD](../spec/overall-prd.md)
- [Phased Development Plan](../spec/phased-development-plan.md)
- [API Documentation](http://localhost:3000/docs) (when running)

## License

Copyright © 2025 SpecGraph Team. All rights reserved.