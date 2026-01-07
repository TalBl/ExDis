#!/bin/bash
# ExDis Setup Script

set -e

echo "=================================="
echo "ExDis Platform Setup"
echo "=================================="

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

# Check prerequisites
echo ""
echo "Checking prerequisites..."

if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is required but not installed."
    exit 1
fi

if ! command -v node &> /dev/null; then
    echo "Error: Node.js is required but not installed."
    exit 1
fi

if ! command -v npm &> /dev/null; then
    echo "Error: npm is required but not installed."
    exit 1
fi

echo "✓ Python 3 found: $(python3 --version)"
echo "✓ Node.js found: $(node --version)"
echo "✓ npm found: $(npm --version)"

# Setup Backend
echo ""
echo "Setting up backend..."
cd "$PROJECT_DIR/backend"

if [ ! -d ".venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv .venv
fi

echo "Activating virtual environment..."
source .venv/bin/activate

echo "Installing Python dependencies..."
pip install -r requirements.txt --quiet

echo "✓ Backend setup complete"

# Setup Frontend
echo ""
echo "Setting up frontend..."
cd "$PROJECT_DIR/frontend"

echo "Installing npm dependencies..."
npm install --silent

echo "✓ Frontend setup complete"

# Done
echo ""
echo "=================================="
echo "Setup complete!"
echo "=================================="
echo ""
echo "To start the demo:"
echo ""
echo "1. Start the backend (in one terminal):"
echo "   cd backend"
echo "   source .venv/bin/activate"
echo "   uvicorn app.main:app --reload --port 8000"
echo ""
echo "2. Start the frontend (in another terminal):"
echo "   cd frontend"
echo "   npm run dev"
echo ""
echo "3. Open http://localhost:5173 in your browser"
echo ""
