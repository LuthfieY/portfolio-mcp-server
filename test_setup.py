"""
Quick test script to verify MCP server can start.
Tests basic imports and configuration loading.
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

print("=" * 50)
print("Portfolio MCP Server - Basic Tests")
print("=" * 50)
print()

# Test 1: Import modules
print("[1/5] Testing imports...")
try:
    from config import settings
    from utils import setup_logging
    from connectors.portfolio_api import PortfolioAPIConnector
    from connectors.mongodb import MongoDBConnector
    from connectors.jenkins import JenkinsConnector
    from connectors.qdrant import QdrantConnector
    print("✅ All imports successful")
except ImportError as e:
    print(f"❌ Import failed: {e}")
    sys.exit(1)

# Test 2: Load configuration
print("\n[2/5] Testing configuration...")
try:
    print(f"  Server Name: {settings.mcp_server_name}")
    print(f"  Server Version: {settings.mcp_server_version}")
    print(f"  Portfolio API URL: {settings.portfolio_api_url}")
    print(f"  MongoDB URI: {settings.mongodb_uri}")
    print(f"  Jenkins Enabled: {settings.jenkins_enabled}")
    print(f"  Qdrant URL: {settings.qdrant_url}")
    print(f"  MongoDB Read-Only: {settings.mongodb_read_only}")
    print("✅ Configuration loaded successfully")
except Exception as e:
    print(f"❌ Configuration failed: {e}")
    sys.exit(1)

# Test 3: Check connectivity prerequisites
print("\n[3/5] Checking service availability...")
import socket

def check_port(host, port, service_name):
    """Check if a port is open."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        result = sock.connect_ex((host, port))
        sock.close()
        if result == 0:
            print(f"  ✅ {service_name} ({host}:{port}) - reachable")
            return True
        else:
            print(f"  ⚠️  {service_name} ({host}:{port}) - not reachable")
            return False
    except Exception as e:
        print(f"  ⚠️  {service_name} - error: {e}")
        return False

# Check local services
if settings.portfolio_api_env == "local":
    check_port("localhost", 8000, "Portfolio API")
if settings.mongodb_env == "local":
    check_port("localhost", 27017, "MongoDB")
if settings.jenkins_enabled and "localhost" in settings.jenkins_url:
    check_port("localhost", 8080, "Jenkins")
if settings.qdrant_env == "local":
    check_port("localhost", 6334, "Qdrant")

# Test 4: Test logger
print("\n[4/5] Testing logger...")
try:
    logger = setup_logging(settings.mcp_debug)
    logger.info("Test log message")
    print("✅ Logger initialized successfully")
except Exception as e:
    print(f"❌ Logger failed: {e}")
    sys.exit(1)

# Test 5: Verify MCP dependencies
print("\n[5/5] Checking MCP dependencies...")
try:
    import mcp
    from mcp.server import Server
    from mcp.server.stdio import stdio_server
    print(f"  MCP version: {mcp.__version__ if hasattr(mcp, '__version__') else 'unknown'}")
    print("✅ MCP dependencies available")
except ImportError as e:
    print(f"❌ MCP dependencies missing: {e}")
    sys.exit(1)

print()
print("=" * 50)
print("✅ All basic tests passed!")
print("=" * 50)
print()
print("Next steps:")
print("1. Ensure required services are running:")
print("   - MongoDB (if testing locally)")
print("   - Portfolio API (if testing locally)")
print("   - Qdrant (if testing locally)")
print("2. Update .env with your credentials")
print("3. Run: python src\\main.py")
print()
