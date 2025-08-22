"""
Main API Routes for Echo-CRM
Provides REST endpoints for frontend integration
"""

import logging
from datetime import datetime, timezone
from flask import Blueprint, jsonify, request, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.services import (
    get_agent_orchestrator, 
    get_redis_client,
    get_ollama_client
)
from app.services.ai_chat_service import get_ai_chat_service
from app.services.agent_orchestrator import TaskPriority
from app.utils import run_async, validate_json_data, format_error_response

def parse_priority(priority_str: str) -> TaskPriority:
    """Parse priority string to TaskPriority enum"""
    try:
        return TaskPriority[priority_str.upper()]
    except (KeyError, AttributeError):
        return TaskPriority.NORMAL

logger = logging.getLogger(__name__)

api_bp = Blueprint('api', __name__)


@api_bp.route('/conversations', methods=['GET'])
@jwt_required()
def get_conversations():
    """Get list of conversations with pagination"""
    try:
        page = int(request.args.get('page', 1))
        per_page = min(int(request.args.get('per_page', 20)), 100)
        status = request.args.get('status')  # active, closed, escalated
        
        redis_client = get_redis_client()
        
        # Get conversation keys from Redis
        pattern = "conversation:*"
        if status:
            pattern = f"conversation:*:status:{status}"
        
        conversation_keys = redis_client.keys(pattern)
        
        # Paginate results
        start_idx = (page - 1) * per_page
        end_idx = start_idx + per_page
        paginated_keys = conversation_keys[start_idx:end_idx]
        
        conversations = []
        for key in paginated_keys:
            conversation_data = redis_client.get(key)
            if conversation_data:
                conversations.append(conversation_data)
        
        return jsonify({
            'conversations': conversations,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': len(conversation_keys),
                'pages': (len(conversation_keys) + per_page - 1) // per_page
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting conversations: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/conversations', methods=['POST'])
@jwt_required()
def start_conversation():
    """Start a new conversation"""
    try:
        data = request.get_json()
        
        if not data or not data.get('customer_id') or not data.get('initial_message'):
            return jsonify({'error': 'customer_id and initial_message are required'}), 400
        
        orchestrator = get_agent_orchestrator()
        
        # Start conversation (sync version)
        import asyncio
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
        conversation_id = loop.run_until_complete(
            orchestrator.start_conversation(
                customer_id=data['customer_id'],
                issue_type=data.get('issue_type', 'general_inquiry'),
                initial_message=data['initial_message'],
                priority=parse_priority(data.get('priority', 'normal')),
                preferred_agent=data.get('preferred_agent')
            )
        )
        
        return jsonify({
            'conversation_id': conversation_id,
            'status': 'started',
            'timestamp': datetime.now(timezone.utc).isoformat()
        }), 201
        
    except Exception as e:
        logger.error(f"Error starting conversation: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/conversations/<conversation_id>', methods=['GET'])
@jwt_required()
def get_conversation(conversation_id):
    """Get conversation details and history"""
    try:
        redis_client = get_redis_client()
        
        # Get conversation data
        conversation_data = redis_client.get(f"conversation:{conversation_id}")
        if not conversation_data:
            return jsonify({'error': 'Conversation not found'}), 404
        
        # Get conversation history
        history = redis_client.lrange(f"conversation:{conversation_id}:messages", 0, -1)
        
        conversation_data['messages'] = history
        
        return jsonify(conversation_data), 200
        
    except Exception as e:
        logger.error(f"Error getting conversation {conversation_id}: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/conversations/<conversation_id>/messages', methods=['POST'])
@jwt_required()
def send_message(conversation_id):
    """Send a message in a conversation"""
    try:
        data = request.get_json()
        
        if not data or not data.get('message'):
            return jsonify({'error': 'message is required'}), 400
        
        orchestrator = get_agent_orchestrator()
        
        # Process message
        response = run_async(orchestrator.process_message(
            conversation_id=conversation_id,
            message=data['message'],
            sender=data.get('sender', 'user')
        ))
        
        return jsonify({
            'response': response,
            'conversation_id': conversation_id,
            'timestamp': datetime.now(timezone.utc).isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Error sending message to conversation {conversation_id}: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/conversations/<conversation_id>/close', methods=['POST'])
@jwt_required()
def close_conversation(conversation_id):
    """Close a conversation"""
    try:
        data = request.get_json() or {}
        reason = data.get('reason', 'User closed conversation')
        
        orchestrator = get_agent_orchestrator()
        
        # Close conversation
        result = run_async(orchestrator.close_conversation(
            conversation_id=conversation_id,
            reason=reason
        ))
        
        return jsonify({
            'conversation_id': conversation_id,
            'status': 'closed',
            'reason': reason,
            'timestamp': datetime.now(timezone.utc).isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Error closing conversation {conversation_id}: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/agents', methods=['GET'])
@jwt_required()
def get_agents():
    """Get agent status and information"""
    try:
        orchestrator = get_agent_orchestrator()
        
        # Get agent status
        agent_status = orchestrator.get_agent_status()
        
        # Get system metrics
        system_metrics = orchestrator.get_system_metrics()
        
        return jsonify({
            'agents': agent_status,
            'system_metrics': system_metrics,
            'timestamp': datetime.now(timezone.utc).isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting agents: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/agents/<agent_id>', methods=['GET'])
@jwt_required()
def get_agent(agent_id):
    """Get specific agent information"""
    try:
        orchestrator = get_agent_orchestrator()
        agent_status = orchestrator.get_agent_status()
        
        if agent_id not in agent_status:
            return jsonify({'error': 'Agent not found'}), 404
        
        agent_info = agent_status[agent_id]
        
        # Get agent performance metrics
        redis_client = get_redis_client()
        metrics = redis_client.get(f"agent:{agent_id}:metrics") or {}
        
        agent_info['metrics'] = metrics
        
        return jsonify(agent_info), 200
        
    except Exception as e:
        logger.error(f"Error getting agent {agent_id}: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/system/status', methods=['GET'])
@jwt_required()
def get_system_status():
    """Get overall system status"""
    try:
        # Get orchestrator status
        orchestrator = get_agent_orchestrator()
        system_metrics = orchestrator.get_system_metrics()
        
        # Get Ollama status
        ollama_client = get_ollama_client()
        ollama_status = ollama_client.get_system_status()
        
        # Get Redis info
        redis_client = get_redis_client()
        redis_info = redis_client.info()
        
        return jsonify({
            'system': system_metrics,
            'ollama': ollama_status,
            'redis': {
                'connected_clients': redis_info.get('connected_clients', 0),
                'used_memory': redis_info.get('used_memory', 0),
                'used_memory_human': redis_info.get('used_memory_human', '0B')
            },
            'timestamp': datetime.now(timezone.utc).isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting system status: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/analytics/conversations', methods=['GET'])
@jwt_required()
def get_conversation_analytics():
    """Get conversation analytics"""
    try:
        period = request.args.get('period', '24h')  # 1h, 24h, 7d, 30d
        
        redis_client = get_redis_client()
        
        # Get analytics data from Redis
        analytics_key = f"analytics:conversations:{period}"
        analytics_data = redis_client.get(analytics_key) or {}
        
        # If no cached data, generate basic stats
        if not analytics_data:
            conversation_keys = redis_client.keys("conversation:*")
            total_conversations = len(conversation_keys)
            
            # Count by status
            active = 0
            closed = 0
            escalated = 0
            
            for key in conversation_keys:
                conv_data = redis_client.get(key)
                if conv_data and isinstance(conv_data, dict):
                    status = conv_data.get('status', 'unknown')
                    if status == 'active':
                        active += 1
                    elif status == 'closed':
                        closed += 1
                    elif status == 'escalated':
                        escalated += 1
            
            analytics_data = {
                'total_conversations': total_conversations,
                'active_conversations': active,
                'closed_conversations': closed,
                'escalated_conversations': escalated,
                'resolution_rate': (closed / total_conversations * 100) if total_conversations > 0 else 0,
                'escalation_rate': (escalated / total_conversations * 100) if total_conversations > 0 else 0
            }
            
            # Cache for 5 minutes
            redis_client.set(analytics_key, analytics_data, expire=300)
        
        return jsonify({
            'analytics': analytics_data,
            'period': period,
            'timestamp': datetime.now(timezone.utc).isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting conversation analytics: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/analytics/agents', methods=['GET'])
@jwt_required()
def get_agent_analytics():
    """Get agent performance analytics"""
    try:
        period = request.args.get('period', '24h')
        
        redis_client = get_redis_client()
        orchestrator = get_agent_orchestrator()
        
        # Get agent metrics
        agent_status = orchestrator.get_agent_status()
        agent_analytics = {}
        
        for agent_id, status in agent_status.items():
            metrics = redis_client.get(f"agent:{agent_id}:metrics") or {}
            agent_analytics[agent_id] = {
                'name': status.get('name', agent_id),
                'status': status.get('status', 'unknown'),
                'conversations_handled': metrics.get('conversations_handled', 0),
                'average_response_time': metrics.get('average_response_time', 0),
                'success_rate': metrics.get('success_rate', 0),
                'customer_satisfaction': metrics.get('customer_satisfaction', 0)
            }
        
        return jsonify({
            'agent_analytics': agent_analytics,
            'period': period,
            'timestamp': datetime.now(timezone.utc).isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting agent analytics: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/search/conversations', methods=['GET'])
@jwt_required()
def search_conversations():
    """Search conversations by text content"""
    try:
        query = request.args.get('q', '').strip()
        if not query:
            return jsonify({'error': 'Search query is required'}), 400
        
        limit = min(int(request.args.get('limit', 20)), 100)
        
        redis_client = get_redis_client()
        
        # Simple text search in conversation messages
        # In production, you'd want to use Elasticsearch or similar
        conversation_keys = redis_client.keys("conversation:*")
        matching_conversations = []
        
        for key in conversation_keys:
            if len(matching_conversations) >= limit:
                break
                
            # Get conversation messages
            messages = redis_client.lrange(f"{key}:messages", 0, -1)
            
            # Search in messages
            for message in messages:
                if isinstance(message, dict) and query.lower() in message.get('content', '').lower():
                    conv_data = redis_client.get(key)
                    if conv_data:
                        matching_conversations.append(conv_data)
                    break
        
        return jsonify({
            'conversations': matching_conversations,
            'query': query,
            'total_found': len(matching_conversations),
            'timestamp': datetime.now(timezone.utc).isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Error searching conversations: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/metrics', methods=['GET'])
@jwt_required()
def get_dashboard_metrics():
    """Get dashboard metrics for the frontend"""
    try:
        redis_client = get_redis_client()
        orchestrator = get_agent_orchestrator()
        
        # Get system metrics
        system_metrics = orchestrator.get_system_metrics()
        
        # Get conversation stats
        conversation_keys = redis_client.keys("conversation:*")
        total_conversations = len(conversation_keys)
        
        # Count active conversations
        active_conversations = 0
        for key in conversation_keys:
            conv_data = redis_client.get(key)
            if conv_data and isinstance(conv_data, dict) and conv_data.get('status') == 'active':
                active_conversations += 1
        
        # Get agent status
        agent_status = orchestrator.get_agent_status()
        active_agents = len([a for a in agent_status.values() if a.get('status') == 'active'])
        
        # Mock some additional metrics (in production these would come from real data)
        metrics = {
            'total_calls': system_metrics.get('total_calls', 0),
            'active_calls': system_metrics.get('active_calls', 0),
            'total_conversations': total_conversations,
            'active_agents': active_agents,
            'avg_call_duration': system_metrics.get('avg_call_duration', 0),
            'call_success_rate': system_metrics.get('call_success_rate', 95.0),
            'ai_response_accuracy': system_metrics.get('ai_response_accuracy', 92.5)
        }
        
        return jsonify({
            'data': metrics,
            'timestamp': datetime.now(timezone.utc).isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting dashboard metrics: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/status', methods=['GET'])
@jwt_required()
def get_dashboard_status():
    """Get system status for the frontend dashboard"""
    try:
        # Check Redis connection
        redis_connected = True
        try:
            redis_client = get_redis_client()
            redis_client.ping()
        except:
            redis_connected = False
        
        # Check Ollama connection
        ollama_connected = True
        try:
            ollama_client = get_ollama_client()
            ollama_status = ollama_client.get_system_status()
            ollama_connected = ollama_status.get('status') == 'healthy'
        except:
            ollama_connected = False
        
        # Check Twilio connection (placeholder - would need actual Twilio client check)
        twilio_connected = True  # Mock for now
        
        # Overall status
        overall_status = 'healthy' if all([redis_connected, ollama_connected, twilio_connected]) else 'degraded'
        
        status_data = {
            'status': overall_status,
            'redis_connected': redis_connected,
            'ollama_connected': ollama_connected,
            'twilio_connected': twilio_connected,
            'timestamp': datetime.now(timezone.utc).isoformat()
        }
        
        return jsonify({
            'data': status_data,
            'timestamp': datetime.now(timezone.utc).isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting system status: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/customers', methods=['GET'])
@jwt_required()
def get_customers():
    """Get list of customers with pagination"""
    try:
        page = int(request.args.get('page', 1))
        per_page = min(int(request.args.get('per_page', 20)), 100)
        search = request.args.get('search', '').strip()
        
        redis_client = get_redis_client()
        
        # Get customer keys from Redis
        customer_keys = redis_client.keys("customer:*")
        
        customers = []
        for key in customer_keys:
            customer_data = redis_client.get(key)
            if customer_data:
                # Filter by search if provided
                if search:
                    if (search.lower() in customer_data.get('name', '').lower() or
                        search.lower() in customer_data.get('email', '').lower() or
                        search.lower() in customer_data.get('phone', '').lower()):
                        customers.append(customer_data)
                else:
                    customers.append(customer_data)
        
        # Sort by created date (most recent first)
        customers.sort(key=lambda x: x.get('created_at', ''), reverse=True)
        
        # Paginate results
        start_idx = (page - 1) * per_page
        end_idx = start_idx + per_page
        paginated_customers = customers[start_idx:end_idx]
        
        return jsonify({
            'customers': paginated_customers,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': len(customers),
                'pages': (len(customers) + per_page - 1) // per_page
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting customers: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/customers', methods=['POST'])
@jwt_required()
def create_customer():
    """Create a new customer"""
    try:
        data = request.get_json()
        
        if not data or not data.get('name') or not data.get('email'):
            return jsonify({'error': 'name and email are required'}), 400
        
        redis_client = get_redis_client()
        
        # Generate customer ID
        import uuid
        customer_id = str(uuid.uuid4())
        
        # Create customer data
        customer_data = {
            'id': customer_id,
            'name': data['name'],
            'email': data['email'],
            'phone': data.get('phone', ''),
            'company': data.get('company', ''),
            'status': data.get('status', 'active'),
            'notes': data.get('notes', ''),
            'created_at': datetime.now(timezone.utc).isoformat(),
            'updated_at': datetime.now(timezone.utc).isoformat()
        }
        
        # Store in Redis
        redis_client.set(f"customer:{customer_id}", customer_data)
        
        return jsonify({
            'customer': customer_data,
            'message': 'Customer created successfully'
        }), 201
        
    except Exception as e:
        logger.error(f"Error creating customer: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/customers/<customer_id>', methods=['GET'])
@jwt_required()
def get_customer(customer_id):
    """Get specific customer information"""
    try:
        redis_client = get_redis_client()
        
        customer_data = redis_client.get(f"customer:{customer_id}")
        if not customer_data:
            return jsonify({'error': 'Customer not found'}), 404
        
        # Get customer's conversation history
        conversation_keys = redis_client.keys(f"conversation:*")
        customer_conversations = []
        
        for key in conversation_keys:
            conv_data = redis_client.get(key)
            if conv_data and conv_data.get('customer_id') == customer_id:
                customer_conversations.append(conv_data)
        
        customer_data['conversations'] = customer_conversations
        
        return jsonify(customer_data), 200
        
    except Exception as e:
        logger.error(f"Error getting customer {customer_id}: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/customers/<customer_id>', methods=['PUT'])
@jwt_required()
def update_customer(customer_id):
    """Update customer information"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Request data is required'}), 400
        
        redis_client = get_redis_client()
        
        # Get existing customer data
        customer_data = redis_client.get(f"customer:{customer_id}")
        if not customer_data:
            return jsonify({'error': 'Customer not found'}), 404
        
        # Update fields
        updatable_fields = ['name', 'email', 'phone', 'company', 'status', 'notes']
        for field in updatable_fields:
            if field in data:
                customer_data[field] = data[field]
        
        customer_data['updated_at'] = datetime.now(timezone.utc).isoformat()
        
        # Store updated data
        redis_client.set(f"customer:{customer_id}", customer_data)
        
        return jsonify({
            'customer': customer_data,
            'message': 'Customer updated successfully'
        }), 200
        
    except Exception as e:
        logger.error(f"Error updating customer {customer_id}: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/customers/<customer_id>', methods=['DELETE'])
@jwt_required()
def delete_customer(customer_id):
    """Delete a customer"""
    try:
        redis_client = get_redis_client()
        
        # Check if customer exists
        customer_data = redis_client.get(f"customer:{customer_id}")
        if not customer_data:
            return jsonify({'error': 'Customer not found'}), 404
        
        # Delete customer data
        redis_client.delete(f"customer:{customer_id}")
        
        return jsonify({
            'message': 'Customer deleted successfully',
            'customer_id': customer_id
        }), 200
        
    except Exception as e:
        logger.error(f"Error deleting customer {customer_id}: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/test/ai', methods=['POST'])
@jwt_required()
def test_ai_response():
    """Test AI response generation"""
    try:
        data = request.get_json()
        
        if not data or not data.get('prompt'):
            return jsonify({'error': 'prompt is required'}), 400
        
        ollama_client = get_ollama_client()
        
        # Generate response
        response = run_async(ollama_client.generate_text(
            prompt=data['prompt'],
            model=data.get('model', 'llama3.1:8b'),
            temperature=data.get('temperature', 0.7),
            max_tokens=data.get('max_tokens', 200)
        ))
        
        return jsonify({
            'response': response,
            'prompt': data['prompt'],
            'model': data.get('model', 'llama3.1:8b'),
            'timestamp': datetime.now(timezone.utc).isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Error testing AI response: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/ai-chat', methods=['POST'])
@jwt_required()
def ai_chat():
    """Enhanced AI chat with knowledge base integration"""
    try:
        data = request.get_json()
        
        if not data or not data.get('message'):
            return jsonify({'error': 'message is required'}), 400
        
        # Get AI chat service
        ai_chat_service = get_ai_chat_service()
        
        # Process message with knowledge base integration synchronously to preserve Flask context
        result = ai_chat_service.process_chat_message_sync(
            message=data['message'],
            conversation_context=data.get('conversation_context', [])
        )
        
        return jsonify(result), 200
        
    except Exception as e:
        logger.error(f"Error processing AI chat: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/ai-chat/suggestions', methods=['GET'])
@jwt_required()
def get_chat_suggestions():
    """Get suggested questions for AI chat"""
    try:
        intent = request.args.get('intent')
        
        ai_chat_service = get_ai_chat_service()
        suggestions = run_async(ai_chat_service.get_suggested_questions(intent))
        
        return jsonify({
            'suggestions': suggestions,
            'intent': intent,
            'timestamp': datetime.now(timezone.utc).isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting chat suggestions: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/ai-chat/knowledge-stats', methods=['GET'])
@jwt_required()
def get_knowledge_stats():
    """Get knowledge base statistics for AI chat"""
    try:
        ai_chat_service = get_ai_chat_service()
        stats = ai_chat_service.get_knowledge_base_stats()
        
        return jsonify(stats), 200
        
    except Exception as e:
        logger.error(f"Error getting knowledge base stats: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/knowledge-base', methods=['GET'])
@jwt_required()
def get_knowledge_articles():
    """Get knowledge base articles with search and filtering"""
    try:
        from app.models.knowledge_base import KnowledgeArticle, KnowledgeCategory, KnowledgeStatus
        
        # Get query parameters
        page = int(request.args.get('page', 1))
        per_page = min(int(request.args.get('per_page', 20)), 100)
        search_query = request.args.get('search', '').strip()
        category = request.args.get('category')
        featured_only = request.args.get('featured_only', '').lower() == 'true'
        
        # Build query
        query = KnowledgeArticle.query.filter_by(status=KnowledgeStatus.PUBLISHED)
        
        # Apply filters
        if search_query:
            articles = KnowledgeArticle.search_by_text(search_query, limit=per_page)
            total = len(articles)
            # Manual pagination for search results
            start_idx = (page - 1) * per_page
            end_idx = start_idx + per_page
            articles = articles[start_idx:end_idx]
        else:
            if category:
                try:
                    category_enum = KnowledgeCategory(category)
                    query = query.filter_by(category=category_enum)
                except ValueError:
                    return jsonify({'error': 'Invalid category'}), 400
            
            if featured_only:
                query = query.filter_by(is_featured=True)
            
            # Get total count
            total = query.count()
            
            # Apply pagination
            articles = query.order_by(KnowledgeArticle.sort_order, KnowledgeArticle.view_count.desc()).offset(
                (page - 1) * per_page
            ).limit(per_page).all()
        
        # Convert to dictionaries
        articles_data = []
        for article in articles:
            article_data = article.to_dict(include_content=False)
            articles_data.append(article_data)
        
        return jsonify({
            'articles': articles_data,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'pages': (total + per_page - 1) // per_page
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting knowledge articles: {e}")
        return jsonify({'error': str(e)}), 500


@api_bp.route('/knowledge-base/<int:article_id>', methods=['GET'])
@jwt_required()
def get_knowledge_article(article_id):
    """Get specific knowledge base article"""
    try:
        from app.models.knowledge_base import KnowledgeArticle
        
        article = KnowledgeArticle.query.get_or_404(article_id)
        
        # Increment view count
        article.increment_view_count()
        
        return jsonify(article.to_dict()), 200
        
    except Exception as e:
        logger.error(f"Error getting knowledge article {article_id}: {e}")
        return jsonify({'error': str(e)}), 500
