"""
Neo4j Service - Phase 1
Handles all Knowledge Graph database operations
Spec reference: phase-1-core-infrastructure.md:110-137, 473-517
"""

from typing import List, Optional, Dict, Any
from neo4j import GraphDatabase, Driver, Session, exceptions as neo4j_exceptions
from contextlib import contextmanager

from ..models.spec_node import SpecNode, NodeType, NodeStatus
from ..models.spec_relationship import SpecRelationship, RelationshipType
from ..services.config_service import Neo4jConfig
from ..utils.logger import get_logger

logger = get_logger(__name__)


class Neo4jService:
    """
    Service for interacting with Neo4j knowledge graph database.

    Responsibilities:
    - Manage database connection
    - Initialize schema (constraints, indexes)
    - CRUD operations on spec nodes
    - Manage relationships between nodes
    - Execute vector similarity searches
    """

    def __init__(self, config: Neo4jConfig):
        self.config = config
        self._driver: Optional[Driver] = None

    def connect(self) -> None:
        """Establish connection to Neo4j database"""
        try:
            self._driver = GraphDatabase.driver(
                self.config.uri,
                auth=(self.config.username, self.config.password),
                max_connection_pool_size=self.config.max_connection_pool_size,
                connection_timeout=self.config.connection_timeout,
            )
            # Verify connectivity
            self._driver.verify_connectivity()
            logger.info(f"Connected to Neo4j at {self.config.uri}")
        except Exception as e:
            logger.error(f"Failed to connect to Neo4j: {e}")
            raise

    def close(self) -> None:
        """Close database connection"""
        if self._driver:
            self._driver.close()
            logger.info("Neo4j connection closed")

    @contextmanager
    def get_session(self) -> Session:
        """Context manager for Neo4j sessions"""
        if not self._driver:
            raise RuntimeError("Neo4j driver not connected. Call connect() first.")

        session = self._driver.session(database=self.config.database)
        try:
            yield session
        finally:
            session.close()

    def initialize_schema(self) -> None:
        """
        Initialize Neo4j schema with constraints and indexes.
        Spec reference: phase-1-core-infrastructure.md:121-137
        """
        logger.info("Initializing Neo4j schema...")

        with self.get_session() as session:
            # Create unique constraint on SpecNode.id
            session.run(
                "CREATE CONSTRAINT spec_node_id IF NOT EXISTS "
                "FOR (n:SpecNode) REQUIRE n.id IS UNIQUE"
            )
            logger.info("Created constraint: spec_node_id")

            # Create indexes for performance
            session.run(
                "CREATE INDEX spec_type IF NOT EXISTS "
                "FOR (n:SpecNode) ON (n.type)"
            )
            logger.info("Created index: spec_type")

            session.run(
                "CREATE INDEX spec_status IF NOT EXISTS "
                "FOR (n:SpecNode) ON (n.status)"
            )
            logger.info("Created index: spec_status")

            # Create vector index for embeddings
            try:
                session.run(
                    """
                    CALL db.index.vector.createNodeIndex(
                        'spec_embeddings',
                        'SpecNode',
                        'content_embedding',
                        1536,
                        'cosine'
                    )
                    """
                )
                logger.info("Created vector index: spec_embeddings")
            except neo4j_exceptions.ClientError as e:
                if "already exists" in str(e).lower():
                    logger.info("Vector index spec_embeddings already exists")
                else:
                    raise

        logger.info("Schema initialization complete")

    # ===== Node CRUD Operations =====

    def create_node(self, node: SpecNode) -> SpecNode:
        """
        Create a spec node in the knowledge graph.
        Spec reference: phase-1-core-infrastructure.md:476-490
        """
        with self.get_session() as session:
            result = session.run(
                """
                CREATE (n:SpecNode $props)
                RETURN n
                """,
                props=node.to_neo4j_properties(),
            )

            record = result.single()
            if not record:
                raise RuntimeError(f"Failed to create node: {node.id}")

            logger.info(f"Created node: {node.id} (type: {node.type.value})")
            return node

    def get_node(self, node_id: str) -> Optional[SpecNode]:
        """Retrieve a spec node by ID"""
        with self.get_session() as session:
            result = session.run(
                """
                MATCH (n:SpecNode {id: $id})
                RETURN n
                """,
                id=node_id,
            )

            record = result.single()
            if not record:
                return None

            node_data = dict(record["n"])
            return SpecNode.from_neo4j_node(node_data)

    def update_node(
        self,
        node_id: str,
        content: Optional[str] = None,
        status: Optional[NodeStatus] = None,
        version: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        content_embedding: Optional[List[float]] = None,
    ) -> Optional[SpecNode]:
        """Update a spec node"""
        # Build update properties
        update_props: Dict[str, Any] = {}
        if content is not None:
            update_props["content"] = content
        if status is not None:
            update_props["status"] = status.value
        if version is not None:
            update_props["version"] = version
        if metadata is not None:
            update_props["metadata"] = metadata
        if content_embedding is not None:
            update_props["content_embedding"] = content_embedding

        if not update_props:
            # No updates requested
            return self.get_node(node_id)

        # Always update timestamp
        from datetime import datetime
        update_props["updated_at"] = datetime.utcnow().isoformat()

        with self.get_session() as session:
            result = session.run(
                """
                MATCH (n:SpecNode {id: $id})
                SET n += $props
                RETURN n
                """,
                id=node_id,
                props=update_props,
            )

            record = result.single()
            if not record:
                return None

            node_data = dict(record["n"])
            logger.info(f"Updated node: {node_id}")
            return SpecNode.from_neo4j_node(node_data)

    def delete_node(self, node_id: str) -> bool:
        """Delete a spec node and all its relationships"""
        with self.get_session() as session:
            result = session.run(
                """
                MATCH (n:SpecNode {id: $id})
                DETACH DELETE n
                RETURN count(n) as deleted_count
                """,
                id=node_id,
            )

            record = result.single()
            deleted = record["deleted_count"] > 0

            if deleted:
                logger.info(f"Deleted node: {node_id}")
            else:
                logger.warning(f"Node not found for deletion: {node_id}")

            return deleted

    # ===== Relationship Operations =====

    def create_relationship(
        self,
        from_node_id: str,
        to_node_id: str,
        relationship: SpecRelationship,
    ) -> SpecRelationship:
        """
        Create a relationship between two nodes.
        Spec reference: phase-1-core-infrastructure.md:493-503
        """
        with self.get_session() as session:
            # Verify both nodes exist
            result = session.run(
                """
                MATCH (from:SpecNode {id: $from_id})
                MATCH (to:SpecNode {id: $to_id})
                RETURN from, to
                """,
                from_id=from_node_id,
                to_id=to_node_id,
            )

            if not result.single():
                raise ValueError(
                    f"One or both nodes not found: {from_node_id}, {to_node_id}"
                )

            # Create relationship
            rel_type = relationship.type.value
            result = session.run(
                f"""
                MATCH (from:SpecNode {{id: $from_id}})
                MATCH (to:SpecNode {{id: $to_id}})
                CREATE (from)-[r:{rel_type} $props]->(to)
                RETURN r
                """,
                from_id=from_node_id,
                to_id=to_node_id,
                props=relationship.to_neo4j_properties(),
            )

            if not result.single():
                raise RuntimeError(
                    f"Failed to create relationship: {from_node_id} -> {to_node_id}"
                )

            logger.info(
                f"Created relationship: {from_node_id} -{rel_type}-> {to_node_id}"
            )
            return relationship

    def get_node_relationships(
        self, node_id: str, direction: str = "both"
    ) -> List[SpecRelationship]:
        """
        Get all relationships for a node

        Args:
            node_id: Node ID
            direction: 'outgoing', 'incoming', or 'both'
        """
        direction_pattern = {
            "outgoing": "(n)-[r]->",
            "incoming": "(n)<-[r]-",
            "both": "(n)-[r]-",
        }

        pattern = direction_pattern.get(direction, "(n)-[r]-")

        with self.get_session() as session:
            result = session.run(
                f"""
                MATCH {pattern}(other:SpecNode)
                WHERE n.id = $id
                RETURN type(r) as rel_type, n.id as from_id, other.id as to_id, properties(r) as props
                """,
                id=node_id,
            )

            relationships = []
            for record in result:
                # Determine actual direction based on which node is 'n'
                if direction == "incoming":
                    from_id = record["to_id"]
                    to_id = record["from_id"]
                else:
                    from_id = record["from_id"]
                    to_id = record["to_id"]

                rel = SpecRelationship.from_neo4j_relationship(
                    rel_type=record["rel_type"],
                    from_node_id=from_id,
                    to_node_id=to_id,
                    properties=record["props"],
                )
                relationships.append(rel)

            return relationships

    # ===== Search Operations =====

    def vector_search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        node_types: Optional[List[NodeType]] = None,
        min_similarity: float = 0.0,
    ) -> List[Dict[str, Any]]:
        """
        Perform vector similarity search.
        Spec reference: phase-1-core-infrastructure.md:506-517
        """
        with self.get_session() as session:
            # Build type filter
            type_filter = ""
            if node_types:
                type_values = [t.value for t in node_types]
                type_filter = "AND node.type IN $node_types"

            result = session.run(
                f"""
                CALL db.index.vector.queryNodes(
                    'spec_embeddings',
                    $top_k,
                    $query_embedding
                )
                YIELD node, score
                WHERE score >= $min_similarity {type_filter}
                RETURN node, score
                ORDER BY score DESC
                """,
                top_k=top_k,
                query_embedding=query_embedding,
                min_similarity=min_similarity,
                node_types=[t.value for t in node_types] if node_types else [],
            )

            results = []
            for record in result:
                node_data = dict(record["node"])
                results.append({
                    "node": SpecNode.from_neo4j_node(node_data),
                    "similarity_score": record["score"],
                })

            logger.info(f"Vector search returned {len(results)} results")
            return results

    def search_by_type(
        self, node_type: NodeType, status: Optional[NodeStatus] = None, limit: int = 100
    ) -> List[SpecNode]:
        """Search nodes by type and optionally status"""
        with self.get_session() as session:
            status_filter = "AND n.status = $status" if status else ""

            result = session.run(
                f"""
                MATCH (n:SpecNode)
                WHERE n.type = $type {status_filter}
                RETURN n
                LIMIT $limit
                """,
                type=node_type.value,
                status=status.value if status else None,
                limit=limit,
            )

            nodes = []
            for record in result:
                node_data = dict(record["n"])
                nodes.append(SpecNode.from_neo4j_node(node_data))

            return nodes


# Global service instance
_neo4j_service: Optional[Neo4jService] = None


def get_neo4j_service(config: Optional[Neo4jConfig] = None) -> Neo4jService:
    """Get or create global Neo4j service instance"""
    global _neo4j_service

    if _neo4j_service is None:
        if config is None:
            from .config_service import get_config
            config = get_config().neo4j

        _neo4j_service = Neo4jService(config)
        _neo4j_service.connect()
        _neo4j_service.initialize_schema()

    return _neo4j_service