"""
Ticket Model
Handles customer service tickets and support requests
"""

from enum import Enum
from sqlalchemy import Enum as SQLEnum
from . import db, BaseModel


class TicketStatus(Enum):
    """Ticket status enumeration"""
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    PENDING_CUSTOMER = "pending_customer"
    RESOLVED = "resolved"
    CLOSED = "closed"
    ESCALATED = "escalated"


class TicketPriority(Enum):
    """Ticket priority enumeration"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"
    CRITICAL = "critical"


class TicketCategory(Enum):
    """Ticket category enumeration"""
    PRODUCT_INQUIRY = "product_inquiry"
    ORDER_ISSUE = "order_issue"
    SHIPPING_PROBLEM = "shipping_problem"
    RETURN_REFUND = "return_refund"
    TECHNICAL_SUPPORT = "technical_support"
    BILLING_INQUIRY = "billing_inquiry"
    COMPLAINT = "complaint"
    FEATURE_REQUEST = "feature_request"
    GENERAL_INQUIRY = "general_inquiry"
    WARRANTY_CLAIM = "warranty_claim"


class TicketSource(Enum):
    """Ticket source enumeration"""
    PHONE_CALL = "phone_call"
    CHAT = "chat"
    EMAIL = "email"
    WEB_FORM = "web_form"
    SOCIAL_MEDIA = "social_media"
    INTERNAL = "internal"


class Ticket(BaseModel):
    """Ticket model for customer service management"""
    __tablename__ = 'tickets'
    
    # Ticket Identification
    ticket_number = db.Column(db.String(50), unique=True, nullable=False, index=True)
    
    # Customer and Relationship
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=False, index=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=True, index=True)
    
    # Ticket Details
    subject = db.Column(db.String(255), nullable=False, index=True)
    description = db.Column(db.Text, nullable=False)
    
    # Ticket Classification
    status = db.Column(SQLEnum(TicketStatus), default=TicketStatus.OPEN, nullable=False, index=True)
    priority = db.Column(SQLEnum(TicketPriority), default=TicketPriority.MEDIUM, nullable=False, index=True)
    category = db.Column(SQLEnum(TicketCategory), nullable=False, index=True)
    source = db.Column(SQLEnum(TicketSource), nullable=False, index=True)
    
    # Assignment and Ownership
    assigned_agent_id = db.Column(db.Integer, db.ForeignKey('agents.id'), nullable=True, index=True)
    assigned_team = db.Column(db.String(100), nullable=True)
    
    # Resolution Information
    resolution = db.Column(db.Text, nullable=True)
    resolution_date = db.Column(db.DateTime, nullable=True)
    first_response_date = db.Column(db.DateTime, nullable=True)
    
    # Customer Satisfaction
    customer_rating = db.Column(db.Integer, nullable=True)  # 1-5 rating
    customer_feedback = db.Column(db.Text, nullable=True)
    
    # SLA and Timing
    due_date = db.Column(db.DateTime, nullable=True)
    escalation_date = db.Column(db.DateTime, nullable=True)
    
    # Tags and Labels
    tags = db.Column(db.Text, nullable=True)  # JSON stored as text
    
    # Internal Notes and Communication
    internal_notes = db.Column(db.Text, nullable=True)
    last_activity_date = db.Column(db.DateTime, nullable=True)
    
    # Contact Information (if different from customer)
    contact_name = db.Column(db.String(255), nullable=True)
    contact_email = db.Column(db.String(255), nullable=True)
    contact_phone = db.Column(db.String(20), nullable=True)
    
    # Metrics
    total_interactions = db.Column(db.Integer, default=0, nullable=False)
    
    # Relationships
    interactions = db.relationship('Interaction', backref='ticket', lazy='dynamic', cascade='all, delete-orphan')
    order = db.relationship('Order', backref='tickets')
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.ticket_number:
            self.ticket_number = self.generate_ticket_number()
        
        # Set due date based on priority
        if not self.due_date:
            self.set_due_date_by_priority()
    
    @staticmethod
    def generate_ticket_number():
        """Generate unique ticket number"""
        import random
        import string
        from datetime import datetime
        
        # Format: TKT-YYYYMMDD-XXXXX
        date_str = datetime.now().strftime("%Y%m%d")
        random_str = ''.join(random.choices(string.digits, k=5))
        return f"TKT-{date_str}-{random_str}"
    
    def set_due_date_by_priority(self):
        """Set due date based on ticket priority"""
        from datetime import datetime, timezone, timedelta
        
        current_time = datetime.now(timezone.utc)
        sla_hours = {
            TicketPriority.CRITICAL: 2,    # 2 hours
            TicketPriority.URGENT: 4,      # 4 hours
            TicketPriority.HIGH: 24,       # 1 day
            TicketPriority.MEDIUM: 72,     # 3 days
            TicketPriority.LOW: 168        # 7 days
        }
        
        hours = sla_hours.get(self.priority, 72)
        self.due_date = current_time + timedelta(hours=hours)
    
    def is_overdue(self):
        """Check if ticket is overdue"""
        from datetime import datetime, timezone
        if self.due_date and self.status not in [TicketStatus.RESOLVED, TicketStatus.CLOSED]:
            return datetime.now(timezone.utc) > self.due_date.replace(tzinfo=timezone.utc)
        return False
    
    def should_escalate(self):
        """Check if ticket should be escalated"""
        # Escalate if overdue by more than 50% of SLA time
        if self.is_overdue():
            from datetime import datetime, timezone
            current_time = datetime.now(timezone.utc)
            if self.due_date:
                overdue_time = current_time - self.due_date.replace(tzinfo=timezone.utc)
                sla_time = self.due_date.replace(tzinfo=timezone.utc) - self.created_at.replace(tzinfo=timezone.utc)
                if overdue_time > sla_time * 0.5:
                    return True
        return False
    
    def assign_to_agent(self, agent_id, notes=None):
        """Assign ticket to an agent"""
        old_agent = self.assigned_agent_id
        self.assigned_agent_id = agent_id
        
        if notes:
            self.add_internal_note(f"Ticket assigned from agent {old_agent} to agent {agent_id}: {notes}")
        
        self.save()
        return self
    
    def update_status(self, new_status, notes=None, agent_id=None):
        """Update ticket status with optional notes"""
        old_status = self.status
        self.status = new_status
        
        from datetime import datetime, timezone
        current_time = datetime.now(timezone.utc)
        
        # Set resolution date if resolved
        if new_status in [TicketStatus.RESOLVED, TicketStatus.CLOSED]:
            self.resolution_date = current_time
        
        # Update last activity
        self.last_activity_date = current_time
        
        if notes:
            self.add_internal_note(f"Status changed from {old_status.value} to {new_status.value}: {notes}")
        
        self.save()
        return self
    
    def add_internal_note(self, note, agent_id=None):
        """Add internal note to ticket"""
        from datetime import datetime, timezone
        current_time = datetime.now(timezone.utc)
        
        current_notes = self.internal_notes or ""
        agent_info = f" (Agent {agent_id})" if agent_id else ""
        new_note = f"\n[{current_time.isoformat()}]{agent_info} {note}"
        self.internal_notes = current_notes + new_note
        
        self.last_activity_date = current_time
        self.save()
    
    def set_customer_rating(self, rating, feedback=None):
        """Set customer satisfaction rating"""
        if 1 <= rating <= 5:
            self.customer_rating = rating
            if feedback:
                self.customer_feedback = feedback
            self.save()
    
    def get_tags(self):
        """Get ticket tags as list"""
        import json
        return json.loads(self.tags) if self.tags else []
    
    def set_tags(self, tags_list):
        """Set ticket tags from list"""
        import json
        self.tags = json.dumps(tags_list)
        self.save()
    
    def add_tag(self, tag):
        """Add a tag to ticket"""
        tags = self.get_tags()
        if tag not in tags:
            tags.append(tag)
            self.set_tags(tags)
    
    def remove_tag(self, tag):
        """Remove a tag from ticket"""
        tags = self.get_tags()
        if tag in tags:
            tags.remove(tag)
            self.set_tags(tags)
    
    def calculate_response_time(self):
        """Calculate time to first response"""
        if self.first_response_date:
            response_time = self.first_response_date - self.created_at
            return response_time.total_seconds() / 3600  # Return hours
        return None
    
    def calculate_resolution_time(self):
        """Calculate total resolution time"""
        if self.resolution_date:
            resolution_time = self.resolution_date - self.created_at
            return resolution_time.total_seconds() / 3600  # Return hours
        return None
    
    def get_recent_interactions(self, limit=10):
        """Get recent interactions for this ticket"""
        return self.interactions.order_by(Interaction.created_at.desc()).limit(limit).all()
    
    def to_dict(self, include_relationships=False):
        """Convert ticket to dictionary"""
        data = super().to_dict()
        data['status'] = self.status.value if self.status else None
        data['priority'] = self.priority.value if self.priority else None
        data['category'] = self.category.value if self.category else None
        data['source'] = self.source.value if self.source else None
        data['tags'] = self.get_tags()
        data['is_overdue'] = self.is_overdue()
        data['should_escalate'] = self.should_escalate()
        data['response_time_hours'] = self.calculate_response_time()
        data['resolution_time_hours'] = self.calculate_resolution_time()
        
        if include_relationships:
            data['customer'] = self.customer.to_dict() if self.customer else None
            data['order'] = self.order.to_dict() if self.order else None
            data['recent_interactions'] = [interaction.to_dict() for interaction in self.get_recent_interactions()]
        
        return data
    
    @classmethod
    def get_by_ticket_number(cls, ticket_number):
        """Get ticket by ticket number"""
        return cls.query.filter_by(ticket_number=ticket_number).first()
    
    @classmethod
    def get_by_customer(cls, customer_id, limit=10):
        """Get tickets for a specific customer"""
        return cls.query.filter_by(customer_id=customer_id).order_by(cls.created_at.desc()).limit(limit).all()
    
    @classmethod
    def get_by_status(cls, status, limit=100):
        """Get tickets by status"""
        return cls.query.filter_by(status=status).order_by(cls.created_at.desc()).limit(limit).all()
    
    @classmethod
    def get_by_priority(cls, priority, limit=100):
        """Get tickets by priority"""
        return cls.query.filter_by(priority=priority).order_by(cls.created_at.desc()).limit(limit).all()
    
    @classmethod
    def get_by_agent(cls, agent_id, limit=50):
        """Get tickets assigned to specific agent"""
        return cls.query.filter_by(assigned_agent_id=agent_id).order_by(cls.created_at.desc()).limit(limit).all()
    
    @classmethod
    def get_overdue_tickets(cls):
        """Get all overdue tickets"""
        from datetime import datetime, timezone
        current_time = datetime.now(timezone.utc)
        return cls.query.filter(
            cls.due_date < current_time,
            cls.status.notin_([TicketStatus.RESOLVED, TicketStatus.CLOSED])
        ).order_by(cls.due_date.asc()).all()
    
    @classmethod
    def get_unassigned_tickets(cls):
        """Get unassigned tickets"""
        return cls.query.filter_by(assigned_agent_id=None).order_by(cls.created_at.desc()).all()
    
    @classmethod
    def search(cls, query, limit=50):
        """Search tickets by number, subject, or description"""
        search_filter = db.or_(
            cls.ticket_number.ilike(f'%{query}%'),
            cls.subject.ilike(f'%{query}%'),
            cls.description.ilike(f'%{query}%')
        )
        return cls.query.filter(search_filter).limit(limit).all()
    
    def __repr__(self):
        return f"<Ticket(id={self.id}, number='{self.ticket_number}', status='{self.status.value if self.status else None}')>"
