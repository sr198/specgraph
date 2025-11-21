"""
Configuration Service - Phase 1
Hierarchical configuration management with YAML files and environment variable substitution.
Spec reference: phase-1-core-infrastructure.md:159-175
"""

import os
import re
import json
from pathlib import Path
from typing import Any, Dict, Optional
import yaml
from jsonschema import validate, ValidationError as JsonValidationError
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings


class ServerConfig(BaseModel):
    """Server configuration"""
    host: str = "0.0.0.0"
    port: int = 3000
    cors_enabled: bool = True
    api_prefix: str = "/api/v1"
    debug: bool = False


class Neo4jConfig(BaseModel):
    """Neo4j database configuration"""
    uri: str
    username: str
    password: str
    database: str = "neo4j"
    max_connection_pool_size: int = 50
    connection_timeout: int = 30


class EmbeddingConfig(BaseModel):
    """Embedding service configuration"""
    provider: str = "openrouter"
    api_key: str
    model: str = "openai/text-embedding-3-small"
    dimensions: int = 1536
    batch_size: int = 10
    timeout: int = 30
    cache_enabled: bool = False
    max_retries: int = 3
    retry_delay: int = 1


class LoggingConfig(BaseModel):
    """Logging configuration"""
    level: str = "INFO"
    format: str = "json"
    include_timestamp: bool = True
    include_request_id: bool = True


class SecurityConfig(BaseModel):
    """Security configuration"""
    api_key_header: str = "X-API-Key"
    api_keys: list = Field(default_factory=list)
    enable_cors: bool = True
    cors_origins: list = Field(default_factory=list)


class SDDConfig(BaseModel):
    """SDD schema configuration"""
    node_types: list = Field(default_factory=lambda: [
        "ProjectContext", "ArchitectureDecision", "DomainConcept",
        "DataContract", "Standard", "FeatureSpec"
    ])
    relationship_types: list = Field(default_factory=lambda: [
        "REFERENCES", "CONFORMS_TO", "USES_CONTRACT",
        "PART_OF", "SUPERSEDES", "IMPACTS"
    ])
    valid_statuses: list = Field(default_factory=lambda: [
        "draft", "approved", "implemented", "deprecated"
    ])
    id_pattern: str = r"^[a-z0-9-]+-v\d+$"
    max_content_length: int = 50000
    require_embedding_for_approval: bool = True


class PerformanceConfig(BaseModel):
    """Performance configuration"""
    api_timeout: int = 30
    max_concurrent_embeddings: int = 5
    context_token_budget: int = 50000
    cache_ttl: int = 3600


class FeaturesConfig(BaseModel):
    """Feature flags"""
    semantic_search: bool = True
    relationship_validation: bool = True
    auto_embedding_generation: bool = True
    strict_schema_validation: bool = True


class Config(BaseModel):
    """Main configuration container"""
    server: ServerConfig
    neo4j: Neo4jConfig
    embedding: EmbeddingConfig
    logging: LoggingConfig
    security: SecurityConfig
    sdd: SDDConfig
    performance: PerformanceConfig = Field(default_factory=PerformanceConfig)
    features: FeaturesConfig = Field(default_factory=FeaturesConfig)


class ConfigService:
    """
    Configuration service that loads and merges configuration from multiple sources.

    Loading order (later overrides earlier):
    1. config/defaults.yaml
    2. config/{environment}.yaml
    3. Environment variables
    """

    def __init__(self, config_dir: Optional[Path] = None, environment: Optional[str] = None):
        self.config_dir = config_dir or Path(__file__).parent.parent.parent / "config"
        self.environment = environment or os.getenv("ENVIRONMENT", "development")
        self._config: Optional[Config] = None
        self._raw_config: Dict[str, Any] = {}

    def load(self) -> Config:
        """Load and validate configuration from all sources"""
        # Step 1: Load defaults
        defaults = self._load_yaml_file(self.config_dir / "defaults.yaml")

        # Step 2: Load environment-specific config
        env_config_file = self.config_dir / f"{self.environment}.yaml"
        env_config = self._load_yaml_file(env_config_file) if env_config_file.exists() else {}

        # Step 3: Merge configurations
        merged = self._deep_merge(defaults, env_config)

        # Step 4: Substitute environment variables
        merged = self._substitute_env_vars(merged)

        # Step 5: Validate against schema (optional, for extra validation)
        self._validate_schema(merged)

        # Step 6: Create typed config object
        self._raw_config = merged
        self._config = Config(**merged)

        return self._config

    def get(self) -> Config:
        """Get loaded configuration (loads if not already loaded)"""
        if self._config is None:
            self.load()
        return self._config

    def _load_yaml_file(self, file_path: Path) -> Dict[str, Any]:
        """Load YAML file"""
        try:
            with open(file_path, 'r') as f:
                return yaml.safe_load(f) or {}
        except FileNotFoundError:
            raise FileNotFoundError(f"Configuration file not found: {file_path}")
        except yaml.YAMLError as e:
            raise ValueError(f"Invalid YAML in {file_path}: {e}")

    def _deep_merge(self, base: Dict, override: Dict) -> Dict:
        """Deep merge two dictionaries, with override taking precedence"""
        result = base.copy()

        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value

        return result

    def _substitute_env_vars(self, config: Any) -> Any:
        """
        Recursively substitute environment variables in configuration.
        Format: ${VAR_NAME} or ${VAR_NAME:default_value}
        """
        if isinstance(config, dict):
            return {k: self._substitute_env_vars(v) for k, v in config.items()}
        elif isinstance(config, list):
            return [self._substitute_env_vars(item) for item in config]
        elif isinstance(config, str):
            # Pattern: ${VAR_NAME} or ${VAR_NAME:default}
            pattern = r'\$\{([^}:]+)(?::([^}]*))?\}'

            def replace_var(match):
                var_name = match.group(1)
                default_value = match.group(2) if match.group(2) is not None else None
                value = os.getenv(var_name, default_value)

                if value is None:
                    raise ValueError(
                        f"Environment variable '{var_name}' not set and no default provided"
                    )
                return value

            return re.sub(pattern, replace_var, config)
        else:
            return config

    def _validate_schema(self, config: Dict[str, Any]) -> None:
        """Validate configuration against JSON schema"""
        schema_file = self.config_dir / "schema.json"

        if not schema_file.exists():
            # Schema validation is optional if schema file doesn't exist
            return

        try:
            with open(schema_file, 'r') as f:
                schema = json.load(f)

            validate(instance=config, schema=schema)
        except JsonValidationError as e:
            raise ValueError(f"Configuration validation failed: {e.message}")
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON schema file: {e}")


# Global configuration instance
_config_service: Optional[ConfigService] = None


def get_config_service() -> ConfigService:
    """Get or create global configuration service instance"""
    global _config_service
    if _config_service is None:
        _config_service = ConfigService()
    return _config_service


def get_config() -> Config:
    """Get loaded configuration"""
    return get_config_service().get()