"""
Echo-CRM Database Models
SQLAlchemy models for the customer service platform
"""

from datetime import datetime, timezone
from sqlalchemy import func
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class BaseModel(db.Model):
    """Base model with common fields"""
    __abstract__ = True
    
    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), 
                          onupdate=lambda: datetime.now(timezone.utc), nullable=False)
    
    def save(self):
        """Save the model to database"""
        try:
            db.session.add(self)
            db.session.commit()
            return self
        except Exception as e:
            db.session.rollback()
            raise e
    
    def delete(self):
        """Delete the model from database"""
        try:
            db.session.delete(self)
            db.session.commit()
            return True
        except Exception as e:
            db.session.rollback()
            raise e
    
    def to_dict(self, exclude=None):
        """Convert model to dictionary"""
        if exclude is None:
            exclude = []
        
        result = {}
        for column in self.__table__.columns:
            if column.name not in exclude:
                value = getattr(self, column.name)
                if isinstance(value, datetime):
                    value = value.isoformat()
                result[column.name] = value
        
        return result
    
    def update(self, **kwargs):
        """Update model with kwargs"""
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
        
        self.updated_at = datetime.now(timezone.utc)
        return self.save()
    
    @classmethod
    def get_by_id(cls, id):
        """Get model by ID"""
        return cls.query.get(id)
    
    @classmethod
    def get_all(cls, limit=None, offset=None):
        """Get all models with optional pagination"""
        query = cls.query.order_by(cls.created_at.desc())
        if offset:
            query = query.offset(offset)
        if limit:
            query = query.limit(limit)
        return query.all()
    
    def __repr__(self):
        return f"<{self.__class__.__name__}(id={self.id})>"
