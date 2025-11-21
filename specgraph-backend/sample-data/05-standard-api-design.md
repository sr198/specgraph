---
id: standard-api-design-v1
type: Standard
status: approved
version: 1.0.0
author: system@specgraph.dev
metadata:
  tags: [standard, api, rest]
references:
  - project-specgraph-v1
---

# Standard: RESTful API Design

## Scope

This standard applies to all REST API endpoints in the SpecGraph platform.

## Rules

### 1. URL Structure

**Rule:** Use plural nouns for resource collections
- ✓ Correct: `/api/v1/nodes`
- ✗ Incorrect: `/api/v1/node`

**Rule:** Use kebab-case for multi-word resources
- ✓ Correct: `/api/v1/spec-nodes`
- ✗ Incorrect: `/api/v1/specNodes`, `/api/v1/spec_nodes`

### 2. HTTP Methods

**Rule:** Use appropriate HTTP verbs for CRUD operations
- `GET`: Retrieve resource(s)
- `POST`: Create new resource
- `PUT`: Update existing resource (full replacement)
- `PATCH`: Partial update (not implemented in Phase 1)
- `DELETE`: Remove resource

### 3. Status Codes

**Rule:** Return appropriate HTTP status codes
- `200 OK`: Successful GET, PUT
- `201 Created`: Successful POST
- `204 No Content`: Successful DELETE
- `400 Bad Request`: Invalid input
- `401 Unauthorized`: Missing/invalid authentication
- `403 Forbidden`: Insufficient permissions
- `404 Not Found`: Resource doesn't exist
- `500 Internal Server Error`: Server error

### 4. Error Response Format

**Rule:** All errors must include:
```json
{
  "error": "Brief error message",
  "details": {...},
  "request_id": "uuid",
  "timestamp": "ISO 8601 datetime"
}
```

### 5. Pagination

**Rule:** List endpoints should support pagination (Phase 2+)
- Use query parameters: `limit`, `offset`
- Include pagination metadata in response

### 6. Versioning

**Rule:** API version included in URL path
- Format: `/api/v{major_version}/`
- Example: `/api/v1/nodes`

### 7. Authentication

**Rule:** All endpoints (except health check) require API key
- Header: `X-API-Key: <api-key>`
- Return 401 if missing/invalid

## Rationale

- Consistency improves developer experience
- Standard patterns reduce onboarding time
- Clear error messages aid debugging
- Proper status codes enable client error handling

## Enforcement

- API tests validate conformance
- Code review checklist includes standards verification
- OpenAPI spec generated from code enforces contracts

## Examples

**Good Example:**
```http
POST /api/v1/nodes HTTP/1.1
X-API-Key: sk-...
Content-Type: application/json

{"type": "FeatureSpec", "content": "..."}
```

Response:
```http
HTTP/1.1 201 Created
Content-Type: application/json
X-Request-ID: abc-123

{"id": "feature-...", ...}
```

**Bad Example:**
```http
POST /api/v1/createNode HTTP/1.1
```
❌ Violates: Uses verb in URL, not plural noun