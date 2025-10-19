#!/bin/bash

# Turtle Soup Game - Startup Script

echo "🐢 Starting Turtle Soup Game..."
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install/update dependencies
echo "Installing dependencies..."
pip install -q -r requirements.txt

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "⚠️  Warning: .env file not found!"
    echo "Please copy .env.example to .env and add your Claude API key."
    exit 1
fi

# Start the application
echo ""
echo "✅ Starting Flask server..."
echo "🌐 Open your browser to: http://localhost:5001"
echo ""
python app.py
