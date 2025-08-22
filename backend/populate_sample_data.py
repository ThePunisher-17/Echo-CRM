#!/usr/bin/env python3
"""
Sample Data Population Script for Echo-CRM Dashboard
Populates Redis with sample conversations, customers, and metrics
"""

import json
import random
from datetime import datetime, timezone, timedelta
from app.services.redis_client import get_redis_client

def populate_sample_data():
    """Populate Redis with sample data for dashboard testing"""
    
    redis_client = get_redis_client()
    print("📊 Populating sample data...")
    
    # Sample customers
    customers = [
        {
            'id': 'cust-001',
            'name': 'John Smith',
            'email': 'john.smith@example.com',
            'phone': '+1-555-0101',
            'company': 'Tech Corp',
            'status': 'active',
            'created_at': (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
        },
        {
            'id': 'cust-002', 
            'name': 'Sarah Johnson',
            'email': 'sarah.j@company.com',
            'phone': '+1-555-0102',
            'company': 'Innovation Ltd',
            'status': 'active',
            'created_at': (datetime.now(timezone.utc) - timedelta(days=25)).isoformat()
        },
        {
            'id': 'cust-003',
            'name': 'Mike Chen',
            'email': 'mike.chen@startup.io',
            'phone': '+1-555-0103', 
            'company': 'StartupXYZ',
            'status': 'active',
            'created_at': (datetime.now(timezone.utc) - timedelta(days=20)).isoformat()
        },
        {
            'id': 'cust-004',
            'name': 'Emily Davis',
            'email': 'e.davis@enterprise.com',
            'phone': '+1-555-0104',
            'company': 'Enterprise Solutions',
            'status': 'active',
            'created_at': (datetime.now(timezone.utc) - timedelta(days=15)).isoformat()
        }
    ]
    
    # Store customers
    for customer in customers:
        redis_client.set(f"customer:{customer['id']}", customer)
    
    print(f"✅ Added {len(customers)} customers")
    
    # Sample conversations
    conversations = []
    for i in range(12):
        customer = random.choice(customers)
        status = random.choice(['active', 'closed', 'escalated'])
        
        conversation = {
            'id': f'conv-{i+1:03d}',
            'customer_id': customer['id'],
            'customer_name': customer['name'],
            'status': status,
            'channel': random.choice(['phone', 'web', 'email']),
            'created_at': (datetime.now(timezone.utc) - timedelta(
                hours=random.randint(1, 72)
            )).isoformat(),
            'updated_at': datetime.now(timezone.utc).isoformat(),
            'agent_id': random.choice(['agent-001', 'agent-002', 'agent-003', None]),
            'priority': random.choice(['low', 'normal', 'high']),
            'issue_type': random.choice([
                'billing_inquiry', 'technical_support', 'general_question',
                'complaint', 'feature_request'
            ])
        }
        
        conversations.append(conversation)
        redis_client.set(f"conversation:{conversation['id']}", conversation)
        
        # Add some sample messages for each conversation
        messages = []
        for j in range(random.randint(2, 6)):
            sender = 'customer' if j % 2 == 0 else 'agent'
            message = {
                'id': f"msg-{i+1:03d}-{j+1:02d}",
                'conversation_id': conversation['id'],
                'sender': sender,
                'content': f"Sample {sender} message {j+1} for conversation {i+1}",
                'timestamp': (datetime.now(timezone.utc) - timedelta(
                    minutes=random.randint(5, 120)
                )).isoformat()
            }
            messages.append(message)
        
        # Store messages as a list
        redis_client.delete(f"conversation:{conversation['id']}:messages")
        for message in messages:
            redis_client.lpush(f"conversation:{conversation['id']}:messages", message)
    
    print(f"✅ Added {len(conversations)} conversations")
    
    # Sample agent data
    agents = [
        {
            'id': 'agent-001',
            'name': 'Alice Williams',
            'email': 'alice@echo-crm.com',
            'status': 'active',
            'role': 'senior_agent'
        },
        {
            'id': 'agent-002', 
            'name': 'Bob Martinez',
            'email': 'bob@echo-crm.com',
            'status': 'active',
            'role': 'agent'
        },
        {
            'id': 'agent-003',
            'name': 'Carol Thompson',
            'email': 'carol@echo-crm.com', 
            'status': 'away',
            'role': 'agent'
        }
    ]
    
    for agent in agents:
        redis_client.set(f"agent:{agent['id']}", agent)
        
        # Add agent metrics
        metrics = {
            'conversations_handled': random.randint(15, 50),
            'average_response_time': random.randint(30, 120),
            'success_rate': random.uniform(85.0, 98.0),
            'customer_satisfaction': random.uniform(4.0, 4.9)
        }
        redis_client.set(f"agent:{agent['id']}:metrics", metrics)
    
    print(f"✅ Added {len(agents)} agents with metrics")
    
    # Cache some analytics data
    analytics_data = {
        'total_conversations': len(conversations),
        'active_conversations': len([c for c in conversations if c['status'] == 'active']),
        'closed_conversations': len([c for c in conversations if c['status'] == 'closed']),
        'escalated_conversations': len([c for c in conversations if c['status'] == 'escalated']),
        'resolution_rate': 75.5,
        'escalation_rate': 12.3
    }
    redis_client.set("analytics:conversations:24h", analytics_data, expire=300)
    
    print("✅ Added analytics cache data")
    print("🎉 Sample data population complete!")
    print("\nYou can now test the dashboard with:")
    print("- 4 sample customers")
    print("- 12 sample conversations (active, closed, escalated)")
    print("- 3 sample agents with performance metrics")
    print("- Cached analytics data")

if __name__ == "__main__":
    try:
        populate_sample_data()
    except Exception as e:
        print(f"❌ Error populating sample data: {e}")
