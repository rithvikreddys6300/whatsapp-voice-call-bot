#!/bin/bash

# WhatsApp Voice Call Bot - Twilio Integration
# Production Deployment Script

set -e  # Exit on any error

echo "🚀 Starting WhatsApp Voice Call Bot Deployment..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
SERVICE_NAME="whatsapp-voice-bot"
PORT=8000
HEALTH_ENDPOINT="/health"

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if .env file exists
if [ ! -f ".env" ]; then
    print_warning ".env file not found. Creating from template..."
    if [ -f "env_template_twilio.txt" ]; then
        cp env_template_twilio.txt .env
        print_warning "Please edit .env file with your actual API keys before continuing!"
        echo "Press any key to continue after editing .env..."
        read -n 1 -s
    else
        print_error "env_template_twilio.txt not found!"
        exit 1
    fi
fi

# Check required environment variables
check_env_var() {
    if [ -z "${!1}" ]; then
        print_error "Environment variable $1 is not set"
        return 1
    fi
}

print_status "Checking environment configuration..."

# Source .env file
if [ -f ".env" ]; then
    export $(cat .env | grep -v '^#' | xargs)
fi

# Check critical environment variables (only if not in simulation mode)
if [ "${SIMULATION_MODE:-True}" != "True" ]; then
    print_status "Production mode detected, checking API keys..."
    check_env_var "TWILIO_ACCOUNT_SID" || exit 1
    check_env_var "TWILIO_AUTH_TOKEN" || exit 1
    check_env_var "OPENAI_API_KEY" || exit 1
else
    print_warning "Running in SIMULATION_MODE - no real API keys required"
fi

# Check if Python 3 is available
if ! command -v python3 &> /dev/null; then
    print_error "Python 3 is not installed"
    exit 1
fi

print_success "Python 3 found: $(python3 --version)"

# Check if pip is available
if ! python3 -m pip --version &> /dev/null; then
    print_error "pip is not available"
    exit 1
fi

# Install dependencies
print_status "Installing Python dependencies..."
python3 -m pip install -r requirements.txt

print_success "Dependencies installed successfully"

# Check if port is available
if lsof -i :$PORT > /dev/null 2>&1; then
    print_warning "Port $PORT is already in use"
    print_status "Attempting to stop existing process..."
    pkill -f "python3.*main_twilio.py" || true
    sleep 2
fi

# Start the application in background
print_status "Starting WhatsApp Voice Call Bot..."
nohup python3 main_twilio.py > app.log 2>&1 &
APP_PID=$!

# Wait for application to start
print_status "Waiting for application to start..."
sleep 5

# Health check
print_status "Performing health check..."
for i in {1..10}; do
    if curl -f "http://localhost:$PORT$HEALTH_ENDPOINT" > /dev/null 2>&1; then
        print_success "Health check passed!"
        break
    else
        if [ $i -eq 10 ]; then
            print_error "Health check failed after 10 attempts"
            print_error "Check app.log for details"
            exit 1
        fi
        print_status "Health check attempt $i failed, retrying..."
        sleep 3
    fi
done

# Display service information
print_success "🎉 WhatsApp Voice Call Bot deployed successfully!"
echo
echo "📊 Service Information:"
echo "  - Service Name: $SERVICE_NAME"
echo "  - Port: $PORT"
echo "  - Process ID: $APP_PID"
echo "  - Simulation Mode: ${SIMULATION_MODE:-True}"
echo "  - Log File: app.log"
echo
echo "🔗 Available Endpoints:"
echo "  - Health Check: http://localhost:$PORT/health"
echo "  - Service Status: http://localhost:$PORT/"
echo "  - Active Calls: http://localhost:$PORT/calls"
echo "  - Twilio Voice Webhook: http://localhost:$PORT/twilio/voice"
echo "  - Twilio Speech Webhook: http://localhost:$PORT/twilio/speech"
echo
echo "📋 Next Steps:"
echo "  1. Configure Twilio webhooks to point to your server"
echo "  2. Test with a WhatsApp call"
echo "  3. Monitor logs: tail -f app.log"
echo "  4. Stop service: pkill -f 'python3.*main_twilio.py'"
echo
print_success "Deployment completed! 🚀"