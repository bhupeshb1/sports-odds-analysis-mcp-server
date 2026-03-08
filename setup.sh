#!/bin/bash
set -e

PROJECT_DIR="/home/bhupesh/wkspc/projects/mcp-patent-app"

echo "=== Setting up Patent MCP Server ==="

cd "$PROJECT_DIR"

# Create virtual environment
echo "Creating virtual environment..."
python3 -m venv venv

# Activate and install dependencies
echo "Installing dependencies..."
source venv/bin/activate
pip install -r requirements.txt 2>&1 | tail -5

# Verify imports
echo ""
echo "=== Verifying imports ==="
python3 -c "
import sys
sys.path.insert(0, '$PROJECT_DIR')
from patent_api import PatentAPIClient
from analyzers import analyze_trends, compare_assignees, find_white_space
print('All imports OK')
"

echo ""
echo "=== Verifying MCP server ==="
python3 -c "
import sys
sys.path.insert(0, '$PROJECT_DIR')
from server import mcp
print('Server name:', mcp.name)
print('Server created OK')
"

echo ""
echo "=== Setup complete! ==="
