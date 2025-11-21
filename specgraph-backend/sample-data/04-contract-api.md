---
id: contract-nodes-api-v1
type: DataContract
status: approved
version: 1.0.0
author: system@specgraph.dev
metadata:
  tags: [api, contract, phase-1]
references:
  - domain-spec-mgmt-v1
---

# Data Contract: Spec Nodes API

## Endpoints

### POST /api/v1/nodes

**Description:** Create a new specification node

**Request:**
```json
{
  "type": "FeatureSpec",
  "content": "# Feature: Bulk Assignment\n\n## Summary\n...",
  "status": "draft",
  "version": "1.0.0",
  "author": "dev@example.com",
  "metadata": {
    "tags": ["feature", "bulk"]
  },
  "relationships": [
    {
      "type": "REFERENCES",
      "target_id": "domain-support-v1",
      "reason": "Primary domain"
    }
  ]
}
```

**Response (201 Created):**
```json
{
  "id": "feature-bulk-assignment-v1",
  "type": "FeatureSpec",
  "content": "# Feature: Bulk Assignment...",
  "content_embedding": [0.023, -0.145, ...],
  "status": "draft",
  "version": "1.0.0",
  "author": "dev@example.com",
  "created_at": "2025-01-21T10:30:00Z",
  "updated_at": "2025-01-21T10:30:00Z",
  "metadata": {...}
}
```

**Errors:**
- 400: Invalid request (validation failure)
- 401: Unauthorized (invalid API key)
- 403: Forbidden (insufficient permissions)
- 500: Internal server error

### GET /api/v1/nodes/:id

**Description:** Retrieve a specification node by ID

**Response (200 OK):**
```json
{
  "id": "feature-bulk-assignment-v1",
  "type": "FeatureSpec",
  "content": "...",
  "status": "approved",
  ...
}
```

**Errors:**
- 400: Invalid node ID format
- 404: Node not found

### PUT /api/v1/nodes/:id

**Description:** Update an existing specification node

**Request:**
```json
{
  "content": "# Updated content...",
  "status": "approved",
  "metadata": {"tags": ["feature", "bulk", "updated"]}
}
```

**Response (200 OK):** Updated SpecNode

**Errors:**
- 400: Invalid update data
- 404: Node not found
- 500: Update failed

### DELETE /api/v1/nodes/:id

**Description:** Delete a specification node

**Response:** 204 No Content

**Errors:**
- 404: Node not found

## Validation Rules

1. Node ID must match pattern: `^[a-z0-9-]+-v\d+$`
2. Content must not be empty
3. Type must be valid SDD level
4. Status must be valid lifecycle status
5. Embeddings auto-generated on create/update
6. Approved nodes require embeddings