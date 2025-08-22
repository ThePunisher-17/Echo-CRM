# Echo-CRM: AI-Powered Call Center & CRM System

## Project Overview

Echo-CRM is a comprehensive AI-driven customer service platform that integrates voice and text-based customer interactions with a robust CRM system. The system uses local AI deployment with open-source technologies to provide complete customer service automation.

## System Architecture

### Core Technologies
- **AI Framework**: Ollama with Llama 3.1:8b (pluggable model architecture)
- **Orchestration**: CrewAI for multi-agent workflows
- **Communication**: Model Context Protocol (MCP) for inter-agent messaging
- **Voice**: Twilio for telephony, Whisper for speech-to-text, pyttsx3/gTTS for TTS
- **Backend**: Flask with SQLAlchemy ORM
- **Frontend**: React with Material-UI
- **Database**: SQLite for development (easily scalable to PostgreSQL)
- **Message Queue**: Redis for real-time communication
- **Deployment**: Monolithic architecture with Docker support

### Hardware Requirements
- **OS**: Ubuntu 24.04.2 LTS
- **CPU**: AMD Ryzen 7 7840HS
- **GPU**: NVIDIA RTX 4060 (8GB VRAM)
- **RAM**: 32GB DDR5 5600MHz
- **Storage**: 1TB NVMe M.2 SSD

## Project Structure

```
Echo-CRM/
├── backend/                    # Flask backend application
│   ├── app/                   # Main application package
│   │   ├── models/           # SQLAlchemy database models
│   │   ├── agents/           # CrewAI agent implementations
│   │   ├── services/         # Business logic services
│   │   ├── api/              # REST API endpoints
│   │   ├── utils/            # Utility functions
│   │   └── config.py         # Application configuration
│   ├── migrations/           # Database migration files
│   └── requirements.txt      # Python dependencies
├── frontend/                  # React frontend application
│   ├── src/                  # Source code
│   │   ├── components/       # React components
│   │   ├── pages/           # Page components
│   │   ├── services/        # API service calls
│   │   └── utils/           # Utility functions
│   ├── public/              # Static assets
│   └── package.json         # Node.js dependencies
├── database/                 # Database files and migrations
│   └── echo_crm.db          # SQLite database file
├── logs/                     # Application logs
├── configs/                  # Configuration files
├── venv/                     # Python virtual environment
├── .env                      # Environment variables
└── README.md                # This file
```

## Key Features

### 🎯 Core Capabilities
- **Voice-Based Customer Service**: Complete call handling with IVR, routing, and recording
- **Text-Based Support**: Real-time chatbot with context awareness
- **CRM Integration**: Comprehensive customer relationship management
- **Ticketing System**: Automated ticket creation, tracking, and resolution
- **Sentiment Analysis**: Real-time emotion detection and escalation
- **Multi-Agent AI**: Specialized agents for different service aspects
- **Analytics Dashboard**: Performance monitoring and reporting
- **Knowledge Management**: FAQ and SOP system with intelligent retrieval

### 🔧 Technical Features
- **Pluggable AI Models**: Easy model switching via configuration
- **Real-time Communication**: WebSocket integration for live updates
- **GPU Optimization**: Efficient memory management for RTX 4060
- **Local Deployment**: No external cloud dependencies
- **Scalable Architecture**: Designed for future horizontal scaling

## Installation & Setup

### Prerequisites
✅ Ubuntu 24.04.2 LTS  
✅ Python 3.12.7 with virtual environment  
✅ Node.js 18.20.8 with npm 10.8.2  
✅ NVIDIA drivers and CUDA support  
✅ Ollama with Llama 3.1:8b model  
✅ Redis server (active)  
✅ SQLite3  
✅ FFmpeg for audio processing  

### Environment Setup
1. **Clone and navigate to project**:
   ```bash
   cd /home/ashwin/Desktop/College/Echo-CRM
   ```

2. **Activate Python virtual environment**:
   ```bash
   source venv/bin/activate
   ```

3. **Configure environment variables**:
   - Edit `.env` file with your Twilio credentials
   - All other settings are pre-configured for local development

4. **Verify system dependencies**:
   ```bash
   # Check Ollama
   ollama list
   
   # Check Redis
   redis-cli ping
   
   # Check GPU
   nvidia-smi
   ```

## Development Progress

### ✅ Phase 1: Environment Setup (COMPLETED)
- System dependencies installed
- Python virtual environment created
- All required packages installed
- Project structure created
- Environment configuration ready

### 🔄 Phase 2: Database Design (IN PROGRESS)
- Database schema design
- SQLAlchemy model implementation
- Synthetic data generation
- Migration system setup

### ⏳ Phase 3: Core Services (PLANNED)
- Ollama integration
- Redis configuration
- Twilio voice integration
- Multi-agent AI system
- Flask API development

### ⏳ Phase 4: Frontend Development (PLANNED)
- React application setup
- Dashboard implementation
- Real-time monitoring
- User interface components

### ⏳ Phase 5: Integration & Testing (PLANNED)
- System integration
- Performance optimization
- Testing framework
- Quality assurance

## Quick Start Commands

```bash
# Activate environment
source venv/bin/activate

# Start Redis (if not running)
sudo systemctl start redis-server

# Start Ollama service
ollama serve

# Install frontend dependencies (when ready)
cd frontend && npm install

# Run backend development server (when ready)
cd backend && python run.py

# Run frontend development server (when ready)
cd frontend && npm start
```

## Configuration Notes

### Model Configuration
The system uses a pluggable model architecture. To switch models:
1. Pull new model: `ollama pull model_name:size`
2. Update `OLLAMA_DEFAULT_MODEL` in `.env`
3. Restart the application

### Performance Tuning
- Adjust `OLLAMA_MAX_TOKENS` based on GPU memory
- Modify `MAX_CONCURRENT_CALLS` and `MAX_CONCURRENT_CHATS` based on system capacity
- Configure `WHISPER_MODEL` size (tiny/base/small/medium/large) based on accuracy vs speed needs

## Support & Documentation

This project includes comprehensive documentation for:
- API endpoints with OpenAPI/Swagger
- Agent system architecture
- Database schema and relationships
- Deployment procedures
- Troubleshooting guides

## License

This project is developed for educational and demonstration purposes.

---

**Next Steps**: 
1. Add your Twilio credentials to the `.env` file
2. Run the database setup script (when available)
3. Start the development servers

For questions or issues, refer to the troubleshooting documentation or create an issue in the project repository.
