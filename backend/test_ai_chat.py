#!/usr/bin/env python3
"""
Test script for AI Chat with Knowledge Base Integration
Tests the enhanced AI chat service functionality
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import asyncio
import json
from app import create_app
from app.services.ai_chat_service import get_ai_chat_service
from app.models import db

async def test_ai_chat():
    """Test the AI chat service"""
    
    # Create app context
    app = create_app()
    
    with app.app_context():
        # Initialize AI chat service
        ai_chat_service = get_ai_chat_service()
        
        print("🧠 Testing AI Chat with Knowledge Base Integration...")
        print("=" * 60)
        
        # Test 1: Platform information query
        print("\n1. Testing platform information query...")
        response = await ai_chat_service.process_chat_message(
            "What is Echo-CRM and how does it work?"
        )
        print(f"Intent: {response['intent']}")
        print(f"Confidence: {response['confidence_score']:.2f}")
        print(f"Sources used: {response['knowledge_articles_used']}")
        print(f"Sources: {', '.join(response['sources'])}")
        print(f"Response: {response['response'][:200]}...")
        
        # Test 2: Pricing query
        print("\n2. Testing pricing query...")
        response = await ai_chat_service.process_chat_message(
            "What are your pricing plans?"
        )
        print(f"Intent: {response['intent']}")
        print(f"Confidence: {response['confidence_score']:.2f}")
        print(f"Sources used: {response['knowledge_articles_used']}")
        print(f"Sources: {', '.join(response['sources'])}")
        print(f"Response: {response['response'][:200]}...")
        
        # Test 3: Technical support query
        print("\n3. Testing technical support query...")
        response = await ai_chat_service.process_chat_message(
            "I'm having API integration issues"
        )
        print(f"Intent: {response['intent']}")
        print(f"Confidence: {response['confidence_score']:.2f}")
        print(f"Sources used: {response['knowledge_articles_used']}")
        print(f"Sources: {', '.join(response['sources'])}")
        print(f"Response: {response['response'][:200]}...")
        
        # Test 4: Knowledge base stats
        print("\n4. Testing knowledge base statistics...")
        stats = ai_chat_service.get_knowledge_base_stats()
        print(f"Total articles: {stats['total_articles']}")
        print(f"Featured articles: {stats['featured_articles']}")
        print(f"Categories: {stats['categories']}")
        
        # Test 5: Suggested questions
        print("\n5. Testing suggested questions...")
        suggestions = await ai_chat_service.get_suggested_questions()
        print(f"General suggestions:")
        for i, suggestion in enumerate(suggestions[:3], 1):
            print(f"  {i}. {suggestion}")
        
        print("\n" + "=" * 60)
        print("✅ AI Chat testing completed successfully!")

if __name__ == "__main__":
    try:
        asyncio.run(test_ai_chat())
    except Exception as e:
        print(f"❌ Error during AI chat testing: {e}")
        import traceback
        traceback.print_exc()
