"""
Authentication Routes for Echo-CRM
JWT-based authentication with role-based access control
"""

import logging
from datetime import datetime, timezone, timedelta
from flask import Blueprint, jsonify, request
from flask_jwt_extended import (
    create_access_token, 
    create_refresh_token, 
    jwt_required, 
    get_jwt_identity,
    get_jwt
)
from werkzeug.security import check_password_hash, generate_password_hash
from app.services.redis_client import get_redis_client

logger = logging.getLogger(__name__)

auth_bp = Blueprint('auth', __name__)

# Mock user database - In production, use proper database
MOCK_USERS = {
    'admin@echo-crm.com': {
        'id': 'admin-001',
        'name': 'System Administrator',
        'email': 'admin@echo-crm.com',
        'password_hash': generate_password_hash('admin123'),  # Change in production!
        'role': 'admin',
        'permissions': ['read', 'write', 'admin', 'system'],
        'active': True
    },
    'agent@echo-crm.com': {
        'id': 'agent-001', 
        'name': 'Customer Service Agent',
        'email': 'agent@echo-crm.com',
        'password_hash': generate_password_hash('agent123'),  # Change in production!
        'role': 'agent',
        'permissions': ['read', 'write'],
        'active': True
    },
    'supervisor@echo-crm.com': {
        'id': 'supervisor-001',
        'name': 'Customer Service Supervisor',
        'email': 'supervisor@echo-crm.com',
        'password_hash': generate_password_hash('supervisor123'),  # Change in production!
        'role': 'supervisor',
        'permissions': ['read', 'write', 'supervise'],
        'active': True
    }
}


