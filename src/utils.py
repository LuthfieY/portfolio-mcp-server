"""
Shared utilities for Portfolio MCP Server.
"""

import logging
import sys
from functools import wraps
from typing import Any, Callable, TypeVar, ParamSpec

# Type hints for decorators
P = ParamSpec('P')
T = TypeVar('T')


def setup_logging(debug: bool = False) -> logging.Logger:
    """
    Set up logging configuration for the MCP server.
    
    Args:
        debug: Enable debug-level logging
        
    Returns:
        Configured logger instance
    """
    level = logging.DEBUG if debug else logging.INFO
    
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stderr)  # MCP uses stderr for logging
        ]
    )
    
    logger = logging.getLogger("portfolio-mcp-server")
    logger.setLevel(level)
    
    return logger


def handle_errors(logger: logging.Logger) -> Callable[[Callable[P, T]], Callable[P, T]]:
    """
    Decorator to handle and log errors in MCP handlers.
    
    Args:
        logger: Logger instance to use for error logging
        
    Returns:
        Decorated function with error handling
    """
    def decorator(func: Callable[P, T]) -> Callable[P, T]:
        @wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                logger.error(f"Error in {func.__name__}: {str(e)}", exc_info=True)
                raise
        return wrapper
    return decorator


def sanitize_dict(data: dict[str, Any], max_length: int = 1000) -> dict[str, Any]:
    """
    Sanitize dictionary for safe logging/display.
    Truncates long strings and removes sensitive keys.
    
    Args:
        data: Dictionary to sanitize
        max_length: Maximum string length
        
    Returns:
        Sanitized dictionary
    """
    sensitive_keys = {"password", "token", "secret", "api_key", "credential"}
    sanitized = {}
    
    for key, value in data.items():
        # Hide sensitive values
        if any(sensitive in key.lower() for sensitive in sensitive_keys):
            sanitized[key] = "***REDACTED***"
        # Truncate long strings
        elif isinstance(value, str) and len(value) > max_length:
            sanitized[key] = value[:max_length] + "..."
        # Recursively sanitize nested dicts
        elif isinstance(value, dict):
            sanitized[key] = sanitize_dict(value, max_length)
        else:
            sanitized[key] = value
    
    return sanitized


def format_response(success: bool, data: Any = None, error: str = None) -> dict[str, Any]:
    """
    Format a consistent response structure for MCP tools.
    
    Args:
        success: Whether the operation succeeded
        data: Data to return (if successful)
        error: Error message (if failed)
        
    Returns:
        Formatted response dictionary
    """
    response = {"success": success}
    
    if success and data is not None:
        response["data"] = data
    
    if not success and error:
        response["error"] = error
    
    return response


class ConnectionManager:
    """Manages reusable connections to avoid repeated authentication."""
    
    def __init__(self):
        self._connections: dict[str, Any] = {}
    
    def get(self, key: str) -> Any | None:
        """Get a cached connection."""
        return self._connections.get(key)
    
    def set(self, key: str, connection: Any) -> None:
        """Cache a connection."""
        self._connections[key] = connection
    
    def clear(self, key: str = None) -> None:
        """Clear a specific connection or all connections."""
        if key:
            self._connections.pop(key, None)
        else:
            self._connections.clear()


# Global connection manager instance
connection_manager = ConnectionManager()
