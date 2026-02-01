# Portfolio MCP Server
This is a personal project for my portfolio infrastructure. A Model Context Protocol (MCP) server that provides AI assistants with secure access to my portfolio infrastructure, including FastAPI backend, MongoDB databases, Jenkins CI/CD, and Qdrant vector database.

### Resources (Read-Only Data)
- `portfolio://projects/list` - List all portfolio projects
- `mongodb://collections` - List MongoDB collections
- `jenkins://jobs` - List Jenkins jobs
- `qdrant://collections` - List Qdrant vector collections

### Tools (Actions)

**Portfolio API:**
- `get_project` - Get project by ID
- `create_project` - Create new project
- `update_project` - Update existing project
- `delete_project` - Delete project
- `sync_portfolio_data` - Trigger full data sync (Mongo -> Qdrant)

**MongoDB:**
- `query_mongodb` - Query documents with filters
- `get_collection_stats` - Get collection statistics

**Jenkins (optional):**
- `get_jenkins_job` - Get job information
- `trigger_jenkins_build` - Trigger a build
- `get_build_status` - Check last build status
- `get_build_logs` - Fetch console logs

**Qdrant:**
- `search_qdrant` - Semantic vector search
- `get_qdrant_points` - Retrieve points from collection

### Quick Setup

**Windows:**
```bash
cd d:\Project\portfolio-mcp-server
.\setup.bat
```

**Linux/Mac:**
```bash
cd /path/to/portfolio-mcp-server
chmod +x setup.sh
./setup.sh
```

The setup script will:
- Create virtual environment
- Install dependencies
- Generate `.env` file from template
- Guide you through configuration


