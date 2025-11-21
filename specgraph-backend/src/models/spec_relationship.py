"""
SpecRelationship Model - Phase 1
Domain model representing relationships between spec nodes
Spec reference: phase-1-core-infrastructure.md:290-301
"""

from datetime import datetime
from typing import Optional, Any, Dict
from enum import Enum
from pydantic import BaseModel, Field, field_validator


class RelationshipType(str, Enum):
    """Types of relationships between spec nodes"""
    REFERENCES = "REFERENCES"  # Generic reference to another spec
    CONFORMS_TO = "CONFORMS_TO"  # Conforms to a Standard
    USES_CONTRACT = "USES_CONTRACT"  # Uses a DataContract
    PART_OF = "PART_OF"  # Part of a parent concept/context
    SUPERSEDES = "SUPERSEDES"  # Replaces an older version
    IMPACTS = "IMPACTS"  # Affects another spec (change propagation)


class SpecRelationship(BaseModel):
    """
    Represents a relationship between two spec nodes

    Attributes:
        type: Type of relationship
        from_node_id: Source node ID
        to_node_id: Target node ID
        reason: Explanation for the relationship
        confidence: Confidence score (0.0-1.0) for AI-inferred relationships
        created_at: Creation timestamp
        created_by: Creator (user or "system" for AI-inferred)

    Invariants:
        - No self-references (from_node_id ≠ to_node_id)
        - Confidence required if created_by = "system"
        - No cycles in PART_OF relationships (enforced at service level)
    """

    type: RelationshipType = Field(..., description="Relationship type")
    from_node_id: str = Field(..., description="Source node ID")
    to_node_id: str = Field(..., description="Target node ID")
    reason: str = Field(..., description="Explanation for relationship")
    confidence: Optional[float] = Field(
        None,
        ge=0.0,
        le=1.0,
        description="Confidence score for AI-inferred relationships"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Creation timestamp"
    )
    created_by: str = Field(..., description="Creator (user or 'system')")

    @field_validator('from_node_id', 'to_node_id')
    @classmethod
    def validate_node_ids(cls, v: str) -> str:
        """Validate node ID format"""
        if not v or not v.strip():
            raise ValueError("Node ID cannot be empty")
        return v

    def model_post_init(self, __context: Any) -> None:
        """Post-initialization validation"""
        # Invariant: No self-references
        if self.from_node_id == self.to_node_id:
            raise ValueError(
                f"Self-reference not allowed: {self.from_node_id} cannot reference itself"
            )

        # Invariant: Confidence required for system-created relationships
        if self.created_by == "system" and self.confidence is None:
            raise ValueError(
                "Confidence score required for system-inferred relationships"
            )

    def to_neo4j_properties(self) -> Dict[str, Any]:
        """Convert to Neo4j relationship properties"""
        props = {
            "reason": self.reason,
            "created_at": self.created_at.isoformat(),
            "created_by": self.created_by,
        }

        if self.confidence is not None:
            props["confidence"] = self.confidence

        return props

    @classmethod
    def from_neo4j_relationship(
        cls,
        rel_type: str,
        from_node_id: str,
        to_node_id: str,
        properties: Dict[str, Any],
    ) -> "SpecRelationship":
        """Create SpecRelationship from Neo4j relationship data"""
        return cls(
            type=RelationshipType(rel_type),
            from_node_id=from_node_id,
            to_node_id=to_node_id,
            reason=properties["reason"],
            confidence=properties.get("confidence"),
            created_at=datetime.fromisoformat(
                properties["created_at"].replace("Z", "+00:00")
            )
            if isinstance(properties["created_at"], str)
            else properties["created_at"],
            created_by=properties["created_by"],
        )

    class Config:
        json_schema_extra = {
            "example": {
                "type": "REFERENCES",
                "from_node_id": "feature-bulk-assign-v1",
                "to_node_id": "domain-support-v1",
                "reason": "Primary domain for this feature",
                "created_by": "dev@example.com",
            }
        }


class CreateRelationshipRequest(BaseModel):
    """Request model for creating a relationship"""
    type: RelationshipType
    target_id: str = Field(..., description="Target node ID")
    reason: str = Field(..., description="Explanation for relationship")
    confidence: Optional[float] = Field(
        None,
        ge=0.0,
        le=1.0,
        description="Confidence score (for system-inferred relationships)"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "type": "REFERENCES",
                "target_id": "domain-support-v1",
                "reason": "Primary domain for this feature",
            }
        }