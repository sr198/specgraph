"""
FastAPI Server - Phase 1
Main application entry point
Spec reference: phase-1-core-infrastructure.md:92-109
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from datetime import datetime

from ..services.config_service import get_config
from ..services.neo4j_service import get_neo4j_service
from ..utils.logger import setup_logging, get_logger
from .middleware.request_id import RequestIDMiddleware

# Import routers
from .routes import nodes, search

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler"""
    # Startup
    logger.info("Starting SpecGraph Backend API")

    # Load configuration
    config = get_config()
    logger.info(f"Configuration loaded for environment: {config.server.debug and 'development' or 'production'}")

    # Initialize Neo4j connection and schema
    try:
        neo4j_service = get_neo4j_service(config.neo4j)
        logger.info("Neo4j service initialized")
    except Exception as e:
        logger.error(f"Failed to initialize Neo4j service: {e}")
        raise

    yield

    # Shutdown
    logger.info("Shutting down SpecGraph Backend API")
    neo4j_service = get_neo4j_service()
    neo4j_service.close()


# Create FastAPI application
app = FastAPI(
    title="SpecGraph Backend API",
    description="Phase 1: Core Infrastructure for Specification-Driven Development Platform",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Initialize logging (do this before creating app to ensure early logs are captured)
config = get_config()
setup_logging(
    level=config.logging.level,
    format_type=config.logging.format,
    include_timestamp=config.logging.include_timestamp,
    include_request_id=config.logging.include_request_id,
)

# Add middleware
app.add_middleware(RequestIDMiddleware)

# CORS middleware
if config.server.cors_enabled:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.security.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    logger.info(f"CORS enabled for origins: {config.security.cors_origins}")


# Exception handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors"""
    errors = []
    for error in exc.errors():
        errors.append({
            "field": ".".join(str(x) for x in error["loc"]),
            "message": error["msg"],
            "type": error["type"],
        })

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "error": "Validation failed",
            "details": errors,
            "request_id": getattr(request.state, "request_id", None),
            "timestamp": datetime.utcnow().isoformat() + "Z",
        },
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)

    # Don't expose internal details in production
    detail = str(exc) if config.server.debug else "Internal server error"

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal server error",
            "details": detail,
            "request_id": getattr(request.state, "request_id", None),
            "timestamp": datetime.utcnow().isoformat() + "Z",
        },
    )


# Health check endpoint
@app.get(
    f"{config.server.api_prefix}/health",
    tags=["Health"],
    response_model=dict,
    summary="Health check",
    description="Check if the service is running and can connect to dependencies",
)
async def health_check():
    """
    Health check endpoint.
    Returns service status and dependency health.
    """
    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "service": "specgraph-backend",
        "version": "0.1.0",
        "dependencies": {},
    }

    # Check Neo4j connectivity
    try:
        neo4j_service = get_neo4j_service()
        # Simple connectivity test
        with neo4j_service.get_session() as session:
            result = session.run("RETURN 1 as health")
            if result.single()["health"] == 1:
                health_status["dependencies"]["neo4j"] = "healthy"
            else:
                health_status["dependencies"]["neo4j"] = "unhealthy"
                health_status["status"] = "degraded"
    except Exception as e:
        logger.error(f"Neo4j health check failed: {e}")
        health_status["dependencies"]["neo4j"] = f"unhealthy: {str(e)}"
        health_status["status"] = "unhealthy"

    return health_status


# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """Root endpoint with API information"""
    return {
        "service": "SpecGraph Backend API",
        "version": "0.1.0",
        "phase": "Phase 1: Core Infrastructure",
        "docs": "/docs",
        "health": f"{config.server.api_prefix}/health",
    }


# Include routers
app.include_router(nodes.router, prefix=config.server.api_prefix, tags=["Spec Nodes"])
app.include_router(search.router, prefix=config.server.api_prefix, tags=["Search"])


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.api.server:app",
        host=config.server.host,
        port=config.server.port,
        reload=config.server.debug,
        log_level=config.logging.level.lower(),
    )