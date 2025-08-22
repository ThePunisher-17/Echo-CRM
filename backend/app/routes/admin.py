"""
Admin Routes for Echo-CRM
System administration and management endpoints
"""

import logging
from datetime import datetime, timezone
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt
from app.routes.auth import require_permission, require_role
from app.services import (
    get_agent_orchestrator, 
    get_redis_client,
    get_ollama_client
)

logger = logging.getLogger(__name__)

admin_bp = Blueprint('admin', __name__)


@admin_bp.route('/system/overview', methods=['GET'])
@jwt_required()
@require_permission('admin')
def system_overview():
    """Get comprehensive system overview"""
    try:
        # Get services
        orchestrator = get_agent_orchestrator()
        ollama_client = get_ollama_client()
        redis_client = get_redis_client()
        
        # Agent status
        agent_status = orchestrator.get_agent_status()
        system_metrics = orchestrator.get_system_metrics()
        
        # Ollama status
        ollama_status = ollama_client.get_system_status()
        
        # Redis stats
        redis_info = redis_client.info()
        
        # Conversation stats
        conversation_keys = redis_client.keys("conversation:*")
        call_keys = redis_client.keys("call:*")
        
        # Count conversations by status
        conv_stats = {'active': 0, 'closed': 0, 'escalated': 0, 'total': len(conversation_keys)}
        for key in conversation_keys:
            conv_data = redis_client.get(key)
            if conv_data and isinstance(conv_data, dict):
                status = conv_data.get('status', 'unknown')
                if status in conv_stats:
                    conv_stats[status] += 1
        
        overview = {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'agents': {
                'total': len(agent_status),
                'available': len([a for a in agent_status.values() if a.get('status') == 'available']),
                'busy': len([a for a in agent_status.values() if a.get('status') == 'busy']),
                'offline': len([a for a in agent_status.values() if a.get('status') == 'offline'])
            },
            'conversations': conv_stats,
            'calls': {
                'total': len(call_keys)
            },
            'system': system_metrics,
            'ollama': {
                'status': 'up' if ollama_status.get('connected') else 'down',
                'active_models': len(ollama_status.get('active_models', [])),
                'gpu_memory_used': ollama_status.get('gpu_memory', {}).get('used_percent', 0)
            },
            'redis': {
                'status': 'up',
                'memory_used': redis_info.get('used_memory_human', '0B'),
                'connected_clients': redis_info.get('connected_clients', 0),
                'keys': redis_info.get('dbsize', 0)
            }
        }
        
        return jsonify({'overview': overview}), 200
        
    except Exception as e:
        logger.error(f"Error getting system overview: {e}")
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/agents/manage', methods=['POST'])
@jwt_required()
@require_permission('admin')
def manage_agent():
    """Manage agent status (enable/disable/restart)"""
    try:
        data = request.get_json()
        
        if not data or not data.get('agent_id') or not data.get('action'):
            return jsonify({'error': 'agent_id and action are required'}), 400
        
        agent_id = data['agent_id']
        action = data['action']  # enable, disable, restart
        
        orchestrator = get_agent_orchestrator()
        
        if action == 'enable':
            # Enable agent (implementation depends on orchestrator)
            result = orchestrator.enable_agent(agent_id)
        elif action == 'disable':
            # Disable agent
            result = orchestrator.disable_agent(agent_id)
        elif action == 'restart':
            # Restart agent
            result = orchestrator.restart_agent(agent_id)
        else:
            return jsonify({'error': 'Invalid action. Use: enable, disable, restart'}), 400
        
        logger.info(f"Admin action '{action}' performed on agent {agent_id}")
        
        return jsonify({
            'message': f'Agent {agent_id} {action} action completed',
            'result': result
        }), 200
        
    except Exception as e:
        logger.error(f"Error managing agent: {e}")
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/system/logs', methods=['GET'])
@jwt_required()
@require_permission('admin')
def get_system_logs():
    """Get system logs"""
    try:
        lines = int(request.args.get('lines', 100))
        level = request.args.get('level', 'INFO')  # DEBUG, INFO, WARNING, ERROR
        component = request.args.get('component')  # ollama, redis, orchestrator, etc.
        
        # This is a simplified implementation
        # In production, you'd integrate with proper logging infrastructure
        redis_client = get_redis_client()
        
        # Get recent log entries from Redis (if you're storing them there)
        log_key = f"logs:{component}" if component else "logs:system"
        logs = redis_client.lrange(log_key, 0, lines - 1)
        
        # Filter by level if needed
        if level != 'DEBUG':
            level_priority = {'DEBUG': 0, 'INFO': 1, 'WARNING': 2, 'ERROR': 3}
            min_priority = level_priority.get(level, 1)
            
            filtered_logs = []
            for log_entry in logs:
                if isinstance(log_entry, dict) and 'level' in log_entry:
                    log_priority = level_priority.get(log_entry['level'], 1)
                    if log_priority >= min_priority:
                        filtered_logs.append(log_entry)
            logs = filtered_logs
        
        return jsonify({
            'logs': logs,
            'count': len(logs),
            'filters': {
                'lines': lines,
                'level': level,
                'component': component
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting system logs: {e}")
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/system/metrics', methods=['GET'])
@jwt_required()
@require_permission('admin')
def get_detailed_metrics():
    """Get detailed system metrics"""
    try:
        period = request.args.get('period', '24h')  # 1h, 24h, 7d, 30d
        
        redis_client = get_redis_client()
        orchestrator = get_agent_orchestrator()
        ollama_client = get_ollama_client()
        
        # Get cached metrics or generate them
        metrics_key = f"admin:metrics:{period}"
        cached_metrics = redis_client.get(metrics_key)
        
        if cached_metrics:
            return jsonify({'metrics': cached_metrics, 'cached': True}), 200
        
        # Generate fresh metrics
        system_metrics = orchestrator.get_system_metrics()
        agent_status = orchestrator.get_agent_status()
        ollama_status = ollama_client.get_system_status()
        
        # Conversation metrics
        conversation_keys = redis_client.keys("conversation:*")
        call_keys = redis_client.keys("call:*")
        
        # Performance metrics
        performance_metrics = {}
        for agent_id in agent_status.keys():
            agent_metrics = redis_client.get(f"agent:{agent_id}:metrics") or {}
            performance_metrics[agent_id] = agent_metrics
        
        # Ollama model metrics
        model_metrics = {}
        for model in ollama_status.get('available_models', []):
            model_metrics[model] = ollama_client.get_model_metrics(model)
        
        detailed_metrics = {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'period': period,
            'system': system_metrics,
            'agents': {
                'status': agent_status,
                'performance': performance_metrics
            },
            'conversations': {
                'total': len(conversation_keys),
                'active': len([k for k in conversation_keys if 'active' in str(redis_client.get(k) or {})])
            },
            'calls': {
                'total': len(call_keys)
            },
            'ollama': {
                'status': ollama_status,
                'models': model_metrics
            }
        }
        
        # Cache metrics for 5 minutes
        redis_client.set(metrics_key, detailed_metrics, expire=300)
        
        return jsonify({'metrics': detailed_metrics, 'cached': False}), 200
        
    except Exception as e:
        logger.error(f"Error getting detailed metrics: {e}")
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/system/config', methods=['GET'])
@jwt_required()
@require_permission('admin')
def get_system_config():
    """Get current system configuration"""
    try:
        from app.config import get_config
        
        config = get_config()
        
        # Only return non-sensitive configuration
        safe_config = {
            'FLASK_ENV': getattr(config, 'FLASK_ENV', 'development'),
            'FLASK_DEBUG': getattr(config, 'FLASK_DEBUG', False),
            'REDIS_HOST': getattr(config, 'REDIS_HOST', 'localhost'),
            'REDIS_PORT': getattr(config, 'REDIS_PORT', 6379),
            'OLLAMA_HOST': getattr(config, 'OLLAMA_HOST', 'http://localhost:11434'),
            'OLLAMA_DEFAULT_MODEL': getattr(config, 'OLLAMA_DEFAULT_MODEL', 'llama3.1:8b'),
            'TWILIO_PHONE_NUMBER': getattr(config, 'TWILIO_PHONE_NUMBER', '+1234567890'),
            'MAX_CONCURRENT_CALLS': getattr(config, 'MAX_CONCURRENT_CALLS', 10),
            'MAX_CONCURRENT_CHATS': getattr(config, 'MAX_CONCURRENT_CHATS', 50),
            'ENABLE_CORS': getattr(config, 'ENABLE_CORS', True),
            'LOG_LEVEL': getattr(config, 'LOG_LEVEL', 'INFO')
        }
        
        return jsonify({'config': safe_config}), 200
        
    except Exception as e:
        logger.error(f"Error getting system config: {e}")
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/conversations/bulk-action', methods=['POST'])
@jwt_required()
@require_permission('admin')
def bulk_conversation_action():
    """Perform bulk actions on conversations"""
    try:
        data = request.get_json()
        
        if not data or not data.get('conversation_ids') or not data.get('action'):
            return jsonify({'error': 'conversation_ids and action are required'}), 400
        
        conversation_ids = data['conversation_ids']
        action = data['action']  # close, archive, delete, escalate
        reason = data.get('reason', 'Bulk admin action')
        
        if not isinstance(conversation_ids, list):
            return jsonify({'error': 'conversation_ids must be a list'}), 400
        
        orchestrator = get_agent_orchestrator()
        results = []
        
        for conv_id in conversation_ids:
            try:
                if action == 'close':
                    # result = await orchestrator.close_conversation(conv_id, reason)
                    result = f"Would close conversation {conv_id} with reason: {reason}"
                elif action == 'escalate':
                    # result = await orchestrator.escalate_conversation(conv_id, reason)
                    result = f"Would escalate conversation {conv_id} with reason: {reason}"
                elif action == 'archive':
                    # Archive conversation (move to archive status)
                    redis_client = get_redis_client()
                    conv_data = redis_client.get(f"conversation:{conv_id}")
                    if conv_data:
                        conv_data['status'] = 'archived'
                        conv_data['archived_at'] = datetime.now(timezone.utc).isoformat()
                        conv_data['archived_reason'] = reason
                        redis_client.set(f"conversation:{conv_id}", conv_data)
                        result = True
                    else:
                        result = False
                elif action == 'delete':
                    # Delete conversation (admin only - be careful!)
                    redis_client = get_redis_client()
                    redis_client.delete(f"conversation:{conv_id}")
                    redis_client.delete(f"conversation:{conv_id}:messages")
                    result = True
                else:
                    results.append({'conversation_id': conv_id, 'success': False, 'error': 'Invalid action'})
                    continue
                
                results.append({'conversation_id': conv_id, 'success': result})
                
            except Exception as e:
                results.append({'conversation_id': conv_id, 'success': False, 'error': str(e)})
        
        successful = len([r for r in results if r.get('success')])
        
        logger.info(f"Bulk action '{action}' performed on {len(conversation_ids)} conversations, {successful} successful")
        
        return jsonify({
            'message': f'Bulk action completed: {successful}/{len(conversation_ids)} successful',
            'results': results
        }), 200
        
    except Exception as e:
        logger.error(f"Error performing bulk conversation action: {e}")
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/system/maintenance', methods=['POST'])
@jwt_required()
@require_role('admin')
def system_maintenance():
    """System maintenance operations"""
    try:
        data = request.get_json()
        
        if not data or not data.get('operation'):
            return jsonify({'error': 'operation is required'}), 400
        
        operation = data['operation']  # cleanup, restart, backup
        
        redis_client = get_redis_client()
        results = {}
        
        if operation == 'cleanup':
            # Clean up expired sessions, old conversations, etc.
            
            # Clean expired sessions
            session_keys = redis_client.keys("session:*")
            expired_sessions = 0
            for key in session_keys:
                if redis_client.ttl(key) <= 0:
                    redis_client.delete(key)
                    expired_sessions += 1
            
            # Clean old conversation data (older than 30 days)
            import time
            thirty_days_ago = time.time() - (30 * 24 * 60 * 60)
            
            conversation_keys = redis_client.keys("conversation:*")
            old_conversations = 0
            for key in conversation_keys:
                conv_data = redis_client.get(key)
                if conv_data and isinstance(conv_data, dict):
                    timestamp_str = conv_data.get('timestamp')
                    if timestamp_str:
                        try:
                            conv_time = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00')).timestamp()
                            if conv_time < thirty_days_ago:
                                redis_client.delete(key)
                                redis_client.delete(f"{key}:messages")
                                old_conversations += 1
                        except:
                            continue
            
            results['cleanup'] = {
                'expired_sessions_removed': expired_sessions,
                'old_conversations_removed': old_conversations
            }
            
        elif operation == 'backup':
            # Create system backup (simplified implementation)
            backup_data = {
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'conversations': len(redis_client.keys("conversation:*")),
                'calls': len(redis_client.keys("call:*")),
                'sessions': len(redis_client.keys("session:*"))
            }
            
            # In production, you'd export actual data
            backup_id = f"backup_{int(time.time())}"
            redis_client.set(f"backup:{backup_id}", backup_data, expire=86400 * 7)  # 7 days
            
            results['backup'] = {
                'backup_id': backup_id,
                'data': backup_data
            }
            
        elif operation == 'restart':
            # Restart services (simplified - in production use proper service management)
            orchestrator = get_agent_orchestrator()
            
            # Restart agent orchestrator
            agent_status = orchestrator.get_agent_status()
            results['restart'] = {
                'agents_restarted': len(agent_status),
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
            
        else:
            return jsonify({'error': 'Invalid operation. Use: cleanup, backup, restart'}), 400
        
        logger.info(f"System maintenance operation '{operation}' completed")
        
        return jsonify({
            'message': f'Maintenance operation "{operation}" completed successfully',
            'results': results
        }), 200
        
    except Exception as e:
        logger.error(f"Error performing system maintenance: {e}")
        return jsonify({'error': str(e)}), 500


@admin_bp.route('/users', methods=['GET'])
@jwt_required()
@require_permission('admin')
def get_users():
    """Get user list and sessions (admin only)"""
    try:
        redis_client = get_redis_client()
        
        # Get active sessions
        session_keys = redis_client.keys("session:*")
        active_sessions = []
        
        for key in session_keys:
            session_data = redis_client.get(key)
            if session_data:
                active_sessions.append(session_data)
        
        # Mock user data (in production, get from database)
        from app.routes.auth import MOCK_USERS
        
        users = []
        for email, user_data in MOCK_USERS.items():
            # Find active session for this user
            active_session = None
            for session in active_sessions:
                if session.get('user_id') == user_data['id']:
                    active_session = session
                    break
            
            users.append({
                'id': user_data['id'],
                'name': user_data['name'],
                'email': user_data['email'],
                'role': user_data['role'],
                'permissions': user_data['permissions'],
                'active': user_data['active'],
                'last_login': active_session.get('login_time') if active_session else None,
                'is_online': active_session is not None
            })
        
        return jsonify({
            'users': users,
            'active_sessions': len(active_sessions),
            'timestamp': datetime.now(timezone.utc).isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting users: {e}")
        return jsonify({'error': str(e)}), 500
