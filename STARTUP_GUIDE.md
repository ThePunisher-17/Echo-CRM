# Echo-CRM Complete Startup & Feature Testing Guide

## 🚀 Quick Start (5-Minute Setup)

### Prerequisites Check
Run these commands to verify your system is ready:

```bash
# Check if you're in the project directory
pwd  # Should show: /home/ashwin/Desktop/College/Echo-CRM

# Check Redis
redis-cli ping  # Should return: PONG

# Check Ollama
ollama list  # Should show: llama3.1:8b and other models

# Check if services are running
curl -s http://localhost:11434/api/tags | head -1  # Ollama API
curl -s http://localhost:5001/health | head -1     # Backend API (if running)
```

---

## 🔧 Step-by-Step Startup

### 1. Terminal Setup (Use 3 separate terminals)

#### Terminal 1: Backend Server
```bash
cd /home/ashwin/Desktop/College/Echo-CRM/backend

# Activate virtual environment
source ../venv/bin/activate

# Start backend server
python app.py
```

Expected output:
```
✅ Redis connection established successfully
✅ Session manager initialized
✅ Message queue initialized
✅ Ollama client initialized
✅ Agent orchestrator initialized
 * Running on http://127.0.0.1:5001
 * Debug mode: on
```

#### Terminal 2: Frontend Server
```bash
cd /home/ashwin/Desktop/College/Echo-CRM/frontend

# Start frontend development server
npm start
```

Expected output:
```
Compiled successfully!
Local:            http://localhost:3000
On Your Network:  http://10.45.93.121:3000
```

#### Terminal 3: Testing & Monitoring
```bash
# Keep this terminal free for testing commands and monitoring
cd /home/ashwin/Desktop/College/Echo-CRM
```

### 2. Service Health Check
Once both servers are running, verify all services:

```bash
# Test backend health
curl http://localhost:5001/health | jq

# Test Ollama integration
curl -X POST http://localhost:5001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@echo-crm.com", "password": "admin123"}' | jq

# Save the token from the response for further testing
export TOKEN="your_access_token_here"
```

---

## 🧪 Feature Testing Guide

### 1. Authentication & Dashboard

#### Login Test
1. Open http://localhost:3000 in your browser
2. Use credentials:
   - **Admin**: `admin@echo-crm.com` / `admin123`
   - **Agent**: `agent@echo-crm.com` / `agent123`
   - **Supervisor**: `supervisor@echo-crm.com` / `supervisor123`

3. You should see the dashboard with:
   - System status indicators
   - Metrics cards (showing sample data)
   - Charts and visualizations
   - Recent activity feed

#### CLI Authentication Test
```bash
# Test login via API
curl -X POST http://localhost:5001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@echo-crm.com", "password": "admin123"}' | jq

# Test token validation
curl -X POST http://localhost:5001/api/v1/auth/validate \
  -H "Authorization: Bearer $TOKEN" | jq
```

### 2. Chatbot & AI Features

#### Test AI Text Generation
```bash
# Test AI response generation
curl -X POST http://localhost:5001/api/v1/test/ai \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Hello, I need help with billing questions",
    "model": "llama3.1:8b"
  }' | jq
```

#### Test Conversation Creation
```bash
# Create a new conversation
curl -X POST http://localhost:5001/api/v1/conversations \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": "cust-001",
    "initial_message": "I have a billing question about my account",
    "issue_type": "billing_inquiry",
    "channel": "web"
  }' | jq

# Send a message to the conversation
export CONV_ID="your_conversation_id_here"
curl -X POST "http://localhost:5001/api/v1/conversations/$CONV_ID/messages" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Can you help me understand my latest bill?",
    "sender": "customer"
  }' | jq
```

#### Test Chatbot in Frontend
1. Go to http://localhost:3000/conversations
2. Click "New Conversation" button
3. Select a customer and type a message
4. Verify AI responds appropriately

### 3. Customer Management Features

#### Test Customer API
```bash
# Get all customers
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:5001/api/v1/customers | jq

# Create a new customer
curl -X POST http://localhost:5001/api/v1/customers \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test Customer",
    "email": "test@example.com",
    "phone": "+1-555-0199",
    "company": "Test Corp"
  }' | jq

# Get specific customer
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:5001/api/v1/customers/cust-001 | jq
```

#### Test Customer Management in Frontend
1. Go to http://localhost:3000/customers
2. View existing customers
3. Create new customer using the form
4. Edit customer information
5. View customer conversation history

### 4. Analytics & Reporting

#### Test Analytics APIs
```bash
# Get dashboard metrics
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:5001/api/v1/metrics | jq

# Get system status
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:5001/api/v1/status | jq

# Get conversation analytics
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:5001/api/v1/analytics/conversations | jq

# Get agent analytics
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:5001/api/v1/analytics/agents | jq
```

