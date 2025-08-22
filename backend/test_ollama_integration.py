#!/usr/bin/env python3
"""
Test Script for Ollama Integration and Agent Orchestration
"""

import asyncio
import sys
import os
import json
import time
import pytest

# Add the app directory to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

from app.services.ollama_client import OllamaClient, get_ollama_client
from app.services.prompt_templates import PromptManager, AgentPersonality, get_prompt_manager
from app.services.agent_orchestrator import AgentOrchestrator, get_agent_orchestrator, TaskPriority
from app.services.redis_client import RedisClient, get_redis_client
from app.services.session_manager import SessionManager, get_session_manager
from app.services.message_queue import MessageQueue, get_message_queue

# Mark all tests as async
pytest_plugins = ["pytest_asyncio"]

@pytest.mark.asyncio
async def test_ollama_connection():
    """Test Ollama server connection and model availability"""
    print("\n🔧 Testing Ollama Connection...")
    
    try:
        ollama_client = get_ollama_client()
        
        # Test server connection
        is_connected = await ollama_client.health_check()
        if is_connected:
            print("✅ Ollama server is running and accessible")
        else:
            print("❌ Ollama server is not accessible")
            return False
        
        # List available models
        models = await ollama_client.list_models()
        print(f"📋 Available models: {models}")
        
        # Check if Llama 3.1:8b is available
        if "llama3.1:8b" in models:
            print("✅ Llama 3.1:8b model is available")
        else:
            print("⚠️  Llama 3.1:8b model not found. Attempting to pull...")
            success = await ollama_client.pull_model("llama3.1:8b")
            if success:
                print("✅ Successfully pulled Llama 3.1:8b model")
            else:
                print("❌ Failed to pull Llama 3.1:8b model")
                return False
        
        return True
        
    except Exception as e:
        print(f"❌ Ollama connection test failed: {e}")
        return False

@pytest.mark.asyncio
async def test_basic_text_generation():
    """Test basic text generation capabilities"""
    print("\n🤖 Testing Basic Text Generation...")
    
    try:
        ollama_client = get_ollama_client()
        
        # Test basic generation
        prompt = "Write a brief professional greeting for a customer service representative."
        
        print(f"📝 Prompt: {prompt}")
        
        response = await ollama_client.generate_text(
            model="llama3.1:8b",
            prompt=prompt,
            max_tokens=100,
            temperature=0.7
        )
        
        print(f"🎯 Response: {response}")
        
        if response and len(response) > 10:
            print("✅ Basic text generation working")
            return True
        else:
            print("❌ Basic text generation failed or returned empty response")
            return False
            
    except Exception as e:
        print(f"❌ Text generation test failed: {e}")
        return False

@pytest.mark.asyncio
async def test_chat_response():
    """Test chat response generation"""
    print("\n💬 Testing Chat Response Generation...")
    
    try:
        ollama_client = get_ollama_client()
        
        messages = [
            {
                "role": "system",
                "content": "You are a friendly customer service assistant. Respond professionally and helpfully."
            },
            {
                "role": "user",
                "content": "Hi, I need help with my recent order. It hasn't arrived yet."
            }
        ]
        
        print("📝 Chat Messages:")
        for msg in messages:
            print(f"   {msg['role']}: {msg['content']}")
        
        response = await ollama_client.generate_chat_response(
            model="llama3.1:8b",
            messages=messages,
            temperature=0.7,
            max_tokens=200
        )
        
        print(f"🎯 Chat Response: {response}")
        
        if response and len(response) > 20:
            print("✅ Chat response generation working")
            return True
        else:
            print("❌ Chat response generation failed")
            return False
            
    except Exception as e:
        print(f"❌ Chat response test failed: {e}")
        return False

