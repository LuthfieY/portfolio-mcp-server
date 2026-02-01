"""
Portfolio MCP Server - Main Entry Point
Provides AI assistants with access to portfolio infrastructure.
"""

import asyncio
import logging
from typing import Any
from mcp.server.models import InitializationOptions
from mcp.server import NotificationOptions, Server
from mcp.server.stdio import stdio_server
from mcp import types

from config import settings
from utils import setup_logging, format_response
from connectors.portfolio_api import PortfolioAPIConnector
from connectors.mongodb import MongoDBConnector
from connectors.jenkins import JenkinsConnector
from connectors.qdrant import QdrantConnector

# Setup logging
logger = setup_logging(settings.mcp_debug)

# Initialize MCP server
mcp_server = Server(settings.mcp_server_name)

# Initialize connectors (will be set in main())
api_connector: PortfolioAPIConnector | None = None
mongodb_connector: MongoDBConnector | None = None
jenkins_connector: JenkinsConnector | None = None
qdrant_connector: QdrantConnector | None = None


# ==========================================
# Server Lifecycle Handlers
# ==========================================

@mcp_server.list_resources()
async def handle_list_resources() -> list[types.Resource]:
    """List all available resources."""
    resources = [
        types.Resource(
            uri="portfolio://projects/list",
            name="Portfolio Projects",
            description="List all portfolio projects from the API",
            mimeType="application/json"
        ),
        types.Resource(
            uri="mongodb://collections",
            name="MongoDB Collections",
            description=f"List collections in MongoDB ({settings.mongodb_env})",
            mimeType="application/json"
        ),
    ]
    
    if settings.jenkins_enabled:
        resources.append(
            types.Resource(
                uri="jenkins://jobs",
                name="Jenkins Jobs",
                description="List all Jenkins jobs",
                mimeType="application/json"
            )
        )
    
    resources.append(
        types.Resource(
            uri="qdrant://collections",
            name="Qdrant Collections",
            description=f"List Qdrant vector collections ({settings.qdrant_env})",
            mimeType="application/json"
        )
    )
    
    return resources


@mcp_server.read_resource()
async def handle_read_resource(uri: types.AnyUrl) -> str:
    """Read a specific resource."""
    uri_str = str(uri)
    logger.info(f"Reading resource: {uri_str}")
    
    try:
        # Portfolio API resources
        if uri_str == "portfolio://projects/list":
            projects = await api_connector.list_projects()
            return str(projects)
        
        # MongoDB resources
        elif uri_str == "mongodb://collections":
            collections = await mongodb_connector.list_collections()
            return str(collections)
        
        # Jenkins resources
        elif uri_str == "jenkins://jobs" and settings.jenkins_enabled:
            jobs = jenkins_connector.list_jobs()
            return str(jobs)
        
        # Qdrant resources
        elif uri_str == "qdrant://collections":
            collections = qdrant_connector.list_collections()
            return str(collections)
        
        else:
            raise ValueError(f"Unknown resource: {uri_str}")
            
    except Exception as e:
        logger.error(f"Error reading resource {uri_str}: {e}")
        raise


