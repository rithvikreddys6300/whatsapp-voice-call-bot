#!/bin/bash

# WhatsApp Voice Call Bot - Quick Start Script

echo "🚀 Starting WhatsApp Voice Call Bot..."

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
pip install -r requirements.txt

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "⚠️  No .env file found. Copying template..."
    cp env_template.txt .env
    echo "📝 Please edit .env with your API keys before running the bot."
    echo "💡 For testing, you can run in simulation mode without API keys."
fi

# Start the bot
echo "🎯 Starting the WhatsApp Voice Call Bot..."
echo "📡 Server will be available at: http://localhost:8000"
echo "📋 Health check: http://localhost:8000/health"
echo "🧪 Test endpoint: http://localhost:8000/test"
python main.py
