"""
Database Initialization Script
Creates database tables and generates synthetic data for testing
"""

import os
import random
import json
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from faker import Faker

# Import all models
from app.models import db
from app.models.customer import Customer, CustomerStatus, PreferredContactMethod
from app.models.product import Product, ProductCategory, ProductStatus
from app.models.order import Order, OrderItem, OrderStatus, PaymentStatus, PaymentMethod, ShippingMethod
from app.models.ticket import Ticket, TicketStatus, TicketPriority, TicketCategory, TicketSource
from app.models.communication import (
    Interaction, InteractionType, InteractionDirection,
    Agent, AgentStatus, AgentRole,
    CallLog, CallStatus, ChatSession, ChatStatus
)
from app.models.knowledge_base import KnowledgeArticle, KnowledgeCategory, KnowledgeStatus
from app.config import get_config

fake = Faker()


def init_database(app):
    """Initialize database with tables"""
    with app.app_context():
        # Create all tables
        db.create_all()
        print("✅ Database tables created successfully")


def generate_synthetic_customers(count=5):
    """Generate synthetic customer data"""
    customers = []
    
    for i in range(count):
        customer = Customer(
            first_name=fake.first_name(),
            last_name=fake.last_name(),
            email=fake.unique.email(),
            phone=fake.phone_number()[:20],  # Limit to 20 chars
            address_line1=fake.street_address(),
            city=fake.city(),
            state=fake.state(),
            postal_code=fake.zipcode(),
            country="United States",
            status=random.choice(list(CustomerStatus)),
            preferred_contact_method=random.choice(list(PreferredContactMethod)),
            satisfaction_score=round(random.uniform(1.0, 5.0), 1),
            lifetime_value=Decimal(str(round(random.uniform(100, 5000), 2))),
            marketing_opt_in=random.choice([True, False]),
            newsletter_subscription=random.choice([True, False]),
            notes=fake.text(max_nb_chars=200),
            tags=json.dumps([fake.word() for _ in range(random.randint(1, 3))])
        )
        customers.append(customer)
        customer.save()
    
    print(f"✅ Generated {count} synthetic customers")
    return customers