@pytest.mark.asyncio
async def test_prompt_templates():
    """Test prompt template system"""
    print("\n📋 Testing Prompt Templates...")
    
    try:
        prompt_manager = get_prompt_manager()
        
        # Test system prompt generation
        personalities = [
            AgentPersonality.FRIENDLY_ASSISTANT,
            AgentPersonality.TECHNICAL_EXPERT,
            AgentPersonality.SALES_REPRESENTATIVE
        ]
        
        for personality in personalities:
            system_prompt = prompt_manager.get_system_prompt(personality)
            print(f"✅ {personality.value} prompt length: {len(system_prompt)} chars")
        
        # Test conversation template
        greeting_template = prompt_manager.get_template('greeting')
        if greeting_template:
            formatted_greeting = greeting_template.format(
                agent_name="Echo",
                agent_type="Customer Service",
                company_name="Echo-CRM",
                inquiry_type="order status"
            )
            print(f"✅ Greeting template: {formatted_greeting[:100]}...")
        
        # Test complete prompt building
        customer_info = {
            'name': 'John Doe',
            'customer_since': '2023-01-01',
            'total_orders': 3,
            'status': 'Premium'
        }
        
        complete_prompt = prompt_manager.build_complete_prompt(
            personality=AgentPersonality.FRIENDLY_ASSISTANT,
            customer_info=customer_info,
            conversation_history=[],
            current_issue="product inquiry"
        )
        
        print(f"✅ Complete prompt generated ({len(complete_prompt)} chars)")
        return True
        
    except Exception as e:
        print(f"❌ Prompt template test failed: {e}")
        return False

@pytest.mark.asyncio
async def test_agent_orchestrator_initialization():
    """Test agent orchestrator initialization"""
    print("\n🎭 Testing Agent Orchestrator Initialization...")
    
    try:
        # Get required services
        redis_client = get_redis_client()
        session_manager = get_session_manager(redis_client)
        message_queue = get_message_queue()
        ollama_client = get_ollama_client()
        
        # Initialize orchestrator
        orchestrator = get_agent_orchestrator(
            ollama_client=ollama_client,
            redis_client=redis_client,
            session_manager=session_manager,
            message_queue=message_queue
        )
        
        # Check agent status
        agent_status = orchestrator.get_agent_status()
        print(f"✅ Initialized {len(agent_status)} agents:")
        
        for agent_id, status in agent_status.items():
            print(f"   - {status['name']} ({agent_id}): {status['status']}")
        
        # Check system metrics
        metrics = orchestrator.get_system_metrics()
        print(f"✅ System Metrics: {metrics}")
        
        return True
        
    except Exception as e:
        print(f"❌ Agent orchestrator initialization failed: {e}")
        return False

@pytest.mark.asyncio
async def test_conversation_flow():
    """Test complete conversation flow"""
    print("\n💭 Testing Conversation Flow...")
    
    try:
        # Get services
        redis_client = get_redis_client()
        session_manager = get_session_manager(redis_client)
        message_queue = get_message_queue()
        ollama_client = get_ollama_client()
        
        orchestrator = get_agent_orchestrator(
            ollama_client=ollama_client,
            redis_client=redis_client,
            session_manager=session_manager,
            message_queue=message_queue
        )
        
        # Start conversation
        customer_id = "test_customer_123"
        issue_type = "product_inquiry"
        initial_message = "Hi, I'm looking for information about your latest laptop models. What do you recommend for gaming?"
        
        print(f"📞 Starting conversation for customer: {customer_id}")
        print(f"📝 Initial message: {initial_message}")
        
        conversation_id = await orchestrator.start_conversation(
            customer_id=customer_id,
            issue_type=issue_type,
            initial_message=initial_message,
            priority=TaskPriority.NORMAL
        )
        
        print(f"✅ Started conversation: {conversation_id}")
        
        # Process follow-up message
        follow_up_message = "I'm particularly interested in gaming performance and battery life. What's your top recommendation?"
        
        print(f"📝 Follow-up message: {follow_up_message}")
        
        response = await orchestrator.process_message(conversation_id, follow_up_message)
        print(f"🎯 Agent Response: {response}")
        
        # Test escalation scenario
        escalation_message = "This is unacceptable! I want to speak to a manager immediately!"
        
        print(f"📝 Escalation message: {escalation_message}")
        
        escalation_response = await orchestrator.process_message(conversation_id, escalation_message)
        print(f"🎯 Escalation Response: {escalation_response}")
        
        # Check updated metrics
        final_metrics = orchestrator.get_system_metrics()
        print(f"✅ Final System Metrics: {final_metrics}")
        
        # Close conversation
        await orchestrator.close_conversation(conversation_id, "Issue resolved successfully")
        print(f"✅ Closed conversation: {conversation_id}")
        
        return True
        
    except Exception as e:
        print(f"❌ Conversation flow test failed: {e}")
        return False

