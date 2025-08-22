"""
Communication Models
Handles interactions, agents, call logs, and chat sessions
"""

from enum import Enum
from sqlalchemy import Enum as SQLEnum, Text
from . import db, BaseModel


class InteractionType(Enum):
    """Interaction type enumeration"""
    PHONE_CALL = "phone_call"
    CHAT_MESSAGE = "chat_message"
    EMAIL = "email"
    INTERNAL_NOTE = "internal_note"
    SYSTEM_EVENT = "system_event"


class InteractionDirection(Enum):
    """Interaction direction enumeration"""
    INBOUND = "inbound"
    OUTBOUND = "outbound"
    INTERNAL = "internal"


class CallStatus(Enum):
    """Call status enumeration"""
    INITIATED = "initiated"
    RINGING = "ringing"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    BUSY = "busy"
    NO_ANSWER = "no_answer"
    FAILED = "failed"


class ChatStatus(Enum):
    """Chat session status enumeration"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    ENDED = "ended"
    TRANSFERRED = "transferred"


class AgentStatus(Enum):
    """Agent status enumeration"""
    AVAILABLE = "available"
    BUSY = "busy"
    AWAY = "away"
    OFFLINE = "offline"


class AgentRole(Enum):
    """Agent role enumeration"""
    AGENT = "agent"
    SUPERVISOR = "supervisor"
    ADMIN = "admin"
    AI_AGENT = "ai_agent"


class Interaction(BaseModel):
    """Interaction model for tracking all customer communications"""
    __tablename__ = 'interactions'
    
    # Basic Information
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=False, index=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey('tickets.id'), nullable=True, index=True)
    agent_id = db.Column(db.Integer, db.ForeignKey('agents.id'), nullable=True, index=True)
    
    # Interaction Details
    type = db.Column(SQLEnum(InteractionType), nullable=False, index=True)
    direction = db.Column(SQLEnum(InteractionDirection), nullable=False)
    subject = db.Column(db.String(255), nullable=True)
    content = db.Column(Text, nullable=False)
    
    # Metadata
    channel = db.Column(db.String(50), nullable=True)  # phone, web, mobile app, etc.
    duration_seconds = db.Column(db.Integer, nullable=True)
    
    # Sentiment Analysis
    sentiment_score = db.Column(db.Float, nullable=True)  # -1 to 1
    sentiment_label = db.Column(db.String(20), nullable=True)  # positive, negative, neutral
    
    # Contact Information
    contact_phone = db.Column(db.String(20), nullable=True)
    contact_email = db.Column(db.String(255), nullable=True)
    
    # File Attachments
    attachments = db.Column(Text, nullable=True)  # JSON array of file URLs
    
    # System Information
    ip_address = db.Column(db.String(45), nullable=True)
    user_agent = db.Column(db.String(500), nullable=True)
    
    def get_attachments(self):
        """Get attachments as list"""
        import json
        return json.loads(self.attachments) if self.attachments else []
    
    def add_attachment(self, file_url):
        """Add attachment URL"""
        attachments = self.get_attachments()
        if file_url not in attachments:
            attachments.append(file_url)
            import json
            self.attachments = json.dumps(attachments)
            self.save()
    
    def to_dict(self):
        """Convert interaction to dictionary"""
        data = super().to_dict()
        data['type'] = self.type.value if self.type else None
        data['direction'] = self.direction.value if self.direction else None
        data['attachments'] = self.get_attachments()
        return data
    
    @classmethod
    def get_by_customer(cls, customer_id, limit=50):
        """Get interactions for specific customer"""
        return cls.query.filter_by(customer_id=customer_id).order_by(cls.created_at.desc()).limit(limit).all()
    
    @classmethod
    def get_by_ticket(cls, ticket_id, limit=50):
        """Get interactions for specific ticket"""
        return cls.query.filter_by(ticket_id=ticket_id).order_by(cls.created_at.asc()).limit(limit).all()


class Agent(BaseModel):
    """Agent model for customer service representatives"""
    __tablename__ = 'agents'
    
    # Basic Information
    username = db.Column(db.String(100), unique=True, nullable=False, index=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    
    # Agent Details
    role = db.Column(SQLEnum(AgentRole), default=AgentRole.AGENT, nullable=False)
    status = db.Column(SQLEnum(AgentStatus), default=AgentStatus.OFFLINE, nullable=False)
    team = db.Column(db.String(100), nullable=True)
    department = db.Column(db.String(100), nullable=True)
    
    # Contact Information
    phone = db.Column(db.String(20), nullable=True)
    extension = db.Column(db.String(10), nullable=True)
    
    # Skills and Specialization
    skills = db.Column(Text, nullable=True)  # JSON array of skills
    languages = db.Column(Text, nullable=True)  # JSON array of languages
    specializations = db.Column(Text, nullable=True)  # JSON array of specializations
    
    # Performance Metrics
    total_tickets_handled = db.Column(db.Integer, default=0, nullable=False)
    total_calls_handled = db.Column(db.Integer, default=0, nullable=False)
    total_chats_handled = db.Column(db.Integer, default=0, nullable=False)
    average_rating = db.Column(db.Float, default=0.0, nullable=False)
    
    # Availability
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    last_login = db.Column(db.DateTime, nullable=True)
    last_activity = db.Column(db.DateTime, nullable=True)
    
    # Settings
    max_concurrent_chats = db.Column(db.Integer, default=3, nullable=False)
    auto_assign_tickets = db.Column(db.Boolean, default=True, nullable=False)
    
    # Relationships
    assigned_tickets = db.relationship('Ticket', backref='assigned_agent', lazy='dynamic')
    interactions = db.relationship('Interaction', backref='agent', lazy='dynamic')
    call_logs = db.relationship('CallLog', backref='agent', lazy='dynamic')
    chat_sessions = db.relationship('ChatSession', backref='agent', lazy='dynamic')
    
    @property
    def full_name(self):
        """Get agent's full name"""
        return f"{self.first_name} {self.last_name}"
    
    def get_skills(self):
        """Get skills as list"""
        import json
        return json.loads(self.skills) if self.skills else []
    
    def add_skill(self, skill):
        """Add skill to agent"""
        skills = self.get_skills()
        if skill not in skills:
            skills.append(skill)
            import json
            self.skills = json.dumps(skills)
            self.save()
    
    def update_status(self, new_status):
        """Update agent status"""
        self.status = new_status
        from datetime import datetime, timezone
        self.last_activity = datetime.now(timezone.utc)
        self.save()
    
    def to_dict(self, include_stats=False):
        """Convert agent to dictionary"""
        data = super().to_dict()
        data['full_name'] = self.full_name
        data['role'] = self.role.value if self.role else None
        data['status'] = self.status.value if self.status else None
        data['skills'] = self.get_skills()
        
        if include_stats:
            data['active_tickets'] = self.assigned_tickets.filter_by(status='open').count()
            data['total_interactions'] = self.interactions.count()
        
        return data