#### Test Analytics Dashboard
1. Go to http://localhost:3000/analytics
2. View conversation metrics
3. Check agent performance charts
4. Verify real-time updates

### 5. Phone Call Features (Twilio Integration)

#### Prerequisites for Phone Testing
```bash
# Check if Twilio credentials are configured
grep -i twilio /home/ashwin/Desktop/College/Echo-CRM/.env
```

You need to configure:
- `TWILIO_ACCOUNT_SID`
- `TWILIO_AUTH_TOKEN`
- `TWILIO_PHONE_NUMBER`

#### Test Phone Call Simulation (Without Twilio)
```bash
# Simulate incoming call webhook
curl -X POST http://localhost:5001/webhooks/twilio/voice \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "From=+1555123456&To=+1555987654&CallSid=test-call-123"

# Check call queue in frontend
# Go to http://localhost:3000 and look for incoming call notifications
```

#### Test with Real Twilio (if configured)
1. Set up Twilio webhook URL: `https://your-domain.com/webhooks/twilio/voice`
2. Call your Twilio phone number
3. Verify IVR system responds
4. Check call appears in dashboard
5. Test call transfer and recording

### 6. Real-time Features (WebSocket)

#### Test WebSocket Connection
```bash
# In browser console (F12 -> Console):
const ws = new WebSocket('ws://localhost:8000/ws');
ws.onopen = () => console.log('WebSocket connected');
ws.onmessage = (event) => console.log('Message received:', event.data);
```

#### Test Real-time Updates
1. Open dashboard in two browser windows
2. Create a conversation in one window
3. Verify updates appear in real-time in the second window
4. Test notification system

### 7. Advanced AI Features

#### Test Multi-Agent System
```bash
# Test agent orchestration
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:5001/api/v1/agents | jq

# Test specific agent
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:5001/api/v1/agents/agent-001 | jq
```

#### Test Sentiment Analysis
```bash
# Create conversation with emotional content
curl -X POST http://localhost:5001/api/v1/conversations \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": "cust-001",
    "initial_message": "I am extremely frustrated with your service!",
    "issue_type": "complaint",
    "priority": "high"
  }' | jq
```

#### Test Knowledge Base
1. Go to http://localhost:3000/knowledge-base
2. Search for topics
3. Create new articles
4. Test AI retrieval system

---

## 🔍 Troubleshooting

### Common Issues

#### Backend won't start
```bash
# Check if port 5001 is in use
lsof -i :5001

# Check Redis connection
redis-cli ping

# Check Ollama service
curl http://localhost:11434/api/tags
```

#### Frontend won't start
```bash
# Check if port 3000 is in use
lsof -i :3000

# Clear npm cache
npm cache clean --force
cd frontend && rm -rf node_modules package-lock.json
npm install
```

#### AI features not working
```bash
# Check Ollama models
ollama list

# Test Ollama directly
curl -X POST http://localhost:11434/api/generate \
  -H "Content-Type: application/json" \
  -d '{"model": "llama3.1:8b", "prompt": "Hello", "stream": false}'
```

#### Authentication issues
```bash
# Clear browser storage
# In browser console: localStorage.clear()

# Test auth endpoints
curl -X POST http://localhost:5001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@echo-crm.com", "password": "admin123"}'
```

### Performance Monitoring
```bash
# Check system resources
htop

# Check GPU usage (if using GPU acceleration)
nvidia-smi

# Check Redis memory usage
redis-cli info memory

# Monitor backend logs
tail -f /home/ashwin/Desktop/College/Echo-CRM/backend/app.log
```

---

## 🎯 Feature Verification Checklist

### ✅ Core Features
- [ ] User authentication (login/logout)
- [ ] Dashboard with metrics and charts
- [ ] Customer management (CRUD operations)
- [ ] Conversation management
- [ ] Real-time chat interface

### ✅ AI Features
- [ ] Text-based chatbot responses
- [ ] Sentiment analysis
- [ ] Multi-agent conversation handling
- [ ] Knowledge base integration
- [ ] Automated ticket creation

### ✅ Phone Features
- [ ] Incoming call detection
- [ ] IVR system
- [ ] Call routing
- [ ] Voice-to-text conversion
- [ ] Call recording and storage

### ✅ Analytics Features
- [ ] Real-time dashboards
- [ ] Conversation analytics
- [ ] Agent performance metrics
- [ ] System health monitoring
- [ ] Custom reports

### ✅ Integration Features
- [ ] Twilio phone integration
- [ ] Redis message queuing
- [ ] WebSocket real-time updates
- [ ] Database persistence
- [ ] API documentation

---

## 📞 Support

For issues or questions:
1. Check logs in `backend/logs/`
2. Verify all services are running
3. Test individual components using the CLI commands above
4. Check browser console for frontend errors

---

**Next Steps**: Once basic features are verified, you can:
1. Configure Twilio for real phone testing
2. Add custom AI models via Ollama
3. Implement additional integrations
4. Scale the system for production use
