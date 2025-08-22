"""
Product Model
Handles product information for electronics e-commerce platform
"""

from enum import Enum
from sqlalchemy import Enum as SQLEnum
from . import db, BaseModel


class ProductCategory(Enum):
    """Product category enumeration"""
    LAPTOPS = "laptops"
    SMARTPHONES = "smartphones"
    TABLETS = "tablets"
    ACCESSORIES = "accessories"
    AUDIO = "audio"
    MONITORS = "monitors"
    GAMING = "gaming"
    WEARABLES = "wearables"
    COMPONENTS = "components"


class ProductStatus(Enum):
    """Product status enumeration"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    DISCONTINUED = "discontinued"
    OUT_OF_STOCK = "out_of_stock"


class Product(BaseModel):
    """Product model for electronics inventory"""
    __tablename__ = 'products'
    
    # Basic Product Information
    name = db.Column(db.String(255), nullable=False, index=True)
    sku = db.Column(db.String(50), unique=True, nullable=False, index=True)
    description = db.Column(db.Text, nullable=True)
    brand = db.Column(db.String(100), nullable=False, index=True)
    model = db.Column(db.String(100), nullable=True)
    
    # Categorization
    category = db.Column(SQLEnum(ProductCategory), nullable=False, index=True)
    subcategory = db.Column(db.String(100), nullable=True)
    
    # Pricing and Inventory
    price = db.Column(db.Decimal(10, 2), nullable=False)
    cost = db.Column(db.Decimal(10, 2), nullable=True)  # Cost for margin calculation
    msrp = db.Column(db.Decimal(10, 2), nullable=True)  # Manufacturer suggested retail price
    discount_percentage = db.Column(db.Float, default=0.0, nullable=False)
    stock_quantity = db.Column(db.Integer, default=0, nullable=False)
    low_stock_threshold = db.Column(db.Integer, default=10, nullable=False)
    
    # Product Status and Availability
    status = db.Column(SQLEnum(ProductStatus), default=ProductStatus.ACTIVE, nullable=False)
    is_featured = db.Column(db.Boolean, default=False, nullable=False)
    is_digital = db.Column(db.Boolean, default=False, nullable=False)
    
    # Product Specifications (JSON stored as text)
    specifications = db.Column(db.Text, nullable=True)
    features = db.Column(db.Text, nullable=True)
    
    # Dimensions and Weight
    length = db.Column(db.Float, nullable=True)  # in inches
    width = db.Column(db.Float, nullable=True)   # in inches
    height = db.Column(db.Float, nullable=True)  # in inches
    weight = db.Column(db.Float, nullable=True)  # in pounds
    
    # SEO and Marketing
    meta_title = db.Column(db.String(255), nullable=True)
    meta_description = db.Column(db.Text, nullable=True)
    keywords = db.Column(db.Text, nullable=True)
    
    # Product Images and Media
    image_urls = db.Column(db.Text, nullable=True)  # JSON array of image URLs
    video_url = db.Column(db.String(500), nullable=True)
    manual_url = db.Column(db.String(500), nullable=True)
    
    # Sales and Analytics
    total_sales = db.Column(db.Integer, default=0, nullable=False)
    total_revenue = db.Column(db.Decimal(12, 2), default=0.00, nullable=False)
    average_rating = db.Column(db.Float, default=0.0, nullable=False)
    total_reviews = db.Column(db.Integer, default=0, nullable=False)
    
    # Warranty and Support
    warranty_months = db.Column(db.Integer, default=12, nullable=False)
    warranty_type = db.Column(db.String(100), default="Standard", nullable=False)
    support_documentation = db.Column(db.Text, nullable=True)
    
    # Relationships
    order_items = db.relationship('OrderItem', backref='product', lazy='dynamic')
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
    
    @property
    def discounted_price(self):
        """Calculate discounted price"""
        if self.discount_percentage > 0:
            discount_amount = float(self.price) * (self.discount_percentage / 100)
            return round(float(self.price) - discount_amount, 2)
        return float(self.price)
    
    @property
    def profit_margin(self):
        """Calculate profit margin if cost is available"""
        if self.cost and self.price:
            margin = ((float(self.price) - float(self.cost)) / float(self.price)) * 100
            return round(margin, 2)
        return 0.0
    
    @property
    def is_low_stock(self):
        """Check if product is low in stock"""
        return self.stock_quantity <= self.low_stock_threshold
    
    @property
    def is_in_stock(self):
        """Check if product is in stock"""
        return self.stock_quantity > 0 and self.status == ProductStatus.ACTIVE
    
    def get_specifications(self):
        """Get product specifications as dictionary"""
        import json
        return json.loads(self.specifications) if self.specifications else {}
    
    def set_specifications(self, specs_dict):
        """Set product specifications from dictionary"""
        import json
        self.specifications = json.dumps(specs_dict)
    
    def get_features(self):
        """Get product features as list"""
        import json
        return json.loads(self.features) if self.features else []
    
    def set_features(self, features_list):
        """Set product features from list"""
        import json
        self.features = json.dumps(features_list)
    
    def get_image_urls(self):
        """Get product image URLs as list"""
        import json
        return json.loads(self.image_urls) if self.image_urls else []
    
    def set_image_urls(self, urls_list):
        """Set product image URLs from list"""
        import json
        self.image_urls = json.dumps(urls_list)
    
    def add_image_url(self, url):
        """Add an image URL"""
        urls = self.get_image_urls()
        if url not in urls:
            urls.append(url)
            self.set_image_urls(urls)
    
    def update_stock(self, quantity_change, reason="Manual adjustment"):
        """Update stock quantity"""
        old_quantity = self.stock_quantity
        self.stock_quantity += quantity_change
        
        # Ensure stock doesn't go below 0
        if self.stock_quantity < 0:
            self.stock_quantity = 0
        
        # Update status if out of stock
        if self.stock_quantity == 0:
            self.status = ProductStatus.OUT_OF_STOCK
        elif self.status == ProductStatus.OUT_OF_STOCK and self.stock_quantity > 0:
            self.status = ProductStatus.ACTIVE
        
        self.save()
        return self.stock_quantity
    
    def calculate_total_revenue(self):
        """Calculate total revenue from sales"""
        total = sum(item.total_price for item in self.order_items if item.order.status == 'completed')
        self.total_revenue = total
        self.save()
        return total
    
    def update_sales_stats(self):
        """Update sales statistics"""
        completed_items = [item for item in self.order_items if item.order.status == 'completed']
        self.total_sales = sum(item.quantity for item in completed_items)
        self.total_revenue = sum(item.total_price for item in completed_items)
        self.save()
    
    def to_dict(self, include_relationships=False):
        """Convert product to dictionary"""
        data = super().to_dict()
        data['category'] = self.category.value if self.category else None
        data['status'] = self.status.value if self.status else None
        data['discounted_price'] = self.discounted_price
        data['profit_margin'] = self.profit_margin
        data['is_low_stock'] = self.is_low_stock
        data['is_in_stock'] = self.is_in_stock
        data['specifications'] = self.get_specifications()
        data['features'] = self.get_features()
        data['image_urls'] = self.get_image_urls()
        
        if include_relationships:
            data['order_count'] = self.order_items.count()
        
        return data
    
    @classmethod
    def search(cls, query, limit=50):
        """Search products by name, brand, or SKU"""
        search_filter = db.or_(
            cls.name.ilike(f'%{query}%'),
            cls.brand.ilike(f'%{query}%'),
            cls.sku.ilike(f'%{query}%'),
            cls.model.ilike(f'%{query}%')
        )
        return cls.query.filter(search_filter).limit(limit).all()
    
    @classmethod
    def get_by_sku(cls, sku):
        """Get product by SKU"""
        return cls.query.filter_by(sku=sku).first()
    
    @classmethod
    def get_by_category(cls, category, limit=100):
        """Get products by category"""
        return cls.query.filter_by(category=category).limit(limit).all()
    
    @classmethod
    def get_featured_products(cls, limit=10):
        """Get featured products"""
        return cls.query.filter_by(is_featured=True, status=ProductStatus.ACTIVE).limit(limit).all()
    
    @classmethod
    def get_low_stock_products(cls):
        """Get products with low stock"""
        return cls.query.filter(cls.stock_quantity <= cls.low_stock_threshold).all()
    
    @classmethod
    def get_out_of_stock_products(cls):
        """Get out of stock products"""
        return cls.query.filter_by(status=ProductStatus.OUT_OF_STOCK).all()
    
    @classmethod
    def get_top_selling(cls, limit=10):
        """Get top selling products"""
        return cls.query.filter(cls.total_sales > 0).order_by(cls.total_sales.desc()).limit(limit).all()
    
    @classmethod
    def get_by_brand(cls, brand, limit=50):
        """Get products by brand"""
        return cls.query.filter_by(brand=brand).limit(limit).all()
    
    def __repr__(self):
        return f"<Product(id={self.id}, name='{self.name}', sku='{self.sku}')>"