class CallLog(BaseModel):
    """Call log model for tracking phone interactions"""
    __tablename__ = 'call_logs'
    
    # Basic Information
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=True, index=True)
    agent_id = db.Column(db.Integer, db.ForeignKey('agents.id'), nullable=True, index=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey('tickets.id'), nullable=True, index=True)
    
    # Call Details
    call_id = db.Column(db.String(100), unique=True, nullable=False, index=True)
    from_number = db.Column(db.String(20), nullable=False, index=True)
    to_number = db.Column(db.String(20), nullable=False, index=True)
    direction = db.Column(SQLEnum(InteractionDirection), nullable=False)
    status = db.Column(SQLEnum(CallStatus), nullable=False, index=True)
    
    # Timing Information
    start_time = db.Column(db.DateTime, nullable=True)
    end_time = db.Column(db.DateTime, nullable=True)
    duration_seconds = db.Column(db.Integer, nullable=True)
    wait_time_seconds = db.Column(db.Integer, default=0, nullable=False)
    
    # Call Content
    recording_url = db.Column(db.String(500), nullable=True)
    transcription = db.Column(Text, nullable=True)
    summary = db.Column(Text, nullable=True)
    
    # Quality Metrics
    audio_quality_score = db.Column(db.Float, nullable=True)
    customer_satisfaction = db.Column(db.Integer, nullable=True)  # 1-5
    
    # System Information
    twilio_call_sid = db.Column(db.String(100), nullable=True)
    
    @property
    def duration_formatted(self):
        """Get formatted duration"""
        if self.duration_seconds:
            minutes = self.duration_seconds // 60
            seconds = self.duration_seconds % 60
            return f"{minutes:02d}:{seconds:02d}"
        return "00:00"
    
    def to_dict(self):
        """Convert call log to dictionary"""
        data = super().to_dict()
        data['direction'] = self.direction.value if self.direction else None
        data['status'] = self.status.value if self.status else None
        data['duration_formatted'] = self.duration_formatted
        return data


class ChatSession(BaseModel):
    """Chat session model for tracking text-based conversations"""
    __tablename__ = 'chat_sessions'
    
    # Basic Information
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=False, index=True)
    agent_id = db.Column(db.Integer, db.ForeignKey('agents.id'), nullable=True, index=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey('tickets.id'), nullable=True, index=True)
    
    # Session Details
    session_id = db.Column(db.String(100), unique=True, nullable=False, index=True)
    status = db.Column(SQLEnum(ChatStatus), default=ChatStatus.ACTIVE, nullable=False)
    
    # Timing Information
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=True)
    last_activity = db.Column(db.DateTime, nullable=True)
    
    # Session Content
    messages = db.Column(Text, nullable=True)  # JSON array of messages
    summary = db.Column(Text, nullable=True)
    
    # Metrics
    total_messages = db.Column(db.Integer, default=0, nullable=False)
    customer_satisfaction = db.Column(db.Integer, nullable=True)  # 1-5
    
    # System Information
    ip_address = db.Column(db.String(45), nullable=True)
    user_agent = db.Column(db.String(500), nullable=True)
    
    def get_messages(self):
        """Get messages as list"""
        import json
        return json.loads(self.messages) if self.messages else []
    
    def add_message(self, sender, content, timestamp=None):
        """Add message to chat session"""
        if timestamp is None:
            from datetime import datetime, timezone
            timestamp = datetime.now(timezone.utc).isoformat()
        
        messages = self.get_messages()
        message = {
            'sender': sender,
            'content': content,
            'timestamp': timestamp
        }
        messages.append(message)
        
        import json
        self.messages = json.dumps(messages)
        self.total_messages = len(messages)
        self.last_activity = timestamp
        self.save()
    
    def to_dict(self, include_messages=False):
        """Convert chat session to dictionary"""
        data = super().to_dict()
        data['status'] = self.status.value if self.status else None
        
        if include_messages:
            data['messages'] = self.get_messages()
        
        return data
