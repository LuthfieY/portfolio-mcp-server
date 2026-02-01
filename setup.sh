#!/bin/bash
# Setup script for Portfolio MCP Server (Linux/Mac)

echo "================================"
echo "Portfolio MCP Server - Setup"
echo "================================"
echo

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is not installed"
    echo "Please install Python 3.10 or higher"
    exit 1
fi

echo "[1/5] Creating virtual environment..."
python3 -m venv venv
if [ $? -ne 0 ]; then
    echo "ERROR: Failed to create virtual environment"
    exit 1
fi

echo "[2/5] Activating virtual environment..."
source venv/bin/activate

echo "[3/5] Upgrading pip..."
pip install --upgrade pip

echo "[4/5] Installing dependencies..."
pip install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "ERROR: Failed to install dependencies"
    exit 1
fi

echo "[5/5] Setting up environment file..."
if [ ! -f .env ]; then
    cp .env.example .env
    echo "Created .env file from .env.example"
    echo
    echo "IMPORTANT: Please edit .env and add your credentials:"
    echo "  - PORTFOLIO_API_USERNAME"
    echo "  - PORTFOLIO_API_PASSWORD"
    echo "  - JENKINS_USERNAME (if using Jenkins)"
    echo "  - JENKINS_API_TOKEN (if using Jenkins)"
    echo
else
    echo ".env file already exists, skipping..."
fi

echo
echo "================================"
echo "Setup Complete!"
echo "================================"
echo
echo "Next steps:"
echo "1. Edit .env file with your credentials"
echo "2. Run: source venv/bin/activate"
echo "3. Run: python src/main.py"
echo
echo "To use with Claude Desktop, add this to claude_desktop_config.json:"
echo '{'
echo '  "mcpServers": {'
echo '    "portfolio": {'
echo "      \"command\": \"$(pwd)/venv/bin/python\","
echo "      \"args\": [\"$(pwd)/src/main.py\"]"
echo '    }'
echo '  }'
echo '}'
echo
