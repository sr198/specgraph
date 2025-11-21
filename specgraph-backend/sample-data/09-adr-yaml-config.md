---
id: adr-3-yaml-configuration-v1
type: ArchitectureDecision
status: approved
version: 1.0.0
author: system@specgraph.dev
metadata:
  tags: [architecture, configuration, devops]
references:
  - project-specgraph-v1
---

# ADR-003: Configuration via YAML Files

**Status:** Approved
**Date:** 2025-01-21

## Context

Need flexible, human-readable configuration system that supports multiple environments (development, production) and allows easy customization without code changes.

## Decision

Use YAML files with hierarchical merging:
1. Load `config/defaults.yaml` (system defaults)
2. Merge `config/{environment}.yaml` (environment-specific)
3. Substitute environment variables for sensitive values

## Rationale

**Human-Readable:**
- YAML is easy to read and edit
- Supports comments (unlike JSON)
- Natural hierarchy with indentation

**Version Controllable:**
- Configuration files committed to git
- Changes tracked with code
- Easy to review in PRs

**Environment Flexibility:**
- Same codebase, different configs
- Override only what changes per environment
- Sensitive values via env vars (not in repo)

**Standard in DevOps:**
- Kubernetes manifests use YAML
- Docker Compose uses YAML
- Most CI/CD tools use YAML
- Team familiarity

## Alternatives Considered

**1. Environment Variables Only**
- ✓ Simple, 12-factor app compliant
- ❌ Hard to manage 50+ config values
- ❌ No hierarchy or structure
- ❌ Difficult to document

**2. JSON Configuration**
- ✓ Standard format
- ❌ No comments allowed
- ❌ Less human-readable
- ❌ Strict syntax (trailing commas error)

**3. TOML Configuration**
- ✓ Good for flat configs
- ❌ Less familiar to team
- ❌ Awkward for deep nesting
- ❌ Less tooling support

**4. Python Config Files**
- ✓ Full programming capabilities
- ❌ Security risk (code execution)
- ❌ Hard to validate statically
- ❌ Overkill for simple config

## Consequences

**Positive:**
- Easy to understand and modify
- Git-tracked configuration
- Environment separation
- Team-friendly format

**Negative:**
- Need YAML parser library
- Must validate structure (use JSON Schema)
- Sensitive values still need env vars
- YAML gotchas (tabs vs spaces, type coercion)

## Implementation Notes

- Use JSON Schema for validation (`config/schema.json`)
- Fail fast on invalid configuration
- Document all config keys in schema
- Use environment variable substitution: `${VAR_NAME}`
- Default to development environment if not specified
- Log loaded configuration (redact sensitive values)

## Configuration Structure

```yaml
server:
  host: 0.0.0.0
  port: 3000

neo4j:
  uri: bolt://localhost:7687
  password: ${NEO4J_PASSWORD}

embedding:
  api_key: ${OPENROUTER_API_KEY}
  model: openai/text-embedding-3-small
```