def generate_synthetic_products(count=5):
    """Generate synthetic electronics products"""
    products = []
    
    electronics_data = [
        {
            "name": "MacBook Pro 14-inch M3",
            "brand": "Apple",
            "category": ProductCategory.LAPTOPS,
            "price": 1999.00,
            "cost": 1200.00,
            "specs": {
                "processor": "Apple M3 Chip",
                "memory": "16GB Unified Memory",
                "storage": "512GB SSD",
                "display": "14-inch Liquid Retina XDR",
                "battery": "Up to 22 hours"
            },
            "features": [
                "M3 chip with 8-core CPU and 10-core GPU",
                "16GB unified memory",
                "512GB SSD storage",
                "14-inch Liquid Retina XDR display",
                "1080p FaceTime HD camera",
                "Three Thunderbolt 4 ports"
            ]
        },
        {
            "name": "iPhone 15 Pro Max",
            "brand": "Apple",
            "category": ProductCategory.SMARTPHONES,
            "price": 1199.00,
            "cost": 750.00,
            "specs": {
                "processor": "A17 Pro chip",
                "storage": "256GB",
                "display": "6.7-inch Super Retina XDR",
                "camera": "48MP Main, 12MP Ultra Wide, 12MP Telephoto",
                "battery": "Up to 29 hours video playback"
            },
            "features": [
                "A17 Pro chip with 6-core GPU",
                "Pro camera system with 48MP Main",
                "Action button for quick actions",
                "Titanium design with Ceramic Shield",
                "USB-C connector",
                "Emergency SOS via satellite"
            ]
        },
        {
            "name": "Samsung Galaxy S24 Ultra",
            "brand": "Samsung",
            "category": ProductCategory.SMARTPHONES,
            "price": 1299.00,
            "cost": 800.00,
            "specs": {
                "processor": "Snapdragon 8 Gen 3",
                "memory": "12GB RAM",
                "storage": "512GB",
                "display": "6.8-inch Dynamic AMOLED 2X",
                "camera": "200MP Wide, 50MP Periscope Telephoto"
            },
            "features": [
                "S Pen included",
                "200MP camera with AI zoom",
                "Titanium frame",
                "5000mAh battery with 45W fast charging",
                "Samsung DeX support",
                "IP68 water resistance"
            ]
        },
        {
            "name": "Dell XPS 13 Plus",
            "brand": "Dell",
            "category": ProductCategory.LAPTOPS,
            "price": 1399.00,
            "cost": 900.00,
            "specs": {
                "processor": "Intel Core i7-1360P",
                "memory": "16GB LPDDR5",
                "storage": "512GB PCIe NVMe SSD",
                "display": "13.4-inch FHD+ InfinityEdge",
                "graphics": "Intel Iris Xe"
            },
            "features": [
                "12th Gen Intel Core processor",
                "Zero-lattice keyboard",
                "Invisible haptic touchpad",
                "4-sided InfinityEdge display",
                "Thunderbolt 4 ports",
                "Premium machined aluminum"
            ]
        },
        {
            "name": "Sony WH-1000XM5 Headphones",
            "brand": "Sony",
            "category": ProductCategory.AUDIO,
            "price": 399.99,
            "cost": 200.00,
            "specs": {
                "driver": "30mm drivers",
                "battery": "Up to 30 hours",
                "connectivity": "Bluetooth 5.2, NFC",
                "noise_canceling": "Industry-leading noise canceling",
                "weight": "250g"
            },
            "features": [
                "Industry-leading noise canceling",
                "30-hour battery life",
                "Quick Charge (3 min = 3 hours)",
                "Speak-to-Chat technology",
                "Touch Sensor controls",
                "Multipoint connection"
            ]
        }
    ]
    
    for i, data in enumerate(electronics_data[:count]):
        product = Product(
            name=data["name"],
            sku=f"ELEC-{1000 + i}",
            description=f"Premium {data['name']} with advanced features and exceptional performance.",
            brand=data["brand"],
            category=data["category"],
            price=Decimal(str(data["price"])),
            cost=Decimal(str(data["cost"])),
            msrp=Decimal(str(data["price"] * 1.1)),
            stock_quantity=random.randint(10, 100),
            status=ProductStatus.ACTIVE,
            is_featured=random.choice([True, False]),
            warranty_months=12,
            specifications=json.dumps(data["specs"]),
            features=json.dumps(data["features"]),
            image_urls=json.dumps([
                f"https://example.com/images/{data['name'].lower().replace(' ', '-')}-1.jpg",
                f"https://example.com/images/{data['name'].lower().replace(' ', '-')}-2.jpg"
            ])
        )
        products.append(product)
        product.save()
    
    print(f"✅ Generated {len(products)} synthetic products")
    return products


def generate_synthetic_agents(count=3):
    """Generate synthetic AI and human agents"""
    agents = []
    
    agent_data = [
        {
            "username": "ai_assistant_primary",
            "first_name": "Echo",
            "last_name": "AI Assistant",
            "email": "ai.primary@echo-crm.com",
            "role": AgentRole.AI_AGENT,
            "team": "AI Support",
            "skills": ["General Support", "Product Information", "Order Assistance"],
            "specializations": ["Electronics", "Technical Support"]
        },
        {
            "username": "sarah_johnson",
            "first_name": "Sarah",
            "last_name": "Johnson",
            "email": "sarah.johnson@echo-crm.com",
            "role": AgentRole.SUPERVISOR,
            "team": "Customer Support",
            "skills": ["Escalation Handling", "Team Management", "Complex Issues"],
            "specializations": ["Returns", "Complaints", "VIP Customers"]
        },
        {
            "username": "mike_chen",
            "first_name": "Mike",
            "last_name": "Chen",
            "email": "mike.chen@echo-crm.com",
            "role": AgentRole.AGENT,
            "team": "Technical Support",
            "skills": ["Technical Troubleshooting", "Product Setup", "Warranty Claims"],
            "specializations": ["Laptops", "Smartphones", "Audio Equipment"]
        }
    ]
    
    for data in agent_data[:count]:
        agent = Agent(
            username=data["username"],
            email=data["email"],
            first_name=data["first_name"],
            last_name=data["last_name"],
            role=data["role"],
            status=AgentStatus.AVAILABLE,
            team=data["team"],
            department="Customer Service",
            phone=fake.phone_number()[:20],
            skills=json.dumps(data["skills"]),
            specializations=json.dumps(data["specializations"]),
            is_active=True
        )
        agents.append(agent)
        agent.save()
    
    print(f"✅ Generated {count} synthetic agents")
    return agents


