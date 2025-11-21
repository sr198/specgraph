---
id: adr-2-openrouter-embeddings-v1
type: ArchitectureDecision
status: approved
version: 1.0.0
author: system@specgraph.dev
metadata:
  tags: [architecture, embeddings, api]
references:
  - project-specgraph-v1
  - feature-semantic-search-v1
---

# ADR-002: Use OpenRouter for Embeddings

**Status:** Approved
**Date:** 2025-01-21

## Context

Need semantic search over specifications. This requires generating vector embeddings for all spec content. Must choose an embedding provider that is cost-effective, reliable, and provides good quality embeddings.

## Decision

Use OpenRouter's embedding models (specifically `openai/text-embedding-3-small`) for generating 1536-dimensional vectors.

## Rationale

**Cost-Effective:**
- OpenRouter: ~$0.0001 per 1K tokens
- Much cheaper than direct OpenAI API
- Unified billing across multiple providers

**Quality:**
- text-embedding-3-small provides strong semantic understanding
- 1536 dimensions balance between quality and storage
- Proven performance on retrieval tasks

**Operational:**
- No infrastructure to maintain (vs. self-hosted models)
- Standard REST API
- Can easily swap models if needed
- Built-in rate limiting and retry logic

## Alternatives Considered

**1. Direct OpenAI API**
- ❌ More expensive (~$0.00013 per 1K tokens)
- ✓ Slightly lower latency
- ✓ Official provider

**2. Voyage AI**
- ✓ Optimized for retrieval tasks
- ❌ Higher cost
- ❌ Less flexible (single provider)

**3. Self-Hosted (sentence-transformers)**
- ✓ No per-request cost
- ❌ Infrastructure overhead
- ❌ Lower quality embeddings
- ❌ GPU requirements for reasonable speed

**4. Cohere Embed**
- ✓ Good quality
- ❌ Higher cost
- ❌ Different dimension sizes complicate migration

## Consequences

**Positive:**
- Low operational cost (~$5-20/month for typical usage)
- Easy to switch providers via OpenRouter
- No infrastructure management
- Proven reliability

**Negative:**
- External API dependency (requires internet)
- Latency depends on OpenRouter availability
- Need to handle API errors and retries
- Embedding quality tied to chosen model

## Implementation Notes

- Implement retry logic (3 attempts with exponential backoff)
- Cache embeddings to avoid regenerating unchanged content
- Set timeout to 30 seconds (typical response: 1-3 seconds)
- Monitor embedding generation time and costs
- Plan migration path if switching models (re-embed all content)

## Performance Targets

- Embedding generation: <5 seconds per node (p95)
- Batch processing: 10 nodes concurrently
- Cache hit rate: >70% in steady state
- Monthly cost: <$50 for 10K nodes