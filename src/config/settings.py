"""
Configuration management for Portfolio MCP Server.
Loads and validates environment variables for all connectors.
"""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from typing import Literal

# Get the absolute path to the .env file (project root)
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
_ENV_FILE = _PROJECT_ROOT / '.env'


class Settings(BaseSettings):
    """Main configuration class for the MCP server."""
    
    # ==========================================
    # MCP Server Settings
    # ==========================================
    mcp_server_name: str = Field(default="portfolio-mcp-server", alias="MCP_SERVER_NAME")
    mcp_server_version: str = Field(default="1.0.0", alias="MCP_SERVER_VERSION")
    mcp_debug: bool = Field(default=False, alias="MCP_DEBUG")
    
    # ==========================================
    # Portfolio API Settings
    # ==========================================
    portfolio_api_local: str = Field(default="http://localhost:8000", alias="PORTFOLIO_API_LOCAL")
    portfolio_api_staging: str = Field(
        default="https://staging.portofolio.luthfie.my.id/api", 
        alias="PORTFOLIO_API_STAGING"
    )
    portfolio_api_prod: str = Field(
        default="https://portofolio.luthfie.my.id/api", 
        alias="PORTFOLIO_API_PROD"
    )
    portfolio_api_username: str = Field(default="admin", alias="PORTFOLIO_API_USERNAME")
    portfolio_api_password: str = Field(default="", alias="PORTFOLIO_API_PASSWORD")
    portfolio_api_env: Literal["local", "staging", "prod"] = Field(
        default="local", 
        alias="PORTFOLIO_API_ENV"
    )
    
    # ==========================================
    # MongoDB Settings
    # ==========================================
    mongodb_local_uri: str = Field(
        default="mongodb://localhost:27017/portfolio", 
        alias="MONGODB_LOCAL_URI"
    )
    mongodb_dev_uri: str = Field(
        default="mongodb://localhost:27017/portfolio", 
        alias="MONGODB_DEV_URI"
    )
    mongodb_prod_uri: str = Field(default="", alias="MONGODB_PROD_URI")
    mongodb_env: Literal["local", "dev", "prod"] = Field(default="local", alias="MONGODB_ENV")
    mongodb_read_only: bool = Field(default=True, alias="MONGODB_READ_ONLY")
    
    # ==========================================
    # Jenkins Settings
    # ==========================================
    jenkins_url: str = Field(default="http://localhost:8080", alias="JENKINS_URL")
    jenkins_username: str = Field(default="", alias="JENKINS_USERNAME")
    jenkins_api_token: str = Field(default="", alias="JENKINS_API_TOKEN")
    
    # ==========================================
    # Qdrant Settings
    # ==========================================
    qdrant_local_url: str = Field(default="http://localhost:6334", alias="QDRANT_LOCAL_URL")
    qdrant_staging_url: str = Field(default="http://localhost:6333", alias="QDRANT_STAGING_URL")
    qdrant_api_key: str = Field(default="", alias="QDRANT_API_KEY")
    qdrant_env: Literal["local", "staging"] = Field(default="local", alias="QDRANT_ENV")
    
    # ==========================================
    # VPS SSH Configuration
    # ==========================================
    vps_ip: str = Field(default="", alias="VPS_IP")
    vps_user: str = Field(default="root", alias="VPS_USER")
    
    # ==========================================
    # Timeout Settings
    # ==========================================
    http_timeout: int = Field(default=30, alias="HTTP_TIMEOUT")
    db_timeout: int = Field(default=10, alias="DB_TIMEOUT")
    
    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding='utf-8',
        case_sensitive=False,
        extra='ignore'
    )
    
    # ==========================================
    # Helper Methods
    # ==========================================
    
    @property
    def portfolio_api_url(self) -> str:
        """Get the current Portfolio API URL based on environment."""
        if self.portfolio_api_env == "local":
            return self.portfolio_api_local
        elif self.portfolio_api_env == "staging":
            return self.portfolio_api_staging
        else:
            return self.portfolio_api_prod
    
    @property
    def mongodb_uri(self) -> str:
        """Get the current MongoDB URI based on environment."""
        if self.mongodb_env == "local":
            return self.mongodb_local_uri
        elif self.mongodb_env == "dev":
            return self.mongodb_dev_uri
        else:
            return self.mongodb_prod_uri or self.mongodb_local_uri
    
    @property
    def qdrant_url(self) -> str:
        """Get the current Qdrant URL based on environment."""
        if self.qdrant_env == "local":
            return self.qdrant_local_url
        else:
            return self.qdrant_staging_url
    
    @property
    def jenkins_enabled(self) -> bool:
        """Check if Jenkins is configured."""
        return bool(self.jenkins_username and self.jenkins_api_token)


# Global settings instance
settings = Settings()