def generate_synthetic_orders(customers, products, count=3):
    """Generate synthetic orders"""
    orders = []
    
    for i in range(count):
        customer = random.choice(customers)
        order = Order(
            customer_id=customer.id,
            status=random.choice(list(OrderStatus)),
            payment_status=random.choice(list(PaymentStatus)),
            payment_method=random.choice(list(PaymentMethod)),
            shipping_method=random.choice(list(ShippingMethod))
        )
        order.save()
        
        # Add random products to order
        num_items = random.randint(1, 3)
        for _ in range(num_items):
            product = random.choice(products)
            quantity = random.randint(1, 2)
            order.add_item(product, quantity)
        
        orders.append(order)
    
    print(f"✅ Generated {count} synthetic orders")
    return orders


def generate_synthetic_tickets(customers, agents, orders, count=5):
    """Generate synthetic support tickets"""
    tickets = []
    
    ticket_subjects = [
        "Order delivery delay inquiry",
        "Product not working as expected",
        "Request for return/refund",
        "Technical support needed",
        "Billing question about recent order"
    ]
    
    for i in range(count):
        customer = random.choice(customers)
        agent = random.choice(agents)
        order = random.choice(orders) if random.choice([True, False]) else None
        
        ticket = Ticket(
            customer_id=customer.id,
            order_id=order.id if order else None,
            assigned_agent_id=agent.id,
            subject=random.choice(ticket_subjects),
            description=fake.text(max_nb_chars=500),
            status=random.choice(list(TicketStatus)),
            priority=random.choice(list(TicketPriority)),
            category=random.choice(list(TicketCategory)),
            source=random.choice(list(TicketSource)),
            tags=json.dumps([fake.word() for _ in range(random.randint(1, 2))])
        )
        tickets.append(ticket)
        ticket.save()
    
    print(f"✅ Generated {count} synthetic tickets")
    return tickets


def generate_knowledge_base_articles(count=10):
    """Generate knowledge base articles for electronics e-commerce"""
    articles = []
    
    kb_articles = [
        {
            "title": "How to Return a Product",
            "category": KnowledgeCategory.POLICY,
            "content": """
To return a product:
1. Log into your account and go to 'My Orders'
2. Select the order containing the item you want to return
3. Click 'Request Return' and select your reason
4. Print the prepaid return label
5. Package the item securely and attach the label
6. Drop off at any authorized shipping location

Returns are processed within 5-7 business days of receipt.
            """,
            "tags": ["returns", "policy", "customer service"]
        },
        {
            "title": "Laptop Battery Not Charging - Troubleshooting",
            "category": KnowledgeCategory.TROUBLESHOOTING,
            "content": """
If your laptop battery isn't charging:

1. Check power adapter connection
   - Ensure adapter is firmly connected to laptop and wall outlet
   - Try different power outlets

2. Examine the charging cable
   - Look for any visible damage or fraying
   - Test with another compatible charger if available

3. Battery calibration
   - Fully discharge battery to 0%
   - Charge uninterrupted to 100%
   - Repeat this cycle 2-3 times

4. Power settings check
   - Disable power-saving modes temporarily
   - Update battery drivers in Device Manager

If issues persist, contact technical support for hardware evaluation.
            """,
            "tags": ["laptop", "battery", "charging", "troubleshooting"]
        },
        {
            "title": "Smartphone Setup Guide",
            "category": KnowledgeCategory.PROCEDURE,
            "content": """
Setting up your new smartphone:

1. Initial Setup
   - Power on device and select language
   - Connect to Wi-Fi network
   - Sign in with your Apple ID or Google account

2. Data Transfer
   - Use Quick Start (iPhone) or Smart Switch (Android)
   - Transfer contacts, photos, and apps from old device

3. Security Setup
   - Set up Face ID/Touch ID or fingerprint unlock
   - Create a strong passcode
   - Enable two-factor authentication

4. Essential Apps
   - Download necessary apps from App Store/Play Store
   - Set up email accounts
   - Configure notification preferences

5. Backup Setup
   - Enable iCloud/Google backup
   - Choose backup frequency and content
            """,
            "tags": ["smartphone", "setup", "guide", "new device"]
        },
        {
            "title": "Warranty Coverage Information",
            "category": KnowledgeCategory.POLICY,
            "content": """
Our warranty coverage includes:

Standard Warranty (12 months):
- Manufacturing defects
- Hardware failures under normal use
- Battery defects (capacity below 80% within warranty period)

Extended Warranty (24 months):
- All standard warranty coverage
- Accidental damage protection
- Priority support and faster repair times

NOT Covered:
- Physical damage from drops or liquid exposure
- Software issues or user-caused problems
- Normal wear and tear
- Damage from unauthorized repairs

To claim warranty service, contact support with:
- Proof of purchase
- Serial number
- Description of the issue
            """,
            "tags": ["warranty", "coverage", "policy", "repairs"]
        },
        {
            "title": "Audio Device Connectivity Issues",
            "category": KnowledgeCategory.TROUBLESHOOTING,
            "content": """
Troubleshooting Bluetooth audio connection problems:

1. Basic Reset
   - Turn Bluetooth off and on
   - Restart both devices
   - Clear Bluetooth cache (Android)

2. Pairing Reset
   - Forget/unpair the device
   - Reset headphones to factory settings
   - Re-pair from scratch

3. Distance and Interference
   - Stay within 30 feet of source device
   - Avoid interference from Wi-Fi routers, microwaves
   - Remove obstacles between devices

4. Software Updates
   - Update device firmware
   - Update audio drivers
   - Check for OS updates

5. Advanced Solutions
   - Reset network settings
   - Try connecting to different device
   - Check audio codec compatibility
            """,
            "tags": ["audio", "bluetooth", "connectivity", "headphones"]
        }
    ]
    
    for data in kb_articles[:count]:
        article = KnowledgeArticle(
            title=data["title"],
            content=data["content"].strip(),
            summary=data["content"][:200] + "...",
            category=data["category"],
            status=KnowledgeStatus.PUBLISHED,
            author="Echo CRM System",
            tags=json.dumps(data["tags"]),
            view_count=random.randint(10, 500),
            helpful_votes=random.randint(5, 50),
            not_helpful_votes=random.randint(0, 10),
            is_featured=random.choice([True, False])
        )
        articles.append(article)
        article.save()
    
    print(f"✅ Generated {len(articles)} knowledge base articles")
    return articles


