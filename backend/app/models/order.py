"""
Order and OrderItem Models
Handles e-commerce orders and order line items
"""

from enum import Enum
from sqlalchemy import Enum as SQLEnum
from . import db, BaseModel


class OrderStatus(Enum):
    """Order status enumeration"""
    PENDING = "pending"
    CONFIRMED = "confirmed"
    PROCESSING = "processing"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


class PaymentStatus(Enum):
    """Payment status enumeration"""
    PENDING = "pending"
    PAID = "paid"
    FAILED = "failed"
    REFUNDED = "refunded"
    PARTIALLY_REFUNDED = "partially_refunded"


class PaymentMethod(Enum):
    """Payment method enumeration"""
    CREDIT_CARD = "credit_card"
    DEBIT_CARD = "debit_card"
    PAYPAL = "paypal"
    BANK_TRANSFER = "bank_transfer"
    CASH_ON_DELIVERY = "cash_on_delivery"


class ShippingMethod(Enum):
    """Shipping method enumeration"""
    STANDARD = "standard"
    EXPRESS = "express"
    OVERNIGHT = "overnight"
    PICKUP = "pickup"


class Order(BaseModel):
    """Order model for e-commerce transactions"""
    __tablename__ = 'orders'
    
    # Order Identification
    order_number = db.Column(db.String(50), unique=True, nullable=False, index=True)
    
    # Customer Information
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=False, index=True)
    
    # Order Status
    status = db.Column(SQLEnum(OrderStatus), default=OrderStatus.PENDING, nullable=False, index=True)
    
    # Financial Information
    subtotal = db.Column(db.Decimal(10, 2), nullable=False, default=0.00)
    tax_amount = db.Column(db.Decimal(10, 2), nullable=False, default=0.00)
    shipping_cost = db.Column(db.Decimal(10, 2), nullable=False, default=0.00)
    discount_amount = db.Column(db.Decimal(10, 2), nullable=False, default=0.00)
    total_amount = db.Column(db.Decimal(10, 2), nullable=False, default=0.00)
    
    # Payment Information
    payment_status = db.Column(SQLEnum(PaymentStatus), default=PaymentStatus.PENDING, nullable=False)
    payment_method = db.Column(SQLEnum(PaymentMethod), nullable=True)
    payment_reference = db.Column(db.String(255), nullable=True)
    payment_date = db.Column(db.DateTime, nullable=True)
    
    # Shipping Information
    shipping_method = db.Column(SQLEnum(ShippingMethod), default=ShippingMethod.STANDARD, nullable=False)
    shipping_address = db.Column(db.Text, nullable=True)
    billing_address = db.Column(db.Text, nullable=True)
    tracking_number = db.Column(db.String(100), nullable=True)
    shipped_date = db.Column(db.DateTime, nullable=True)
    delivered_date = db.Column(db.DateTime, nullable=True)
    estimated_delivery_date = db.Column(db.Date, nullable=True)
    
    # Order Notes and Special Instructions
    customer_notes = db.Column(db.Text, nullable=True)
    internal_notes = db.Column(db.Text, nullable=True)
    special_instructions = db.Column(db.Text, nullable=True)
    
    # Discounts and Promotions
    coupon_code = db.Column(db.String(50), nullable=True)
    promotion_discount = db.Column(db.Decimal(10, 2), default=0.00, nullable=False)
    
    # Order Metrics
    total_items = db.Column(db.Integer, default=0, nullable=False)
    total_weight = db.Column(db.Float, default=0.0, nullable=False)
    
    # Customer Service
    is_priority = db.Column(db.Boolean, default=False, nullable=False)
    requires_signature = db.Column(db.Boolean, default=False, nullable=False)
    
    # Relationships
    items = db.relationship('OrderItem', backref='order', lazy='dynamic', cascade='all, delete-orphan')
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.order_number:
            self.order_number = self.generate_order_number()
    
    @staticmethod
    def generate_order_number():
        """Generate unique order number"""
        import random
        import string
        from datetime import datetime
        
        # Format: ORD-YYYYMMDD-XXXXX
        date_str = datetime.now().strftime("%Y%m%d")
        random_str = ''.join(random.choices(string.digits, k=5))
        return f"ORD-{date_str}-{random_str}"
    
    def calculate_totals(self):
        """Calculate order totals from order items"""
        items = list(self.items)
        
        # Calculate subtotal
        self.subtotal = sum(item.total_price for item in items)
        self.total_items = sum(item.quantity for item in items)
        self.total_weight = sum((item.quantity * (item.product.weight or 0)) for item in items)
        
        # Calculate tax (assuming 8.5% tax rate)
        tax_rate = 0.085
        self.tax_amount = round(float(self.subtotal) * tax_rate, 2)
        
        # Calculate shipping based on weight and method
        self.shipping_cost = self.calculate_shipping_cost()
        
        # Calculate total
        self.total_amount = (
            float(self.subtotal) + 
            float(self.tax_amount) + 
            float(self.shipping_cost) - 
            float(self.discount_amount)
        )
        
        self.save()
        return self.total_amount
    
    def calculate_shipping_cost(self):
        """Calculate shipping cost based on weight and method"""
        base_rates = {
            ShippingMethod.STANDARD: 5.99,
            ShippingMethod.EXPRESS: 15.99,
            ShippingMethod.OVERNIGHT: 29.99,
            ShippingMethod.PICKUP: 0.00
        }
        
        base_cost = base_rates.get(self.shipping_method, 5.99)
        
        # Add weight-based cost for heavy items (>10 lbs)
        if self.total_weight > 10:
            weight_surcharge = (self.total_weight - 10) * 2.00
            base_cost += weight_surcharge
        
        # Free shipping for orders over $100
        if float(self.subtotal) >= 100:
            base_cost = 0.00
        
        return round(base_cost, 2)
    
    def add_item(self, product, quantity, unit_price=None):
        """Add item to order"""
        if unit_price is None:
            unit_price = product.discounted_price
        
        # Check if item already exists
        existing_item = self.items.filter_by(product_id=product.id).first()
        if existing_item:
            existing_item.quantity += quantity
            existing_item.calculate_total()
        else:
            order_item = OrderItem(
                order=self,
                product=product,
                quantity=quantity,
                unit_price=unit_price
            )
            order_item.save()
        
        self.calculate_totals()
        return self
    
    def remove_item(self, product_id):
        """Remove item from order"""
        item = self.items.filter_by(product_id=product_id).first()
        if item:
            item.delete()
            self.calculate_totals()
        return self
    
    def update_status(self, new_status, notes=None):
        """Update order status with optional notes"""
        old_status = self.status
        self.status = new_status
        
        # Set timestamps based on status
        from datetime import datetime, timezone
        current_time = datetime.now(timezone.utc)
        
        if new_status == OrderStatus.SHIPPED:
            self.shipped_date = current_time
        elif new_status == OrderStatus.DELIVERED:
            self.delivered_date = current_time
        
        if notes:
            current_notes = self.internal_notes or ""
            self.internal_notes = f"{current_notes}\n[{current_time.isoformat()}] Status changed from {old_status.value} to {new_status.value}: {notes}"
        
        self.save()
        return self
    
    def can_be_cancelled(self):
        """Check if order can be cancelled"""
        return self.status in [OrderStatus.PENDING, OrderStatus.CONFIRMED]
    
    def can_be_refunded(self):
        """Check if order can be refunded"""
        return self.status in [OrderStatus.DELIVERED] and self.payment_status == PaymentStatus.PAID
    
    def get_shipping_address_dict(self):
        """Get shipping address as dictionary"""
        import json
        return json.loads(self.shipping_address) if self.shipping_address else {}
    
    def set_shipping_address(self, address_dict):
        """Set shipping address from dictionary"""
        import json
        self.shipping_address = json.dumps(address_dict)
    
    def get_billing_address_dict(self):
        """Get billing address as dictionary"""
        import json
        return json.loads(self.billing_address) if self.billing_address else {}
    
    def set_billing_address(self, address_dict):
        """Set billing address from dictionary"""
        import json
        self.billing_address = json.dumps(address_dict)
    
    def to_dict(self, include_items=False):
        """Convert order to dictionary"""
        data = super().to_dict()
        data['status'] = self.status.value if self.status else None
        data['payment_status'] = self.payment_status.value if self.payment_status else None
        data['payment_method'] = self.payment_method.value if self.payment_method else None
        data['shipping_method'] = self.shipping_method.value if self.shipping_method else None
        data['shipping_address'] = self.get_shipping_address_dict()
        data['billing_address'] = self.get_billing_address_dict()
        data['can_be_cancelled'] = self.can_be_cancelled()
        data['can_be_refunded'] = self.can_be_refunded()
        
        if include_items:
            data['items'] = [item.to_dict() for item in self.items]
        
        return data
    
    @classmethod
    def get_by_order_number(cls, order_number):
        """Get order by order number"""
        return cls.query.filter_by(order_number=order_number).first()
    
    @classmethod
    def get_by_customer(cls, customer_id, limit=10):
        """Get orders for a specific customer"""
        return cls.query.filter_by(customer_id=customer_id).order_by(cls.created_at.desc()).limit(limit).all()
    
    @classmethod
    def get_by_status(cls, status, limit=100):
        """Get orders by status"""
        return cls.query.filter_by(status=status).order_by(cls.created_at.desc()).limit(limit).all()
    
    def __repr__(self):
        return f"<Order(id={self.id}, number='{self.order_number}', status='{self.status.value if self.status else None}')>"