@mcp_server.list_tools()
async def handle_list_tools() -> list[types.Tool]:
    """List all available tools."""
    tools = [
        # Portfolio API Tools
        types.Tool(
            name="get_project",
            description="Get a specific portfolio project by ID",
            inputSchema={
                "type": "object",
                "properties": {
                    "project_id": {
                        "type": "string",
                        "description": "The project ID"
                    }
                },
                "required": ["project_id"]
            }
        ),
        types.Tool(
            name="create_project",
            description="Create a new portfolio project",
            inputSchema={
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Project title"},
                    "description": {"type": "string", "description": "Project description"},
                    "category": {"type": "string", "description": "Project category"},
                    "tags": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Project tags"
                    },
                    "project_url": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Project URLs"
                    },
                    "github_url": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "GitHub URLs"
                    }
                },
                "required": ["title", "description"]
            }
        ),
        types.Tool(
            name="update_project",
            description="Update an existing portfolio project",
            inputSchema={
                "type": "object",
                "properties": {
                    "project_id": {"type": "string", "description": "Project ID to update"},
                    "title": {"type": "string", "description": "New title"},
                    "description": {"type": "string", "description": "New description"},
                    "category": {"type": "string", "description": "New category"},
                    "tags": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["project_id"]
            }
        ),
        types.Tool(
            name="delete_project",
            description="Delete a portfolio project",
            inputSchema={
                "type": "object",
                "properties": {
                    "project_id": {"type": "string", "description": "Project ID to delete"}
                },
                "required": ["project_id"]
            }
        ),
        types.Tool(
            name="sync_portfolio_data",
            description="Trigger manual synchronization of data from MongoDB to Qdrant Vector DB",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),
        
        # MongoDB Tools
        types.Tool(
            name="query_mongodb",
            description="Query documents from a MongoDB collection",
            inputSchema={
                "type": "object",
                "properties": {
                    "collection": {"type": "string", "description": "Collection name"},
                    "filter": {
                        "type": "object",
                        "description": "MongoDB filter query (optional)"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum documents to return",
                        "default": 10
                    }
                },
                "required": ["collection"]
            }
        ),
        types.Tool(
            name="get_collection_stats",
            description="Get statistics for a MongoDB collection",
            inputSchema={
                "type": "object",
                "properties": {
                    "collection": {"type": "string", "description": "Collection name"}
                },
                "required": ["collection"]
            }
        ),
    ]
    
    # Add Jenkins tools if enabled
    if settings.jenkins_enabled:
        tools.extend([
            types.Tool(
                name="get_jenkins_job",
                description="Get information about a Jenkins job",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "job_name": {"type": "string", "description": "Jenkins job name"}
                    },
                    "required": ["job_name"]
                }
            ),
            types.Tool(
                name="trigger_jenkins_build",
                description="Trigger a Jenkins build",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "job_name": {"type": "string", "description": "Jenkins job name"},
                        "parameters": {
                            "type": "object",
                            "description": "Build parameters (optional)"
                        }
                    },
                    "required": ["job_name"]
                }
            ),
            types.Tool(
                name="get_build_status",
                description="Get the status of the last build for a job",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "job_name": {"type": "string", "description": "Jenkins job name"}
                    },
                    "required": ["job_name"]
                }
            ),
            types.Tool(
                name="get_build_logs",
                description="Get console logs from a Jenkins build",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "job_name": {"type": "string", "description": "Jenkins job name"},
                        "build_number": {"type": "integer", "description": "Build number"}
                    },
                    "required": ["job_name", "build_number"]
                }
            ),
        ])
    
    # Add Qdrant tools
    tools.extend([
        types.Tool(
            name="search_qdrant",
            description="Search for similar vectors in Qdrant collection",
            inputSchema={
                "type": "object",
                "properties": {
                    "collection": {"type": "string", "description": "Collection name"},
                    "query_vector": {
                        "type": "array",
                        "items": {"type": "number"},
                        "description": "Query vector for similarity search"
                    },
                    "limit": {"type": "integer", "description": "Max results", "default": 5}
                },
                "required": ["collection", "query_vector"]
            }
        ),
        types.Tool(
            name="get_qdrant_points",
            description="Get points from a Qdrant collection",
            inputSchema={
                "type": "object",
                "properties": {
                    "collection": {"type": "string", "description": "Collection name"},
                    "limit": {"type": "integer", "description": "Max points", "default": 10}
                },
                "required": ["collection"]
            }
        ),
    ])
    
    return tools


