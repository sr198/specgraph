---
id: feature-node-crud-v1
type: FeatureSpec
status: implemented
version: 1.0.0
author: system@specgraph.dev
metadata:
  tags: [feature, crud, phase-1]
references:
  - domain-spec-mgmt-v1
  - contract-nodes-api-v1
  - standard-api-design-v1
---

# Feature: Spec Node CRUD Operations

## Summary

Enable developers to create, read, update, and delete specification nodes via REST API, with automatic embedding generation for semantic search capabilities.

## Requirements

### Functional Requirements

**FR1:** System shall expose `POST /api/v1/nodes` endpoint to create new spec nodes with all 6 SDD types supported.

**FR2:** System shall automatically generate embeddings for node content on creation using OpenRouter API.

**FR3:** System shall expose `GET /api/v1/nodes/:id` endpoint to retrieve spec nodes by ID.

**FR4:** System shall expose `PUT /api/v1/nodes/:id` endpoint to update spec nodes, regenerating embeddings if content changes.

**FR5:** System shall expose `DELETE /api/v1/nodes/:id` endpoint to delete spec nodes and all their relationships.

**FR6:** System shall validate all requests against JSON schema and return detailed error messages on validation failure.

### Non-Functional Requirements

**NFR1:** API response time <100ms (p95) for simple GET requests.

**NFR2:** System shall handle concurrent requests without data corruption.

**NFR3:** Embedding generation shall complete within 5 seconds per node.

## Constraints

- Node IDs must be unique and immutable
- Approved nodes must have embeddings
- Deletion is permanent (no soft delete in Phase 1)
- Maximum content length: 50,000 characters

## Acceptance Criteria

### Scenario 1: Create Node Successfully

**Given:** Valid FeatureSpec payload with all required fields
**When:** POST request sent to `/api/v1/nodes` with valid API key
**Then:**
- System returns 201 Created status
- Response includes generated node ID
- Response includes 1536-dim embedding vector
- Node is stored in Neo4j
- Embedding generation completes in <5 seconds

**Verification:** Integration test with Neo4j and mocked OpenRouter API

### Scenario 2: Validation Error on Create

**Given:** Invalid payload (missing required field 'content')
**When:** POST request sent to `/api/v1/nodes`
**Then:**
- System returns 400 Bad Request
- Response includes detailed error message identifying missing field
- No node created in database

**Verification:** Unit test with invalid payloads

### Scenario 3: Update Node Content

**Given:** Existing node with ID "feature-test-v1"
**When:** PUT request sent with updated content
**Then:**
- System regenerates embedding for new content
- System updates node in Neo4j
- System updates `updated_at` timestamp
- System returns updated node

**Verification:** Integration test verifying embedding regeneration

### Scenario 4: Delete Node

**Given:** Existing node with 2 relationships
**When:** DELETE request sent to `/api/v1/nodes/:id`
**Then:**
- System deletes node from Neo4j
- System deletes all relationships
- System returns 204 No Content
- Subsequent GET returns 404

**Verification:** Integration test with relationship cleanup verification

## Design Notes

- Use Pydantic models for request/response validation
- Implement async endpoint handlers for embedding generation
- Cache embeddings to avoid regenerating on updates without content changes
- Log all CRUD operations with request IDs for tracing