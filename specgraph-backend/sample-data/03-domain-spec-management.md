---
id: domain-spec-mgmt-v1
type: DomainConcept
status: approved
version: 1.0.0
author: system@specgraph.dev
metadata:
  tags: [domain, core, phase-1]
references:
  - project-specgraph-v1
---

# Domain: Specification Management

## Overview

The Specification Management domain encompasses all operations related to creating, storing, updating, and querying SDD specifications in the knowledge graph.

## Core Entities

### SpecNode

**Description:** Represents a single specification unit in the knowledge graph

**Attributes:**
- `id` (string, unique): Unique identifier in format `{type}-{name}-v{version}`
- `type` (enum): One of 6 SDD node types
- `content` (string): Markdown content of the specification
- `content_embedding` (vector[1536]): Semantic embedding for search
- `status` (enum): Lifecycle status (draft, approved, implemented, deprecated)
- `version` (string): Semantic version
- `author` (string): Creator email/username
- `created_at` (datetime): Creation timestamp
- `updated_at` (datetime): Last modification timestamp
- `metadata` (json): Flexible additional data

**Invariants:**
1. ID must match pattern `^[a-z0-9-]+-v\d+$`
2. Content cannot be empty for approved nodes
3. Embedding required before node can be approved
4. Type must be valid SDD level

**Relationships:**
- `REFERENCES` → other SpecNodes
- `CONFORMS_TO` → Standards
- `USES_CONTRACT` → DataContracts
- `PART_OF` → parent concepts
- `SUPERSEDES` → previous versions
- `IMPACTS` → affected nodes

### SpecRelationship

**Description:** Typed relationship between two specification nodes

**Attributes:**
- `type` (enum): Relationship type
- `from_node_id` (string): Source node
- `to_node_id` (string): Target node
- `reason` (string): Explanation for the relationship
- `confidence` (float, 0-1): Confidence score for AI-inferred relationships
- `created_at` (datetime): Creation timestamp
- `created_by` (string): Creator (user or "system")

**Invariants:**
1. No self-references allowed
2. No cycles in PART_OF relationships
3. Confidence required for system-created relationships

## Domain Workflows

### Create Specification

1. User provides spec content and metadata
2. System generates unique ID
3. System generates embedding via OpenRouter
4. System stores node in Neo4j
5. System creates specified relationships
6. System returns created spec to user

### Update Specification

1. User provides node ID and update fields
2. System validates update (e.g., embedding required for approval)
3. If content changed, regenerate embedding
4. System updates node in Neo4j
5. System updates timestamp
6. System returns updated spec to user

### Semantic Search

1. User provides search query
2. System generates embedding for query
3. System performs vector similarity search in Neo4j
4. System ranks results by similarity score
5. System returns top K results with metadata