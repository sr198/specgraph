"""
Authentication Middleware - Phase 1
Simple API key-based authentication
Spec reference: phase-1-core-infrastructure.md:237-240
"""

from typing import Optional, List
from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader
from passlib.hash import bcrypt

from ...services.config_service import get_config
from ...utils.logger import get_logger

logger = get_logger(__name__)

# API key header configuration
api_key_header_scheme = APIKeyHeader(name="X-API-Key", auto_error=False)


class AuthService:
    """Service for API key authentication"""

    def __init__(self):
        config = get_config()
        self.api_key_header = config.security.api_key_header
        self.api_keys = config.security.api_keys

    def verify_api_key(self, api_key: str) -> Optional[dict]:
        """
        Verify API key and return associated permissions.

        Args:
            api_key: API key from request header

        Returns:
            Dict with key_id and permissions if valid, None otherwise
        """
        if not api_key:
            return None

        # Check against configured API keys
        for key_config in self.api_keys:
            key_hash = key_config.get("key_hash", "")
            key_id = key_config.get("key_id", "")
            permissions = key_config.get("permissions", [])

            # Skip placeholder hashes (development only)
            if "placeholder" in key_hash.lower():
                logger.warning(f"Using placeholder API key hash for {key_id} (dev only)")
                if api_key == f"dev-{key_id}":  # Simple dev key format
                    return {"key_id": key_id, "permissions": permissions}
                continue

            # Verify using bcrypt
            try:
                if bcrypt.verify(api_key, key_hash):
                    logger.info(f"API key verified: {key_id}")
                    return {"key_id": key_id, "permissions": permissions}
            except Exception as e:
                logger.error(f"Error verifying API key: {e}")
                continue

        logger.warning("Invalid API key provided")
        return None

    def check_permission(self, key_info: dict, required_permission: str) -> bool:
        """
        Check if API key has required permission.

        Args:
            key_info: Key info from verify_api_key
            required_permission: Required permission (e.g., 'read', 'write')

        Returns:
            True if permission granted, False otherwise
        """
        permissions = key_info.get("permissions", [])

        # 'admin' permission grants all access
        if "admin" in permissions:
            return True

        return required_permission in permissions


# Global auth service instance
_auth_service: Optional[AuthService] = None


def get_auth_service() -> AuthService:
    """Get or create global auth service instance"""
    global _auth_service
    if _auth_service is None:
        _auth_service = AuthService()
    return _auth_service


async def verify_api_key(
    api_key: Optional[str] = Security(api_key_header_scheme),
) -> dict:
    """
    FastAPI dependency for API key verification.

    Returns:
        Dict with key_id and permissions

    Raises:
        HTTPException: If API key is invalid or missing
    """
    if not api_key:
        logger.warning("API key missing from request")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key required. Include X-API-Key header.",
            headers={"WWW-Authenticate": "ApiKey"},
        )

    auth_service = get_auth_service()
    key_info = auth_service.verify_api_key(api_key)

    if not key_info:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
            headers={"WWW-Authenticate": "ApiKey"},
        )

    return key_info


async def verify_write_permission(
    key_info: dict = Security(verify_api_key),
) -> dict:
    """
    FastAPI dependency for write permission verification.

    Returns:
        Dict with key_id and permissions

    Raises:
        HTTPException: If write permission not granted
    """
    auth_service = get_auth_service()

    if not auth_service.check_permission(key_info, "write"):
        logger.warning(f"Write permission denied for key: {key_info.get('key_id')}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Write permission required",
        )

    return key_info


async def verify_read_permission(
    key_info: dict = Security(verify_api_key),
) -> dict:
    """
    FastAPI dependency for read permission verification.

    Returns:
        Dict with key_id and permissions

    Raises:
        HTTPException: If read permission not granted
    """
    auth_service = get_auth_service()

    if not auth_service.check_permission(key_info, "read"):
        logger.warning(f"Read permission denied for key: {key_info.get('key_id')}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Read permission required",
        )

    return key_info