#!/bin/bash

# Echo-CRM Quick Launcher
# Choose your preferred way to run the project

set -e

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

clear
echo -e "${BLUE}"
echo "======================================"
echo "     🚀 ECHO-CRM LAUNCHER 🚀"
echo "======================================"
echo -e "${NC}"
echo
echo "Choose how you want to run Echo-CRM:"
echo
echo -e "${GREEN}1) Complete Startup Script${NC} (Recommended)"
echo "   Starts all services with monitoring and logs"
echo "   Command: ./start-echo-crm.sh"
echo
echo -e "${GREEN}2) Manual Commands${NC} (Traditional)"
echo "   Run each service in separate terminals"
echo
echo -e "${GREEN}3) Background Mode${NC} (Detached)"
echo "   Start all services in background"
echo
echo -e "${GREEN}4) Docker Compose${NC} (If Docker available)"
echo "   Run everything in containers"
echo
echo -e "${GREEN}5) Show Status${NC}"
echo "   Check if services are already running"
echo
read -p "Enter your choice (1-5): " choice

case $choice in
    1)
        echo -e "${BLUE}Starting Echo-CRM with complete startup script...${NC}"
        ./start-echo-crm.sh
        ;;
    2)
        echo -e "${BLUE}Manual startup commands:${NC}"
        echo
        echo "Open 3 separate terminals and run:"
        echo
        echo -e "${YELLOW}Terminal 1 - Backend:${NC}"
        echo "cd /home/ashwin/Desktop/College/Echo-CRM/backend"
        echo "source ../venv/bin/activate"
        echo "python app.py"
        echo
        echo -e "${YELLOW}Terminal 2 - Frontend:${NC}"
        echo "cd /home/ashwin/Desktop/College/Echo-CRM/frontend"
        echo "npm start"
        echo
        echo -e "${YELLOW}Terminal 3 - Monitoring:${NC}"
        echo "# Use for testing and monitoring"
        echo "curl http://localhost:5001/health"
        echo "curl http://localhost:3000"
        ;;
    3)
        echo -e "${BLUE}Starting services in background...${NC}"
        
        # Check if Ollama is running
        if ! curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
            echo "⚠️  Ollama is not running. Please start it first:"
            echo "ollama serve"
            exit 1
        fi
        
        # Start Redis if not running
        if ! redis-cli ping > /dev/null 2>&1; then
            echo "Starting Redis..."
            sudo systemctl start redis-server
        fi
        
        # Kill any existing services
        pkill -f "python.*app.py" 2>/dev/null || true
        pkill -f "npm.*start" 2>/dev/null || true
        sleep 2
        
        # Start backend
        echo "Starting backend server..."
        cd backend
        source ../venv/bin/activate
        nohup python app.py > ../logs/backend.log 2>&1 &
        BACKEND_PID=$!
        echo "Backend PID: $BACKEND_PID"
        
        # Wait a bit for backend to start
        sleep 5
        
        # Start frontend
        echo "Starting frontend server..."
        cd ../frontend
        nohup npm start > ../logs/frontend.log 2>&1 &
        FRONTEND_PID=$!
        echo "Frontend PID: $FRONTEND_PID"
        
        echo
        echo -e "${GREEN}Services started in background!${NC}"
        echo "Backend logs: logs/backend.log"
        echo "Frontend logs: logs/frontend.log"
        echo
        echo "Access your application:"
        echo "Frontend: http://localhost:3000"
        echo "Backend: http://localhost:5001"
        echo
        echo "To stop services:"
        echo "pkill -f 'python.*app.py'"
        echo "pkill -f 'npm.*start'"
        ;;
    4)
        if command -v docker-compose &> /dev/null; then
            echo -e "${BLUE}Starting with Docker Compose...${NC}"
            echo "Note: Make sure Ollama is running on the host system"
            docker-compose up --build
        else
            echo "Docker Compose not found. Please install Docker first."
            exit 1
        fi
        ;;
    5)
        echo -e "${BLUE}Checking service status...${NC}"
        echo
        
        # Check Redis
        if redis-cli ping > /dev/null 2>&1; then
            echo -e "${GREEN}✅ Redis: Running${NC}"
        else
            echo -e "❌ Redis: Not running"
        fi
        
        # Check Ollama
        if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
            echo -e "${GREEN}✅ Ollama: Running${NC}"
        else
            echo -e "❌ Ollama: Not running"
        fi
        
        # Check Backend
        if curl -s http://localhost:5001/health > /dev/null 2>&1; then
            echo -e "${GREEN}✅ Backend: Running (http://localhost:5001)${NC}"
        else
            echo -e "❌ Backend: Not running"
        fi
        
        # Check Frontend
        if curl -s http://localhost:3000 > /dev/null 2>&1; then
            echo -e "${GREEN}✅ Frontend: Running (http://localhost:3000)${NC}"
        else
            echo -e "❌ Frontend: Not running"
        fi
        
        echo
        if curl -s http://localhost:5001/health > /dev/null 2>&1 && curl -s http://localhost:3000 > /dev/null 2>&1; then
            echo -e "${GREEN}🎉 Echo-CRM is fully operational!${NC}"
            echo "Frontend: http://localhost:3000"
            echo "Login: admin@echo-crm.com / admin123"
        else
            echo "Some services are not running. Use option 1 to start everything."
        fi
        ;;
    *)
        echo "Invalid choice. Please run the script again and choose 1-5."
        exit 1
        ;;
esac