@mcp_server.call_tool()
async def handle_call_tool(name: str, arguments: dict[str, Any]) -> list[types.TextContent]:
    """Handle tool execution."""
    logger.info(f"Calling tool: {name} with arguments: {arguments}")
    
    try:
        result = None
        
        # Portfolio API tools
        if name == "get_project":
            result = await api_connector.get_project(arguments["project_id"])
        
        elif name == "create_project":
            result = await api_connector.create_project(arguments)
        
        elif name == "update_project":
            project_id = arguments.pop("project_id")
            result = await api_connector.update_project(project_id, arguments)
        
        elif name == "delete_project":
            result = await api_connector.delete_project(arguments["project_id"])
        
        elif name == "sync_portfolio_data":
            result = await api_connector.trigger_sync_all()
        
        # MongoDB tools
        elif name == "query_mongodb":
            result = await mongodb_connector.find_documents(
                collection_name=arguments["collection"],
                filter_query=arguments.get("filter"),
                limit=arguments.get("limit", 10)
            )
        
        elif name == "get_collection_stats":
            result = await mongodb_connector.get_collection_stats(arguments["collection"])
        
        # Jenkins tools
        elif name == "get_jenkins_job" and settings.jenkins_enabled:
            result = jenkins_connector.get_job_info(arguments["job_name"])
        
        elif name == "trigger_jenkins_build" and settings.jenkins_enabled:
            result = jenkins_connector.trigger_build(
                arguments["job_name"],
                arguments.get("parameters")
            )
        
        elif name == "get_build_status" and settings.jenkins_enabled:
            result = jenkins_connector.get_last_build_status(arguments["job_name"])
        
        elif name == "get_build_logs" and settings.jenkins_enabled:
            result = jenkins_connector.get_build_console_output(
                arguments["job_name"],
                arguments["build_number"]
            )
        
        # Qdrant tools
        elif name == "search_qdrant":
            result = qdrant_connector.search_vectors(
                collection_name=arguments["collection"],
                query_vector=arguments["query_vector"],
                limit=arguments.get("limit", 5)
            )
        
        elif name == "get_qdrant_points":
            result = qdrant_connector.scroll_points(
                collection_name=arguments["collection"],
                limit=arguments.get("limit", 10)
            )
        
        else:
            result = format_response(False, error=f"Unknown tool: {name}")
        
        return [types.TextContent(type="text", text=str(result))]
        
    except Exception as e:
        logger.error(f"Error executing tool {name}: {e}")
        error_result = format_response(False, error=str(e))
        return [types.TextContent(type="text", text=str(error_result))]


async def main():
    """Main entry point for the MCP server."""
    global api_connector, mongodb_connector, jenkins_connector, qdrant_connector
    
    # Suppress ALL logs during startup to prevent MCP handshake corruption
    # Logs will interfere with the JSON-RPC initialize call
    logging.disable(logging.CRITICAL)
    
    # Initialize connectors
    try:
        
        # Portfolio API
        api_connector = PortfolioAPIConnector(
            base_url=settings.portfolio_api_url,
            username=settings.portfolio_api_username,
            password=settings.portfolio_api_password,
            timeout=settings.http_timeout
        )
        
        # MongoDB
        mongodb_connector = MongoDBConnector(
            uri=settings.mongodb_uri,
            read_only=settings.mongodb_read_only,
            timeout=settings.db_timeout
        )
        await mongodb_connector.connect()
        
        # Jenkins (optional)
        if settings.jenkins_enabled:
            jenkins_connector = JenkinsConnector(
                url=settings.jenkins_url,
                username=settings.jenkins_username,
                api_token=settings.jenkins_api_token
            )
            jenkins_connector.connect()
        
        # Qdrant
        qdrant_connector = QdrantConnector(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key if settings.qdrant_api_key else None
        )
        qdrant_connector.connect()
        
        # Run the server
        async with stdio_server() as (read_stream, write_stream):
            # Re-enable logging after stdio is established
            logging.disable(logging.NOTSET)
            logger.info("MCP server initialized successfully")
            
            # Log status of optional services
            if not jenkins_connector:
                logger.info("Jenkins disabled")
            
            await mcp_server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name=settings.mcp_server_name,
                    server_version=settings.mcp_server_version,
                    capabilities=mcp_server.get_capabilities(
                        notification_options=NotificationOptions(),
                        experimental_capabilities={}
                    )
                )
            )
    
    except Exception as e:
        logger.error(f"Server error: {e}", exc_info=True)
        raise
    
    finally:
        # Cleanup
        logger.info("Shutting down connectors...")
        if api_connector:
            await api_connector.close()
        if mongodb_connector:
            await mongodb_connector.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