@auth_bp.route('/login', methods=['POST'])
def login():
    """User login endpoint"""
    try:
        data = request.get_json()
        
        if not data or not data.get('email') or not data.get('password'):
            return jsonify({'error': 'Email and password are required'}), 400
        
        email = data['email'].lower().strip()
        password = data['password']
        
        # Check if user exists
        user = MOCK_USERS.get(email)
        if not user:
            logger.warning(f"Login attempt with invalid email: {email}")
            return jsonify({'error': 'Invalid credentials'}), 401
        
        # Check if user is active
        if not user.get('active', False):
            logger.warning(f"Login attempt with inactive user: {email}")
            return jsonify({'error': 'Account is disabled'}), 401
        
        # Verify password
        if not check_password_hash(user['password_hash'], password):
            logger.warning(f"Invalid password for user: {email}")
            return jsonify({'error': 'Invalid credentials'}), 401
        
        # Create JWT tokens
        access_token = create_access_token(
            identity=user['id'],
            additional_claims={
                'email': user['email'],
                'role': user['role'],
                'permissions': user['permissions']
            }
        )
        
        refresh_token = create_refresh_token(identity=user['id'])
        
        # Store session in Redis
        redis_client = get_redis_client()
        session_data = {
            'user_id': user['id'],
            'email': user['email'],
            'role': user['role'],
            'login_time': datetime.now(timezone.utc).isoformat(),
            'last_activity': datetime.now(timezone.utc).isoformat()
        }
        redis_client.set(f"session:{user['id']}", session_data, expire=86400)  # 24 hours
        
        logger.info(f"User logged in successfully: {email}")
        
        return jsonify({
            'access_token': access_token,
            'refresh_token': refresh_token,
            'user': {
                'id': user['id'],
                'name': user['name'],
                'email': user['email'],
                'role': user['role'],
                'permissions': user['permissions']
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Login error: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """User logout endpoint"""
    try:
        current_user_id = get_jwt_identity()
        
        # Remove session from Redis
        redis_client = get_redis_client()
        redis_client.delete(f"session:{current_user_id}")
        
        # Add token to blacklist
        jti = get_jwt()['jti']
        redis_client.set(f"blacklist:{jti}", "true", expire=86400)  # 24 hours
        
        logger.info(f"User logged out: {current_user_id}")
        
        return jsonify({'message': 'Successfully logged out'}), 200
        
    except Exception as e:
        logger.error(f"Logout error: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    """Refresh access token"""
    try:
        current_user_id = get_jwt_identity()
        
        # Get user data
        user = None
        for email, user_data in MOCK_USERS.items():
            if user_data['id'] == current_user_id:
                user = user_data
                break
        
        if not user or not user.get('active', False):
            return jsonify({'error': 'User not found or inactive'}), 401
        
        # Create new access token
        new_token = create_access_token(
            identity=current_user_id,
            additional_claims={
                'email': user['email'],
                'role': user['role'],
                'permissions': user['permissions']
            }
        )
        
        # Update session activity
        redis_client = get_redis_client()
        session_data = redis_client.get(f"session:{current_user_id}")
        if session_data:
            session_data['last_activity'] = datetime.now(timezone.utc).isoformat()
            redis_client.set(f"session:{current_user_id}", session_data, expire=86400)
        
        logger.info(f"Token refreshed for user: {current_user_id}")
        
        return jsonify({'access_token': new_token}), 200
        
    except Exception as e:
        logger.error(f"Token refresh error: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    """Get current user profile"""
    try:
        current_user_id = get_jwt_identity()
        
        # Get user data
        user = None
        for email, user_data in MOCK_USERS.items():
            if user_data['id'] == current_user_id:
                user = user_data
                break
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        # Get session data
        redis_client = get_redis_client()
        session_data = redis_client.get(f"session:{current_user_id}") or {}
        
        profile = {
            'id': user['id'],
            'name': user['name'],
            'email': user['email'],
            'role': user['role'],
            'permissions': user['permissions'],
            'login_time': session_data.get('login_time'),
            'last_activity': session_data.get('last_activity')
        }
        
        return jsonify({'profile': profile}), 200
        
    except Exception as e:
        logger.error(f"Get profile error: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@auth_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    """Update current user profile"""
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        # Get user data
        user_email = None
        for email, user_data in MOCK_USERS.items():
            if user_data['id'] == current_user_id:
                user_email = email
                break
        
        if not user_email or user_email not in MOCK_USERS:
            return jsonify({'error': 'User not found'}), 404
        
        # Update allowed fields
        user = MOCK_USERS[user_email]
        
        if 'name' in data:
            user['name'] = data['name'].strip()
        
        # Note: Email and role changes would require admin privileges
        # Password changes should go through a separate endpoint with current password verification
        
        logger.info(f"Profile updated for user: {current_user_id}")
        
        return jsonify({
            'message': 'Profile updated successfully',
            'profile': {
                'id': user['id'],
                'name': user['name'],
                'email': user['email'],
                'role': user['role'],
                'permissions': user['permissions']
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Update profile error: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@auth_bp.route('/change-password', methods=['POST'])
@jwt_required()
def change_password():
    """Change user password"""
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json()
        
        if not data or not data.get('current_password') or not data.get('new_password'):
            return jsonify({'error': 'Current password and new password are required'}), 400
        
        current_password = data['current_password']
        new_password = data['new_password']
        
        # Validate new password strength
        if len(new_password) < 8:
            return jsonify({'error': 'New password must be at least 8 characters long'}), 400
        
        # Get user data
        user_email = None
        for email, user_data in MOCK_USERS.items():
            if user_data['id'] == current_user_id:
                user_email = email
                break
        
        if not user_email or user_email not in MOCK_USERS:
            return jsonify({'error': 'User not found'}), 404
        
        user = MOCK_USERS[user_email]
        
        # Verify current password
        if not check_password_hash(user['password_hash'], current_password):
            return jsonify({'error': 'Current password is incorrect'}), 401
        
        # Update password
        user['password_hash'] = generate_password_hash(new_password)
        
        logger.info(f"Password changed for user: {current_user_id}")
        
        return jsonify({'message': 'Password changed successfully'}), 200
        
    except Exception as e:
        logger.error(f"Change password error: {e}")
        return jsonify({'error': 'Internal server error'}), 500


@auth_bp.route('/validate', methods=['POST'])
@jwt_required()
def validate_token():
    """Validate JWT token"""
    try:
        current_user_id = get_jwt_identity()
        claims = get_jwt()
        
        # Check if token is blacklisted
        redis_client = get_redis_client()
        jti = claims['jti']
        
        if redis_client.get(f"blacklist:{jti}"):
            return jsonify({'error': 'Token is blacklisted'}), 401
        
        # Update session activity
        session_data = redis_client.get(f"session:{current_user_id}")
        if session_data:
            session_data['last_activity'] = datetime.now(timezone.utc).isoformat()
            redis_client.set(f"session:{current_user_id}", session_data, expire=86400)
        
        return jsonify({
            'valid': True,
            'user_id': current_user_id,
            'role': claims.get('role'),
            'permissions': claims.get('permissions', [])
        }), 200
        
    except Exception as e:
        logger.error(f"Token validation error: {e}")
        return jsonify({'error': 'Invalid token'}), 401


@auth_bp.route('/permissions', methods=['GET'])
@jwt_required()
def get_permissions():
    """Get user permissions"""
    try:
        claims = get_jwt()
        
        return jsonify({
            'role': claims.get('role'),
            'permissions': claims.get('permissions', [])
        }), 200
        
    except Exception as e:
        logger.error(f"Get permissions error: {e}")
        return jsonify({'error': 'Internal server error'}), 500


def require_permission(permission):
    """Decorator to require specific permission"""
    def decorator(f):
        def decorated_function(*args, **kwargs):
            try:
                claims = get_jwt()
                user_permissions = claims.get('permissions', [])
                
                if permission not in user_permissions:
                    return jsonify({'error': 'Insufficient permissions'}), 403
                
                return f(*args, **kwargs)
                
            except Exception as e:
                logger.error(f"Permission check error: {e}")
                return jsonify({'error': 'Permission check failed'}), 500
        
        decorated_function.__name__ = f.__name__
        return decorated_function
    
    return decorator


def require_role(role):
    """Decorator to require specific role"""
    def decorator(f):
        def decorated_function(*args, **kwargs):
            try:
                claims = get_jwt()
                user_role = claims.get('role')
                
                if user_role != role:
                    return jsonify({'error': f'Role {role} required'}), 403
                
                return f(*args, **kwargs)
                
            except Exception as e:
                logger.error(f"Role check error: {e}")
                return jsonify({'error': 'Role check failed'}), 500
        
        decorated_function.__name__ = f.__name__
        return decorated_function
    
    return decorator
