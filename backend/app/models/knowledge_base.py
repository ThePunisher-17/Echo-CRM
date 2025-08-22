"""
Knowledge Base Model
Handles FAQ, SOP, and product information for AI agents
"""

from enum import Enum
from sqlalchemy import Enum as SQLEnum, Text
from . import db, BaseModel


class KnowledgeCategory(Enum):
    """Knowledge category enumeration"""
    FAQ = "faq"
    SOP = "sop"
    PRODUCT_INFO = "product_info"
    TROUBLESHOOTING = "troubleshooting"
    POLICY = "policy"
    PROCEDURE = "procedure"
    TRAINING = "training"


class KnowledgeStatus(Enum):
    """Knowledge article status enumeration"""
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"
    REVIEW_PENDING = "review_pending"


class KnowledgeArticle(BaseModel):
    """Knowledge base article model"""
    __tablename__ = 'knowledge_base'
    
    # Basic Information
    title = db.Column(db.String(255), nullable=False, index=True)
    content = db.Column(Text, nullable=False)
    summary = db.Column(db.Text, nullable=True)
    
    # Categorization
    category = db.Column(SQLEnum(KnowledgeCategory), nullable=False, index=True)
    subcategory = db.Column(db.String(100), nullable=True)
    tags = db.Column(Text, nullable=True)  # JSON array
    
    # Status and Workflow
    status = db.Column(SQLEnum(KnowledgeStatus), default=KnowledgeStatus.DRAFT, nullable=False)
    
    # Authoring Information
    author = db.Column(db.String(255), nullable=False)
    reviewer = db.Column(db.String(255), nullable=True)
    last_updated_by = db.Column(db.String(255), nullable=True)
    
    # Versioning
    version = db.Column(db.String(20), default="1.0", nullable=False)
    revision_notes = db.Column(Text, nullable=True)
    
    # Usage Analytics
    view_count = db.Column(db.Integer, default=0, nullable=False)
    helpful_votes = db.Column(db.Integer, default=0, nullable=False)
    not_helpful_votes = db.Column(db.Integer, default=0, nullable=False)
    
    # SEO and Search
    keywords = db.Column(Text, nullable=True)
    meta_description = db.Column(Text, nullable=True)
    
    # Content Organization
    sort_order = db.Column(db.Integer, default=0, nullable=False)
    is_featured = db.Column(db.Boolean, default=False, nullable=False)
    
    # Vector Embeddings (for semantic search)
    embedding = db.Column(Text, nullable=True)  # JSON array of floats
    
    def get_tags(self):
        """Get tags as list"""
        import json
        return json.loads(self.tags) if self.tags else []
    
    def set_tags(self, tags_list):
        """Set tags from list"""
        import json
        self.tags = json.dumps(tags_list)
    
    def add_tag(self, tag):
        """Add a tag"""
        tags = self.get_tags()
        if tag not in tags:
            tags.append(tag)
            self.set_tags(tags)
            self.save()
    
    def increment_view_count(self):
        """Increment view count"""
        self.view_count += 1
        self.save()
    
    def add_helpful_vote(self):
        """Add helpful vote"""
        self.helpful_votes += 1
        self.save()
    
    def add_not_helpful_vote(self):
        """Add not helpful vote"""
        self.not_helpful_votes += 1
        self.save()
    
    @property
    def helpfulness_ratio(self):
        """Calculate helpfulness ratio"""
        total_votes = self.helpful_votes + self.not_helpful_votes
        if total_votes == 0:
            return 0.0
        return self.helpful_votes / total_votes
    
    def get_embedding(self):
        """Get embedding as list of floats"""
        import json
        return json.loads(self.embedding) if self.embedding else []
    
    def set_embedding(self, embedding_list):
        """Set embedding from list of floats"""
        import json
        self.embedding = json.dumps(embedding_list)
        self.save()
    
    def to_dict(self, include_content=True):
        """Convert to dictionary"""
        data = super().to_dict()
        data['category'] = self.category.value if self.category else None
        data['status'] = self.status.value if self.status else None
        data['tags'] = self.get_tags()
        data['helpfulness_ratio'] = self.helpfulness_ratio
        
        if not include_content:
            data.pop('content', None)
            data.pop('embedding', None)
        
        return data
    
    @classmethod
    def search_by_text(cls, query, limit=10):
        """Search articles by text"""
        search_filter = db.or_(
            cls.title.ilike(f'%{query}%'),
            cls.content.ilike(f'%{query}%'),
            cls.summary.ilike(f'%{query}%'),
            cls.keywords.ilike(f'%{query}%')
        )
        return cls.query.filter(
            search_filter,
            cls.status == KnowledgeStatus.PUBLISHED
        ).order_by(cls.view_count.desc()).limit(limit).all()
    
    @classmethod
    def get_by_category(cls, category, limit=50):
        """Get articles by category"""
        return cls.query.filter_by(
            category=category,
            status=KnowledgeStatus.PUBLISHED
        ).order_by(cls.sort_order, cls.view_count.desc()).limit(limit).all()
    
    @classmethod
    def get_featured(cls, limit=5):
        """Get featured articles"""
        return cls.query.filter_by(
            is_featured=True,
            status=KnowledgeStatus.PUBLISHED
        ).order_by(cls.view_count.desc()).limit(limit).all()
    
    @classmethod
    def get_most_helpful(cls, limit=10):
        """Get most helpful articles"""
        return cls.query.filter(
            cls.status == KnowledgeStatus.PUBLISHED,
            cls.helpful_votes > 0
        ).order_by((cls.helpful_votes / (cls.helpful_votes + cls.not_helpful_votes)).desc()).limit(limit).all()
    
    def __repr__(self):
        return f"<KnowledgeArticle(id={self.id}, title='{self.title}')>"