def create_sample_interactions(customers, agents, tickets):
    """Create sample interactions"""
    interactions = []
    
    for ticket in tickets:
        # Create initial customer inquiry
        interaction = Interaction(
            customer_id=ticket.customer_id,
            ticket_id=ticket.id,
            type=InteractionType.PHONE_CALL if ticket.source.value == 'phone_call' else InteractionType.CHAT_MESSAGE,
            direction=InteractionDirection.INBOUND,
            subject=ticket.subject,
            content=f"Customer inquiry: {ticket.description[:100]}...",
            channel="phone" if ticket.source.value == 'phone_call' else "web",
            sentiment_score=round(random.uniform(-0.5, 0.5), 2),
            sentiment_label=random.choice(['positive', 'neutral', 'negative'])
        )
        interactions.append(interaction)
        interaction.save()
        
        # Create agent response
        if ticket.assigned_agent_id:
            response = Interaction(
                customer_id=ticket.customer_id,
                ticket_id=ticket.id,
                agent_id=ticket.assigned_agent_id,
                type=interaction.type,
                direction=InteractionDirection.OUTBOUND,
                subject=f"Re: {ticket.subject}",
                content="Thank you for contacting us. I understand your concern and will help resolve this issue.",
                channel=interaction.channel,
                sentiment_score=0.8,
                sentiment_label='positive'
            )
            interactions.append(response)
            response.save()
    
    print(f"✅ Generated {len(interactions)} sample interactions")
    return interactions


def populate_database_with_synthetic_data():
    """Populate database with all synthetic data"""
    print("🚀 Starting synthetic data generation...")
    
    # Generate base data
    customers = generate_synthetic_customers(5)
    products = generate_synthetic_products(5)
    agents = generate_synthetic_agents(3)
    
    # Generate transaction data
    orders = generate_synthetic_orders(customers, products, 5)
    tickets = generate_synthetic_tickets(customers, agents, orders, 8)
    
    # Generate content and interactions
    articles = generate_knowledge_base_articles(10)
    interactions = create_sample_interactions(customers, agents, tickets)
    
    print("🎉 Synthetic data generation completed successfully!")
    print(f"""
📊 Generated Data Summary:
   • {len(customers)} Customers
   • {len(products)} Products  
   • {len(agents)} Agents
   • {len(orders)} Orders
   • {len(tickets)} Support Tickets
   • {len(articles)} Knowledge Base Articles
   • {len(interactions)} Customer Interactions
    """)


if __name__ == "__main__":
    # This allows running the script directly for testing
    from app import create_app
    
    app = create_app()
    init_database(app)
    populate_database_with_synthetic_data()
