#!/bin/bash

# Echo-CRM Complete Project Startup Script
# This script starts all services needed for the Echo-CRM system

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Project directory
PROJECT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
BACKEND_DIR="$PROJECT_DIR/backend"
FRONTEND_DIR="$PROJECT_DIR/frontend"
VENV_DIR="$PROJECT_DIR/venv"

# Log file for all services
LOG_DIR="$PROJECT_DIR/logs"
mkdir -p "$LOG_DIR"

# Function to print colored output
print_status() {
    echo -e "${BLUE}[ECHO-CRM]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

# Function to check if a service is running
check_service() {
    local service_name=$1
    local port=$2
    local max_attempts=${3:-30}
    local attempt=1

    while [ $attempt -le $max_attempts ]; do
        if curl -s http://localhost:$port > /dev/null 2>&1; then
            print_success "$service_name is running on port $port"
            return 0
        fi
        sleep 1
        attempt=$((attempt + 1))
    done
    
    print_error "$service_name failed to start on port $port after $max_attempts seconds"
    return 1
}

# Function to cleanup processes on exit
cleanup() {
    print_status "Shutting down Echo-CRM services..."
    
    # Kill background processes
    if [[ -n "$BACKEND_PID" ]]; then
        kill $BACKEND_PID 2>/dev/null || true
        print_status "Backend server stopped"
    fi
    
    if [[ -n "$FRONTEND_PID" ]]; then
        kill $FRONTEND_PID 2>/dev/null || true
        print_status "Frontend server stopped"
    fi
    
    # Kill any remaining processes on our ports
    pkill -f "python.*app.py" 2>/dev/null || true
    pkill -f "npm.*start" 2>/dev/null || true
    
    print_status "All services stopped. Goodbye!"
}

# Set up cleanup on script exit
trap cleanup EXIT

# Main startup function
main() {
    clear
    echo -e "${BLUE}"
    echo "======================================"
    echo "   🚀 ECHO-CRM STARTUP SCRIPT 🚀"
    echo "======================================"
    echo -e "${NC}"
    
    print_status "Starting Echo-CRM AI-Powered Call Center & CRM System..."
    print_status "Project directory: $PROJECT_DIR"
    
    # Check if we're in the right directory
    if [[ ! -f "$PROJECT_DIR/README.md" ]] || [[ ! -d "$BACKEND_DIR" ]] || [[ ! -d "$FRONTEND_DIR" ]]; then
        print_error "This doesn't appear to be the Echo-CRM project directory"
        print_error "Please run this script from the Echo-CRM root directory"
        exit 1
    fi
    
    # Check prerequisites
    print_status "Checking prerequisites..."
    
    # Check Redis
    if ! redis-cli ping > /dev/null 2>&1; then
        print_error "Redis server is not running"
        print_status "Starting Redis server..."
        sudo systemctl start redis-server || {
            print_error "Failed to start Redis. Please start it manually: sudo systemctl start redis-server"
            exit 1
        }
        sleep 2
        if redis-cli ping > /dev/null 2>&1; then
            print_success "Redis server started"
        else
            print_error "Redis still not responding"
            exit 1
        fi
    else
        print_success "Redis server is running"
    fi
    
    # Check Ollama
    if ! curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
        print_error "Ollama service is not running"
        print_status "Please start Ollama in another terminal: ollama serve"
        print_status "Waiting for Ollama to be available..."
        
        local attempt=1
        while [ $attempt -le 30 ]; do
            if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
                break
            fi
            sleep 2
            attempt=$((attempt + 1))
        done
        
        if ! curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
            print_error "Ollama is still not available. Please start it manually in another terminal:"
            print_error "ollama serve"
            exit 1
        fi
    fi
    print_success "Ollama service is running"
    
    # Check if required models are available
    if ! ollama list | grep -q "llama3.1:8b"; then
        print_warning "Llama3.1:8b model not found. The system will still work but AI features may be limited."
    else
        print_success "Llama3.1:8b model is available"
    fi
    
    # Check Python virtual environment
    if [[ ! -d "$VENV_DIR" ]]; then
        print_error "Python virtual environment not found at $VENV_DIR"
        exit 1
    fi
    print_success "Python virtual environment found"
    
    # Check Node.js and npm
    if ! command -v npm &> /dev/null; then
        print_error "npm not found. Please install Node.js and npm"
        exit 1
    fi
    print_success "Node.js and npm are available"
    
    # Kill any existing services on our ports
    print_status "Cleaning up any existing services..."
    
    # Kill processes on specific ports
    for port in 5001 3000; do
        pids=$(lsof -ti :$port 2>/dev/null || true)
        if [[ -n "$pids" ]]; then
            print_status "Killing processes on port $port: $pids"
            kill -9 $pids 2>/dev/null || true
        fi
    done
    
    # Also kill by process pattern
    pkill -f "python.*app.py" 2>/dev/null || true
    pkill -f "npm.*start" 2>/dev/null || true
    sleep 3
    
    # Start backend server
    print_status "Starting backend server..."
    cd "$BACKEND_DIR"
    source "$VENV_DIR/bin/activate"
    
    # Start backend in background
    python app.py > "$LOG_DIR/backend.log" 2>&1 &
    BACKEND_PID=$!
    
    print_status "Backend server starting (PID: $BACKEND_PID)..."
    print_status "Backend logs: $LOG_DIR/backend.log"
    
    # Wait for backend to be ready
    if check_service "Backend API" 5001 30; then
        print_success "Backend server is ready!"
    else
        print_error "Backend server failed to start. Check logs: $LOG_DIR/backend.log"
        exit 1
    fi
    
    # Test backend health
    if curl -s http://localhost:5001/health | grep -q "healthy"; then
        print_success "Backend health check passed"
    else
        print_warning "Backend health check failed, but server is responding"
    fi
    
    # Start frontend server
    print_status "Starting frontend server..."
    cd "$FRONTEND_DIR"
    
    # Check if node_modules exists
    if [[ ! -d "node_modules" ]]; then
        print_status "Installing frontend dependencies..."
        npm install
    fi
    
    # Start frontend in background
    npm start > "$LOG_DIR/frontend.log" 2>&1 &
    FRONTEND_PID=$!
    
    print_status "Frontend server starting (PID: $FRONTEND_PID)..."
    print_status "Frontend logs: $LOG_DIR/frontend.log"
    
    # Wait for frontend to be ready
    if check_service "Frontend" 3000 60; then
        print_success "Frontend server is ready!"
    else
        print_error "Frontend server failed to start. Check logs: $LOG_DIR/frontend.log"
        exit 1
    fi
    
    # Populate sample data if needed
    print_status "Checking sample data..."
    cd "$BACKEND_DIR"
    source "$VENV_DIR/bin/activate"
    
    if python -c "
from app.services.redis_client import get_redis_client
redis_client = get_redis_client()
customers = redis_client.keys('customer:*')
print(len(customers))
" | grep -q "^0$"; then
        print_status "Populating sample data..."
        python populate_sample_data.py
        print_success "Sample data populated"
    else
        print_success "Sample data already exists"
    fi
    
    # Populate knowledge base if needed
    print_status "Checking knowledge base..."
    if python -c "
from app import create_app
from app.models.knowledge_base import KnowledgeArticle
app = create_app()
with app.app_context():
    count = KnowledgeArticle.query.count()
    print(count)
" | grep -q "^0$"; then
        print_status "Populating knowledge base..."
        python populate_knowledge_base.py
        print_success "Knowledge base populated"
    else
        print_success "Knowledge base already exists"
    fi
    
    # Final status check
    print_status "Performing final system check..."
    sleep 3
    
    # Check all services
    ALL_GOOD=true
    
    if ! curl -s http://localhost:5001/health > /dev/null; then
        print_error "Backend service is not responding"
        ALL_GOOD=false
    fi
    
    if ! curl -s http://localhost:3000 > /dev/null; then
        print_error "Frontend service is not responding"
        ALL_GOOD=false
    fi
    
    if [[ "$ALL_GOOD" == true ]]; then
        echo -e "${GREEN}"
        echo "=========================================="
        echo "   🎉 ECHO-CRM IS READY! 🎉"
        echo "=========================================="
        echo -e "${NC}"
        echo ""
        print_success "All services are running successfully!"
        echo ""
        echo -e "${BLUE}📊 Access your Echo-CRM system:${NC}"
        echo "   🌐 Frontend: http://localhost:3000"
        echo "   🔧 Backend API: http://localhost:5001"
        echo "   📈 Health Check: http://localhost:5001/health"
        echo ""
        echo -e "${BLUE}🔐 Login Credentials:${NC}"
        echo "   👤 Admin: admin@echo-crm.com / admin123"
        echo "   🧑‍💼 Agent: agent@echo-crm.com / agent123"
        echo "   👨‍💼 Supervisor: supervisor@echo-crm.com / supervisor123"
        echo ""
        echo -e "${BLUE}📁 Logs Location:${NC}"
        echo "   📄 Backend: $LOG_DIR/backend.log"
        echo "   📄 Frontend: $LOG_DIR/frontend.log"
        echo ""
        echo -e "${YELLOW}Press Ctrl+C to stop all services${NC}"
        echo ""
        
        # Keep the script running and show live logs
        print_status "Monitoring services... (Press Ctrl+C to stop)"
        
        # Show recent log entries
        echo -e "${BLUE}Recent Backend Activity:${NC}"
        tail -5 "$LOG_DIR/backend.log" 2>/dev/null || echo "No backend logs yet"
        
        # Wait for user to stop services
        while true; do
            sleep 10
            
            # Check if services are still running
            if ! curl -s http://localhost:5001/health > /dev/null 2>&1; then
                print_error "Backend service appears to have stopped"
                break
            fi
            
            if ! curl -s http://localhost:3000 > /dev/null 2>&1; then
                print_error "Frontend service appears to have stopped"
                break
            fi
            
            # Show a heartbeat
            print_status "All services running... $(date '+%H:%M:%S')"
        done
    else
        print_error "Some services failed to start properly"
        print_status "Check the logs for more details:"
        print_status "Backend log: $LOG_DIR/backend.log"
        print_status "Frontend log: $LOG_DIR/frontend.log"
        exit 1
    fi
}

# Run main function
main "$@"