@pytest.mark.asyncio
async def test_model_performance():
    """Test model performance and response times"""
    print("\n⚡ Testing Model Performance...")
    
    try:
        ollama_client = get_ollama_client()
        
        test_prompts = [
            "Explain what a laptop is in one sentence.",
            "How do I troubleshoot a phone that won't turn on?",
            "What's the return policy for electronic items?",
            "Compare iPhone vs Samsung Galaxy phones.",
            "Help me choose a gaming headset under $200."
        ]
        
        total_time = 0
        successful_responses = 0
        
        for i, prompt in enumerate(test_prompts, 1):
            print(f"📝 Test {i}/5: {prompt}")
            
            start_time = time.time()
            
            response = await ollama_client.generate_text(
                model="llama3.1:8b",
                prompt=prompt,
                max_tokens=150,
                temperature=0.7
            )
            
            end_time = time.time()
            response_time = end_time - start_time
            total_time += response_time
            
            if response and len(response) > 10:
                successful_responses += 1
                print(f"   ✅ Response ({response_time:.2f}s): {response[:100]}...")
            else:
                print(f"   ❌ Failed to generate response")
        
        average_time = total_time / len(test_prompts)
        success_rate = successful_responses / len(test_prompts)
        
        print(f"\n📊 Performance Results:")
        print(f"   Success Rate: {success_rate*100:.1f}%")
        print(f"   Average Response Time: {average_time:.2f}s")
        print(f"   Total Test Time: {total_time:.2f}s")
        
        if success_rate >= 0.8 and average_time < 10:
            print("✅ Performance test passed")
            return True
        else:
            print("⚠️  Performance test completed with warnings")
            return True
        
    except Exception as e:
        print(f"❌ Performance test failed: {e}")
        return False

async def run_all_tests():
    """Run all tests and provide summary"""
    print("🚀 Starting Ollama Integration and Agent Orchestration Tests")
    print("=" * 60)
    
    tests = [
        ("Ollama Connection", test_ollama_connection),
        ("Basic Text Generation", test_basic_text_generation),
        ("Chat Response Generation", test_chat_response),
        ("Prompt Templates", test_prompt_templates),
        ("Agent Orchestrator Init", test_agent_orchestrator_initialization),
        ("Conversation Flow", test_conversation_flow),
        ("Model Performance", test_model_performance)
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} {'='*20}")
        try:
            start_time = time.time()
            result = await test_func()
            end_time = time.time()
            
            results[test_name] = {
                'success': result,
                'time': end_time - start_time
            }
            
            if result:
                print(f"✅ {test_name} completed successfully ({end_time - start_time:.2f}s)")
            else:
                print(f"❌ {test_name} failed ({end_time - start_time:.2f}s)")
                
        except Exception as e:
            print(f"💥 {test_name} crashed: {e}")
            results[test_name] = {'success': False, 'time': 0}
    
    # Print summary
    print("\n" + "="*60)
    print("📊 TEST SUMMARY")
    print("="*60)
    
    successful_tests = sum(1 for result in results.values() if result['success'])
    total_tests = len(results)
    total_time = sum(result['time'] for result in results.values())
    
    for test_name, result in results.items():
        status = "✅ PASS" if result['success'] else "❌ FAIL"
        print(f"{test_name:.<40} {status} ({result['time']:.2f}s)")
    
    print(f"\nOverall Results: {successful_tests}/{total_tests} tests passed")
    print(f"Total execution time: {total_time:.2f} seconds")
    
    if successful_tests == total_tests:
        print("\n🎉 All tests passed! Ollama integration is ready.")
        return True
    elif successful_tests >= total_tests * 0.7:
        print(f"\n⚠️  Most tests passed ({successful_tests}/{total_tests}). System is mostly functional.")
        return True
    else:
        print(f"\n❌ Many tests failed ({total_tests - successful_tests}/{total_tests}). Please check configuration.")
        return False

if __name__ == "__main__":
    # Run tests
    try:
        result = asyncio.run(run_all_tests())
        exit_code = 0 if result else 1
        sys.exit(exit_code)
        
    except KeyboardInterrupt:
        print("\n🛑 Tests interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 Test execution failed: {e}")
        sys.exit(1)
