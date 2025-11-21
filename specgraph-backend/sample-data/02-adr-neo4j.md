---
id: adr-1-neo4j-kg-v1
type: ArchitectureDecision
status: approved
version: 1.0.0
author: system@specgraph.dev
metadata:
  tags: [architecture, database, phase-1]
references:
  - project-specgraph-v1
---

# ADR-001: Use Neo4j for Knowledge Graph

**Status:** Approved
**Date:** 2025-01-21

## Context

Need to store specifications with complex relationships (6+ relationship types, recursive traversal for context building, change impact analysis).

## Decision

Use Neo4j graph database with native graph embeddings support.

## Rationale

- Native graph traversal (Cypher queries)
- Vector similarity search built-in (as of Neo4j 5.x)
- ACID transactions for consistency
- Scales to 100K+ nodes easily
- Rich visualization tools available

## Alternatives Considered

- **PostgreSQL with pg_vector:** Lacks native graph operations
- **MongoDB:** Document model doesn't fit relationship-heavy data
- **Triple stores (RDF):** Too heavyweight, over-engineered for our needs

## Consequences

**Positive:**
- Efficient graph queries for context retrieval
- Built-in vector search eliminates need for separate vector DB
- Strong consistency guarantees

**Negative:**
- Learning curve for Cypher query language
- Requires managed Neo4j instance (Aura) or self-hosted
- Additional infrastructure cost ($100-300/month for production)

## Implementation Notes

- Use Neo4j 5.x Community Edition for development
- Create vector index with 1536 dimensions for embeddings
- Implement connection pooling for performance
- Set up automated backups in production