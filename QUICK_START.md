# 🚀 Echo-CRM Quick Start Guide

## One-Command Startup (Recommended)

### **Option 1: Interactive Launcher**
```bash
cd /home/ashwin/Desktop/College/Echo-CRM
./run.sh
```
This will show you a menu with multiple startup options.

### **Option 2: Complete Startup Script**
```bash
cd /home/ashwin/Desktop/College/Echo-CRM
./start-echo-crm.sh
```
This starts all services automatically with monitoring.

## What These Scripts Do

### ✅ **Automatic Setup:**
- Checks all prerequisites (Redis, Ollama, Python, Node.js)
- Starts Redis if not running
- Verifies Ollama is available
- Launches backend server (Flask)
- Launches frontend server (React)
- Populates sample data automatically
- Monitors all services

### 📊 **After Startup You Get:**
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:5001  
- **Health Check**: http://localhost:5001/health

### 🔐 **Login Credentials:**
- **Admin**: admin@echo-crm.com / admin123
- **Agent**: agent@echo-crm.com / agent123
- **Supervisor**: supervisor@echo-crm.com / supervisor123

## Alternative Methods

### **Background Mode:**
```bash
./run.sh
# Choose option 3
```

### **Manual (3 Terminals):**
```bash
./run.sh
# Choose option 2 for commands
```

### **Docker Compose:**
```bash
docker-compose up --build
```

## Stop Services

### **If using startup script:**
- Press `Ctrl+C` in the terminal running the script

### **If running in background:**
```bash
pkill -f "python.*app.py"
pkill -f "npm.*start"
```

## Check Status
```bash
./run.sh
# Choose option 5
```

## Troubleshooting

**If Ollama not running:**
```bash
ollama serve
# Then run the startup script in another terminal
```

**If Redis not running:**
```bash
sudo systemctl start redis-server
```

**Check logs:**
- Backend: `logs/backend.log`
- Frontend: `logs/frontend.log`

---

## 🎉 That's it! 
Just run `./run.sh` and choose your preferred startup method!
