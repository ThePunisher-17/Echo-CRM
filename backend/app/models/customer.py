"""
Customer Model
Handles customer profile information and preferences
"""

from enum import Enum
from sqlalchemy import Enum as SQLEnum
from . import db, BaseModel


class CustomerStatus(Enum):
    """Customer status enumeration"""
    ACTIVE = "active"
    INACTIVE = "inactive" 
    BLOCKED = "blocked"
    VIP = "vip"


class PreferredContactMethod(Enum):
    """Preferred contact method enumeration"""
    PHONE = "phone"
    EMAIL = "email"
    SMS = "sms"
    CHAT = "chat"


class Customer(BaseModel):
    """Customer model for CRM system"""
    __tablename__ = 'customers'
    
    # Basic Information
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(20), nullable=True, index=True)
    
    # Address Information
    address_line1 = db.Column(db.String(255), nullable=True)
    address_line2 = db.Column(db.String(255), nullable=True)
    city = db.Column(db.String(100), nullable=True)
    state = db.Column(db.String(100), nullable=True)
    postal_code = db.Column(db.String(20), nullable=True)
    country = db.Column(db.String(100), nullable=True, default='United States')
    
    # Customer Status and Preferences
    status = db.Column(SQLEnum(CustomerStatus), default=CustomerStatus.ACTIVE, nullable=False)
    preferred_contact_method = db.Column(SQLEnum(PreferredContactMethod), 
                                       default=PreferredContactMethod.EMAIL, nullable=False)
    
    # Customer Insights
    satisfaction_score = db.Column(db.Float, default=0.0, nullable=False)
    lifetime_value = db.Column(db.Decimal(10, 2), default=0.00, nullable=False)
    total_orders = db.Column(db.Integer, default=0, nullable=False)
    total_interactions = db.Column(db.Integer, default=0, nullable=False)
    
    # Customer Preferences
    marketing_opt_in = db.Column(db.Boolean, default=True, nullable=False)
    newsletter_subscription = db.Column(db.Boolean, default=False, nullable=False)
    sms_notifications = db.Column(db.Boolean, default=False, nullable=False)
    
    # Notes and Tags
    notes = db.Column(db.Text, nullable=True)
    tags = db.Column(db.Text, nullable=True)  # JSON stored as text for simplicity
    
    # Relationships
    orders = db.relationship('Order', backref='customer', lazy='dynamic', cascade='all, delete-orphan')
    tickets = db.relationship('Ticket', backref='customer', lazy='dynamic', cascade='all, delete-orphan')
    interactions = db.relationship('Interaction', backref='customer', lazy='dynamic', cascade='all, delete-orphan')
    call_logs = db.relationship('CallLog', backref='customer', lazy='dynamic', cascade='all, delete-orphan')
    chat_sessions = db.relationship('ChatSession', backref='customer', lazy='dynamic', cascade='all, delete-orphan')
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
    
    @property
    def full_name(self):
        """Get full name of customer"""
        return f"{self.first_name} {self.last_name}"
    
    @property
    def full_address(self):
        """Get formatted full address"""
        address_parts = []
        if self.address_line1:
            address_parts.append(self.address_line1)
        if self.address_line2:
            address_parts.append(self.address_line2)
        if self.city:
            address_parts.append(self.city)
        if self.state:
            address_parts.append(self.state)
        if self.postal_code:
            address_parts.append(self.postal_code)
        if self.country:
            address_parts.append(self.country)
        
        return ", ".join(address_parts)
    
    def update_satisfaction_score(self, score):
        """Update customer satisfaction score"""
        if 0 <= score <= 5:
            self.satisfaction_score = score
            self.save()
    
    def increment_interactions(self):
        """Increment total interactions count"""
        self.total_interactions += 1
        self.save()
    
    def add_tag(self, tag):
        """Add a tag to customer"""
        import json
        current_tags = json.loads(self.tags) if self.tags else []
        if tag not in current_tags:
            current_tags.append(tag)
            self.tags = json.dumps(current_tags)
            self.save()
    
    def remove_tag(self, tag):
        """Remove a tag from customer"""
        import json
        current_tags = json.loads(self.tags) if self.tags else []
        if tag in current_tags:
            current_tags.remove(tag)
            self.tags = json.dumps(current_tags)
            self.save()
    
    def get_tags(self):
        """Get customer tags as list"""
        import json
        return json.loads(self.tags) if self.tags else []
    
    def get_recent_orders(self, limit=5):
        """Get recent orders for customer"""
        return self.orders.order_by('created_at DESC').limit(limit).all()
    
    def get_recent_tickets(self, limit=5):
        """Get recent support tickets"""
        return self.tickets.order_by('created_at DESC').limit(limit).all()
    
    def get_recent_interactions(self, limit=10):
        """Get recent customer interactions"""
        return self.interactions.order_by('created_at DESC').limit(limit).all()
    
    def to_dict(self, include_relationships=False):
        """Convert customer to dictionary"""
        data = super().to_dict()
        data['full_name'] = self.full_name
        data['full_address'] = self.full_address
        data['tags'] = self.get_tags()
        data['status'] = self.status.value if self.status else None
        data['preferred_contact_method'] = self.preferred_contact_method.value if self.preferred_contact_method else None
        
        if include_relationships:
            data['recent_orders'] = [order.to_dict() for order in self.get_recent_orders()]
            data['recent_tickets'] = [ticket.to_dict() for ticket in self.get_recent_tickets()]
            data['recent_interactions'] = [interaction.to_dict() for interaction in self.get_recent_interactions()]
        
        return data
    
    @classmethod
    def search(cls, query, limit=50):
        """Search customers by name, email, or phone"""
        search_filter = db.or_(
            cls.first_name.ilike(f'%{query}%'),
            cls.last_name.ilike(f'%{query}%'),
            cls.email.ilike(f'%{query}%'),
            cls.phone.ilike(f'%{query}%')
        )
        return cls.query.filter(search_filter).limit(limit).all()
    
    @classmethod
    def get_by_email(cls, email):
        """Get customer by email"""
        return cls.query.filter_by(email=email).first()
    
    @classmethod
    def get_by_phone(cls, phone):
        """Get customer by phone number"""
        return cls.query.filter_by(phone=phone).first()
    
    @classmethod
    def get_vip_customers(cls):
        """Get all VIP customers"""
        return cls.query.filter_by(status=CustomerStatus.VIP).all()
    
    @classmethod
    def get_high_value_customers(cls, threshold=1000):
        """Get customers with lifetime value above threshold"""
        return cls.query.filter(cls.lifetime_value >= threshold).all()
    
    def __repr__(self):
        return f"<Customer(id={self.id}, name='{self.full_name}', email='{self.email}')>"
