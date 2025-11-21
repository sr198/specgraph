"""
Validation Utilities - Phase 1
Input validation and sanitization functions
Spec reference: phase-1-core-infrastructure.md:252-255
"""

import re
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ValidationError


def validate_spec_node_id(node_id: str) -> bool:
    """
    Validate spec node ID format.
    Format: {type}-{kebab-case-name}-v{version}
    Example: feature-bulk-assign-v1
    """
    pattern = r'^[a-z0-9-]+-v\d+$'
    return bool(re.match(pattern, node_id))


def validate_markdown_content(content: str, max_length: int = 50000) -> tuple[bool, Optional[str]]:
    """
    Validate markdown content.

    Args:
        content: Markdown text
        max_length: Maximum allowed length

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not content or not content.strip():
        return False, "Content cannot be empty"

    if len(content) > max_length:
        return False, f"Content exceeds maximum length of {max_length} characters"

    return True, None


def sanitize_cypher_param(value: Any) -> Any:
    """
    Sanitize parameters for Cypher queries to prevent injection.
    Neo4j driver handles parameterization, but this provides extra validation.
    """
    if isinstance(value, str):
        # Remove any potential Cypher injection patterns
        # This is belt-and-suspenders; Neo4j's parameterization is the primary defense
        dangerous_patterns = [';', 'MATCH', 'CREATE', 'DELETE', 'SET', 'RETURN']
        for pattern in dangerous_patterns:
            if pattern.upper() in value.upper():
                # Just log a warning; parameterization will handle it
                from ..utils.logger import get_logger
                logger = get_logger(__name__)
                logger.warning(f"Potentially dangerous pattern in input: {pattern}")

    return value


def validate_pydantic_model(
    model_class: type[BaseModel], data: Dict[str, Any]
) -> tuple[bool, Optional[BaseModel], Optional[List[str]]]:
    """
    Validate data against a Pydantic model.

    Args:
        model_class: Pydantic model class
        data: Data to validate

    Returns:
        Tuple of (is_valid, model_instance, error_messages)
    """
    try:
        instance = model_class(**data)
        return True, instance, None
    except ValidationError as e:
        errors = [f"{err['loc'][0]}: {err['msg']}" for err in e.errors()]
        return False, None, errors


def validate_embedding_vector(embedding: List[float], expected_dim: int = 1536) -> bool:
    """Validate embedding vector dimensions"""
    if not isinstance(embedding, list):
        return False

    if len(embedding) != expected_dim:
        return False

    if not all(isinstance(x, (int, float)) for x in embedding):
        return False

    return True