class OrderItem(BaseModel):
    """Order item model for individual line items"""
    __tablename__ = 'order_items'
    
    # Foreign Keys
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False, index=True)
    
    # Item Details
    quantity = db.Column(db.Integer, nullable=False, default=1)
    unit_price = db.Column(db.Decimal(10, 2), nullable=False)
    total_price = db.Column(db.Decimal(10, 2), nullable=False, default=0.00)
    
    # Product Snapshot (in case product details change)
    product_name = db.Column(db.String(255), nullable=False)
    product_sku = db.Column(db.String(50), nullable=False)
    product_brand = db.Column(db.String(100), nullable=False)
    
    # Item-specific notes
    notes = db.Column(db.Text, nullable=True)
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if self.product:
            self.product_name = self.product.name
            self.product_sku = self.product.sku
            self.product_brand = self.product.brand
        self.calculate_total()
    
    def calculate_total(self):
        """Calculate total price for this item"""
        self.total_price = float(self.unit_price) * self.quantity
        return self.total_price
    
    def update_quantity(self, new_quantity):
        """Update item quantity"""
        self.quantity = new_quantity
        self.calculate_total()
        self.save()
        
        # Recalculate order totals
        if self.order:
            self.order.calculate_totals()
        
        return self
    
    def to_dict(self, include_product=True):
        """Convert order item to dictionary"""
        data = super().to_dict()
        
        if include_product and self.product:
            data['product'] = {
                'id': self.product.id,
                'name': self.product.name,
                'sku': self.product.sku,
                'brand': self.product.brand,
                'image_urls': self.product.get_image_urls()
            }
        
        return data
    
    def __repr__(self):
        return f"<OrderItem(id={self.id}, product='{self.product_name}', quantity={self.quantity})>"
