"""
AI Chat Service with Knowledge Base Integration
Provides intelligent chatbot responses using knowledge base and multi-agent system
"""

import logging
import json
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple, Any
from sqlalchemy import and_

from app.models.knowledge_base import KnowledgeArticle, KnowledgeCategory, KnowledgeStatus
from app.services import get_ollama_client, get_agent_orchestrator
from app.models import db

logger = logging.getLogger(__name__)

class AIChatService:
    """Enhanced AI chat service with knowledge base integration"""
    
    def __init__(self):
        try:
            self.ollama_client = get_ollama_client()
        except Exception as e:
            logger.warning(f"Failed to initialize Ollama client: {e}")
            self.ollama_client = None
            
        try:
            self.agent_orchestrator = get_agent_orchestrator()
        except Exception as e:
            logger.warning(f"Failed to initialize agent orchestrator: {e}")
            self.agent_orchestrator = None
        
        # Define intent categories for better routing
        self.intent_keywords = {
            'platform_info': ['what is echo-crm', 'echo crm', 'platform', 'features', 'capabilities'],
            'setup_help': ['setup', 'configure', 'install', 'getting started', 'first time'],
            'pricing': ['price', 'cost', 'billing', 'plan', 'subscription', 'payment'],
            'technical_support': ['error', 'problem', 'issue', 'troubleshoot', 'not working', 'bug'],
            'ai_agents': ['ai agent', 'bot', 'chatbot', 'agent configuration', 'artificial intelligence'],
            'privacy_security': ['privacy', 'security', 'data protection', 'gdpr', 'encryption'],
            'analytics': ['analytics', 'reports', 'dashboard', 'metrics', 'statistics'],
            'integration': ['integrate', 'api', 'webhook', 'connect', 'sync'],
            'training': ['training', 'tutorial', 'guide', 'how to', 'learn'],
            'general': ['help', 'support', 'question', 'information']
        }
    
    def process_chat_message_sync(self, message: str, conversation_context: Optional[List[Dict]] = None) -> Dict[str, Any]:
        """
        Process a chat message and generate an intelligent response (synchronous version)
        
        Args:
            message: User's message
            conversation_context: Previous conversation messages for context
            
        Returns:
            Dictionary containing response and metadata
        """
        try:
            # Analyze message intent
            intent = self._analyze_intent(message)
            logger.info(f"Detected intent: {intent} for message: {message[:50]}...")
            
            # Search knowledge base for relevant information (synchronous)
            knowledge_results = self._search_knowledge_base_sync(message, intent)
            
            # Generate contextual response (synchronous)
            response = self._generate_response_sync(
                message=message,
                intent=intent,
                knowledge_results=knowledge_results,
                conversation_context=conversation_context
            )
            
            return {
                'response': response,
                'intent': intent,
                'knowledge_articles_used': len(knowledge_results),
                'confidence_score': self._calculate_confidence_score(knowledge_results),
                'sources': [result['title'] for result in knowledge_results[:3]],
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error processing chat message: {e}")
            return {
                'response': "I apologize, but I'm experiencing some technical difficulties. Please try again in a moment or contact our support team for immediate assistance.",
                'intent': 'error',
                'knowledge_articles_used': 0,
                'confidence_score': 0.0,
                'sources': [],
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'error': str(e)
            }

    async def process_chat_message(self, message: str, conversation_context: Optional[List[Dict]] = None) -> Dict[str, Any]:
        """
        Process a chat message and generate an intelligent response
        
        Args:
            message: User's message
            conversation_context: Previous conversation messages for context
            
        Returns:
            Dictionary containing response and metadata
        """
        try:
            # Analyze message intent
            intent = self._analyze_intent(message)
            logger.info(f"Detected intent: {intent} for message: {message[:50]}...")
            
            # Search knowledge base for relevant information
            knowledge_results = await self._search_knowledge_base(message, intent)
            
            # Generate contextual response
            response = await self._generate_response(
                message=message,
                intent=intent,
                knowledge_results=knowledge_results,
                conversation_context=conversation_context
            )
            
            return {
                'response': response,
                'intent': intent,
                'knowledge_articles_used': len(knowledge_results),
                'confidence_score': self._calculate_confidence_score(knowledge_results),
                'sources': [result['title'] for result in knowledge_results[:3]],
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error processing chat message: {e}")
            return {
                'response': "I apologize, but I'm experiencing some technical difficulties. Please try again in a moment or contact our support team for immediate assistance.",
                'intent': 'error',
                'knowledge_articles_used': 0,
                'confidence_score': 0.0,
                'sources': [],
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'error': str(e)
            }
    
    def _analyze_intent(self, message: str) -> str:
        """Analyze message to determine user intent"""
        message_lower = message.lower()
        
        # Count matches for each intent category
        intent_scores = {}
        for intent, keywords in self.intent_keywords.items():
            score = sum(1 for keyword in keywords if keyword in message_lower)
            if score > 0:
                intent_scores[intent] = score
        
        # Return intent with highest score, or 'general' if no matches
        if intent_scores:
            return max(intent_scores, key=intent_scores.get)
        return 'general'
    
    async def _search_knowledge_base(self, message: str, intent: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Search knowledge base for relevant articles"""
        try:
            from flask import current_app
            
            # Ensure we have Flask application context for database access
            if not current_app:
                logger.warning("No Flask application context available for knowledge base search")
                return []
            
            # Perform text-based search
            articles = KnowledgeArticle.search_by_text(message, limit=limit)
            
            # If no results from text search, try category-based search
            if not articles and intent != 'general':
                category_mapping = {
                    'platform_info': KnowledgeCategory.FAQ,
                    'setup_help': KnowledgeCategory.SOP,
                    'pricing': KnowledgeCategory.FAQ,
                    'technical_support': KnowledgeCategory.TROUBLESHOOTING,
                    'ai_agents': KnowledgeCategory.TRAINING,
                    'privacy_security': KnowledgeCategory.POLICY,
                    'analytics': KnowledgeCategory.PRODUCT_INFO,
                    'integration': KnowledgeCategory.TROUBLESHOOTING,
                    'training': KnowledgeCategory.TRAINING
                }
                
                if intent in category_mapping:
                    articles = KnowledgeArticle.get_by_category(category_mapping[intent], limit=3)
            
            # Convert to dictionaries with relevance scoring
            results = []
            for article in articles:
                relevance_score = self._calculate_relevance(message, article)
                results.append({
                    'id': article.id,
                    'title': article.title,
                    'content': article.content,
                    'summary': article.summary,
                    'category': article.category.value,
                    'subcategory': article.subcategory,
                    'keywords': article.keywords,
                    'relevance_score': relevance_score,
                    'is_featured': article.is_featured
                })
            
            # Sort by relevance score
            results.sort(key=lambda x: x['relevance_score'], reverse=True)
            
            return results
            
        except Exception as e:
            logger.error(f"Error searching knowledge base: {e}")
            return []
    
    def _search_knowledge_base_sync(self, message: str, intent: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Search knowledge base for relevant articles (synchronous version)"""
        try:
            # Perform text-based search
            articles = KnowledgeArticle.search_by_text(message, limit=limit)
            
            # If no results from text search, try category-based search
            if not articles and intent != 'general':
                category_mapping = {
                    'platform_info': KnowledgeCategory.FAQ,
                    'setup_help': KnowledgeCategory.SOP,
                    'pricing': KnowledgeCategory.FAQ,
                    'technical_support': KnowledgeCategory.TROUBLESHOOTING,
                    'ai_agents': KnowledgeCategory.TRAINING,
                    'privacy_security': KnowledgeCategory.POLICY,
                    'analytics': KnowledgeCategory.PRODUCT_INFO,
                    'integration': KnowledgeCategory.TROUBLESHOOTING,
                    'training': KnowledgeCategory.TRAINING
                }
                
                if intent in category_mapping:
                    articles = KnowledgeArticle.get_by_category(category_mapping[intent], limit=3)
            
            # Convert to dictionaries with relevance scoring
            results = []
            for article in articles:
                relevance_score = self._calculate_relevance(message, article)
                results.append({
                    'id': article.id,
                    'title': article.title,
                    'content': article.content,
                    'summary': article.summary,
                    'category': article.category.value,
                    'subcategory': article.subcategory,
                    'keywords': article.keywords,
                    'relevance_score': relevance_score,
                    'is_featured': article.is_featured
                })
            
            # Sort by relevance score
            results.sort(key=lambda x: x['relevance_score'], reverse=True)
            
            return results
            
        except Exception as e:
            logger.error(f"Error searching knowledge base: {e}")
            return []
    
    def _calculate_relevance(self, message: str, article: KnowledgeArticle) -> float:
        """Calculate relevance score between message and article"""
        message_lower = message.lower()
        relevance_score = 0.0
        
        # Check title relevance (highest weight)
        title_matches = sum(1 for word in message_lower.split() 
                          if word in article.title.lower())
        relevance_score += title_matches * 3.0
        
        # Check summary relevance
        if article.summary:
            summary_matches = sum(1 for word in message_lower.split() 
                                if word in article.summary.lower())
            relevance_score += summary_matches * 2.0
        
        # Check keywords relevance
        if article.keywords:
            keyword_matches = sum(1 for word in message_lower.split() 
                                if word in article.keywords.lower())
            relevance_score += keyword_matches * 1.5
        
        # Boost featured articles
        if article.is_featured:
            relevance_score *= 1.2
        
        # Boost articles with high helpfulness ratio
        if article.helpfulness_ratio > 0.8:
            relevance_score *= 1.1
        
        return relevance_score
    
    async def _generate_response(self, message: str, intent: str, knowledge_results: List[Dict], 
                               conversation_context: Optional[List[Dict]] = None) -> str:
        """Generate AI response using knowledge base and conversation context"""
        try:
            # Build context for AI generation
            context = self._build_context(message, intent, knowledge_results, conversation_context)
            
            # Create system prompt for knowledge-aware response
            system_prompt = """You are an intelligent customer support assistant for Echo-CRM, an AI-powered customer relationship management platform. Your goal is to provide helpful, accurate, and detailed responses to user questions using the provided knowledge base information.

Guidelines:
1. Use the provided knowledge base articles to answer questions accurately
2. Be conversational, friendly, and professional
3. Provide specific details and step-by-step instructions when appropriate
4. If you don't have enough information, be honest about limitations
5. Always try to be helpful and suggest next steps
6. Use formatting like bullet points and numbered lists for clarity
7. Keep responses comprehensive but not overwhelming (aim for 150-400 words)
8. Acknowledge the user's specific question and address it directly

Context Information:
"""
            
            # Add knowledge base information to context
            if knowledge_results:
                system_prompt += "\nRelevant Knowledge Base Articles:\n"
                for i, article in enumerate(knowledge_results[:3], 1):
                    system_prompt += f"\n--- Article {i}: {article['title']} ---\n"
                    system_prompt += f"Summary: {article['summary']}\n"
                    # Include key content sections, but limit length
                    content_snippet = article['content'][:1000] + "..." if len(article['content']) > 1000 else article['content']
                    system_prompt += f"Content: {content_snippet}\n"
            
            # Add conversation context if available
            if conversation_context:
                system_prompt += "\nConversation History:\n"
                for ctx in conversation_context[-3:]:  # Last 3 messages for context
                    system_prompt += f"{ctx.get('sender', 'user')}: {ctx.get('message', '')}\n"
            
            # Generate response using Ollama if available, otherwise use fallback
            if self.ollama_client:
                user_prompt = f"User Question: {message}\n\nPlease provide a helpful and detailed response based on the knowledge base information provided."
                
                full_prompt = f"{system_prompt}\n\n{user_prompt}"
                
                response = await self.ollama_client.generate_text(
                    prompt=full_prompt,
                    model='llama3.1:8b',
                    temperature=0.3,  # Lower temperature for more focused responses
                    max_tokens=500
                )
            else:
                # If Ollama is not available, generate response from knowledge base directly
                response = self._generate_knowledge_based_response(message, intent, knowledge_results)
            
            # Clean up response
            response = self._clean_response(response)
            
            return response
            
        except Exception as e:
            logger.error(f"Error generating AI response: {e}")
            return self._get_fallback_response(intent)
    
    def _generate_response_sync(self, message: str, intent: str, knowledge_results: List[Dict], 
                              conversation_context: Optional[List[Dict]] = None) -> str:
        """Generate AI response using knowledge base and conversation context (synchronous version)"""
        try:
            # If Ollama is available, try to use it synchronously
            if self.ollama_client:
                # Build context for AI generation
                system_prompt = """You are an intelligent customer support assistant for Echo-CRM, an AI-powered customer relationship management platform. Your goal is to provide helpful, accurate, and detailed responses to user questions using the provided knowledge base information.

Guidelines:
1. Use the provided knowledge base articles to answer questions accurately
2. Be conversational, friendly, and professional
3. Provide specific details and step-by-step instructions when appropriate
4. If you don't have enough information, be honest about limitations
5. Always try to be helpful and suggest next steps
6. Use formatting like bullet points and numbered lists for clarity
7. Keep responses comprehensive but not overwhelming (aim for 150-400 words)
8. Acknowledge the user's specific question and address it directly

Context Information:
"""
                
                # Add knowledge base information to context
                if knowledge_results:
                    system_prompt += "\nRelevant Knowledge Base Articles:\n"
                    for i, article in enumerate(knowledge_results[:3], 1):
                        system_prompt += f"\n--- Article {i}: {article['title']} ---\n"
                        system_prompt += f"Summary: {article['summary']}\n"
                        # Include key content sections, but limit length
                        content_snippet = article['content'][:1000] + "..." if len(article['content']) > 1000 else article['content']
                        system_prompt += f"Content: {content_snippet}\n"
                
                # Add conversation context if available
                if conversation_context:
                    system_prompt += "\nConversation History:\n"
                    for ctx in conversation_context[-3:]:  # Last 3 messages for context
                        system_prompt += f"{ctx.get('sender', 'user')}: {ctx.get('message', '')}\n"
                
                user_prompt = f"User Question: {message}\n\nPlease provide a helpful and detailed response based on the knowledge base information provided."
                full_prompt = f"{system_prompt}\n\n{user_prompt}"
                
                # Use run_async to call Ollama synchronously
                try:
                    from app.utils import run_async
                    response = run_async(self.ollama_client.generate_text(
                        prompt=full_prompt,
                        model='llama3.1:8b',
                        temperature=0.3,
                        max_tokens=500
                    ))
                    response = self._clean_response(response)
                    return response
                except Exception as e:
                    logger.warning(f"Ollama generation failed, falling back to knowledge base: {e}")
            
            # Fallback to knowledge-based response generation
            response = self._generate_knowledge_based_response(message, intent, knowledge_results)
            return response
            
        except Exception as e:
            logger.error(f"Error generating AI response: {e}")
            return self._get_fallback_response(intent)
    
    def _build_context(self, message: str, intent: str, knowledge_results: List[Dict], 
                      conversation_context: Optional[List[Dict]]) -> Dict[str, Any]:
        """Build comprehensive context for response generation"""
        return {
            'user_message': message,
            'intent': intent,
            'knowledge_articles_count': len(knowledge_results),
            'has_conversation_history': bool(conversation_context),
            'relevant_categories': list(set(article.get('category', '') for article in knowledge_results))
        }
    
    def _calculate_confidence_score(self, knowledge_results: List[Dict]) -> float:
        """Calculate confidence score based on knowledge base matches"""
        if not knowledge_results:
            return 0.1
        
        # Base confidence on number and quality of results
        base_score = min(0.6, len(knowledge_results) * 0.15)
        
        # Boost based on relevance scores
        avg_relevance = sum(result.get('relevance_score', 0) for result in knowledge_results) / len(knowledge_results)
        relevance_boost = min(0.4, avg_relevance * 0.1)
        
        return min(1.0, base_score + relevance_boost)
    
    def _clean_response(self, response: str) -> str:
        """Clean up AI-generated response"""
        # Remove common AI artifacts
        response = response.strip()
        
        # Remove common prefixes that might be generated
        prefixes_to_remove = [
            "Based on the knowledge base,",
            "According to the documentation,",
            "Here's what I found:",
            "Assistant:"
        ]
        
        for prefix in prefixes_to_remove:
            if response.startswith(prefix):
                response = response[len(prefix):].strip()
        
        return response
    
    def _get_fallback_response(self, intent: str) -> str:
        """Get fallback response when AI generation fails"""
        fallback_responses = {
            'platform_info': "Echo-CRM is an AI-powered customer relationship management platform that helps businesses manage customer interactions more effectively. I'd be happy to provide more specific information - what particular aspect would you like to know about?",
            
            'setup_help': "I can help you get started with Echo-CRM! The basic setup involves creating your account, configuring your first AI agent, and connecting your communication channels. Would you like me to walk you through any specific part of the setup process?",
            
            'pricing': "Echo-CRM offers several pricing plans to fit different business needs, starting with our Starter plan at $29/month. We also have Professional ($99/month) and Enterprise ($299/month) options. Would you like me to explain the features included in each plan?",
            
            'technical_support': "I'm here to help with technical issues! Could you provide more details about the specific problem you're experiencing? This will help me give you the most accurate troubleshooting steps.",
            
            'privacy_security': "Data privacy and security are top priorities at Echo-CRM. We maintain compliance with GDPR, CCPA, and other major data protection regulations. What specific aspect of our privacy or security practices would you like to know about?",
            
            'general': "I'm here to help you with any questions about Echo-CRM! I can provide information about our features, help with setup and configuration, explain pricing, or assist with technical support. What would you like to know?"
        }
        
        return fallback_responses.get(intent, fallback_responses['general'])
    
    def _generate_knowledge_based_response(self, message: str, intent: str, knowledge_results: List[Dict]) -> str:
        """Generate response directly from knowledge base when Ollama is not available"""
        if not knowledge_results:
            return self._get_fallback_response(intent)
        
        # Use the most relevant article
        best_article = knowledge_results[0]
        
        # Create a response based on the article content
        if intent == 'pricing' and 'pricing' in best_article['title'].lower():
            # Extract pricing information
            content = best_article['content']
            if 'Starter Plan' in content:
                return """Echo-CRM offers flexible pricing plans:

**Starter Plan - $29/month**: Perfect for small businesses with up to 100 customer interactions/month, 1 AI agent, and basic analytics.

**Professional Plan - $99/month**: Our most popular plan for growing businesses with up to 1,000 interactions/month, 5 AI agents, and advanced analytics.

**Enterprise Plan - $299/month**: For large organizations with unlimited interactions, unlimited AI agents, and 24/7 support.

We also offer a 14-day free trial on all plans. Would you like more details about any specific plan?"""
        
        elif intent == 'platform_info' and 'echo-crm' in best_article['title'].lower():
            return """Echo-CRM is an advanced AI-powered customer relationship management platform that revolutionizes how businesses handle customer interactions.

**Key Features:**
• AI-powered call center with intelligent routing
• Real-time conversation analysis and sentiment detection
• Multi-agent AI system for complex query resolution
• Comprehensive customer data management
• Advanced analytics and reporting dashboard

**Benefits:**
• 24/7 customer support availability
• Faster response times (average 30 seconds)
• 95% query resolution rate
• Improved customer satisfaction scores
• Reduced operational costs by up to 40%

Would you like to know more about any specific feature?"""
        
        elif intent == 'setup_help':
            return """Getting started with Echo-CRM is straightforward! Here's the basic process:

**Quick Setup Steps:**
1. **Access Configuration**: Navigate to 'AI Agents' in your dashboard
2. **Create Agent**: Click 'Create New Agent' and choose a template
3. **Basic Settings**: Set name, language, and personality tone
4. **Knowledge Assignment**: Select relevant knowledge base categories
5. **Testing**: Use the built-in interface to test responses

**Best Practices:**
• Start with a narrow focus area
• Monitor performance regularly
• Update knowledge base frequently

Would you like detailed guidance on any specific step?"""
        
        elif intent == 'technical_support':
            return """I can help you troubleshoot technical issues! Here are some common solutions:

**API Connection Issues:**
• Verify API credentials are correct
• Check firewall settings and whitelist our IP ranges
• Test with our health check endpoint: /api/health

**Integration Problems:**
• Check data mapping configuration
• Review sync frequency settings
• Use manual sync option to test connection

**Authentication Issues:**
• Implement automatic token refresh logic
• Monitor token expiry times
• Contact support for extended token validity

Could you provide more details about the specific issue you're experiencing?"""
        
        else:
            # Use the article summary and a portion of content
            summary = best_article.get('summary', '')
            content_snippet = best_article['content'][:300] + "..." if len(best_article['content']) > 300 else best_article['content']
            
            return f"{summary}\n\n{content_snippet}\n\nWould you like more detailed information about this topic?"
    
    async def get_suggested_questions(self, intent: Optional[str] = None) -> List[str]:
        """Get suggested questions for users"""
        suggestions = {
            'platform_info': [
                "What is Echo-CRM and how does it work?",
                "What are the main features of Echo-CRM?",
                "How does AI improve customer service in Echo-CRM?"
            ],
            'setup_help': [
                "How do I set up my first AI agent?",
                "What do I need to get started with Echo-CRM?",
                "How do I configure my dashboard?"
            ],
            'pricing': [
                "What are the different pricing plans?",
                "Is there a free trial available?",
                "What payment methods do you accept?"
            ],
            'technical_support': [
                "How do I troubleshoot integration issues?",
                "What should I do if my AI agent isn't responding?",
                "How do I fix API connection problems?"
            ]
        }
        
        if intent and intent in suggestions:
            return suggestions[intent]
        
        # Return general suggestions
        return [
            "What is Echo-CRM and how does it work?",
            "How do I set up my first AI agent?",
            "What are the pricing plans available?",
            "How do I troubleshoot common issues?",
            "What security measures does Echo-CRM have?",
            "How can I get started with the dashboard?"
        ]
    
    def get_knowledge_base_stats(self) -> Dict[str, Any]:
        """Get knowledge base statistics"""
        try:
            total_articles = KnowledgeArticle.query.filter_by(status=KnowledgeStatus.PUBLISHED).count()
            featured_articles = KnowledgeArticle.query.filter_by(
                status=KnowledgeStatus.PUBLISHED, 
                is_featured=True
            ).count()
            
            # Count by category
            category_counts = {}
            for category in KnowledgeCategory:
                count = KnowledgeArticle.query.filter_by(
                    category=category,
                    status=KnowledgeStatus.PUBLISHED
                ).count()
                category_counts[category.value] = count
            
            return {
                'total_articles': total_articles,
                'featured_articles': featured_articles,
                'categories': category_counts,
                'last_updated': datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting knowledge base stats: {e}")
            return {
                'total_articles': 0,
                'featured_articles': 0,
                'categories': {},
                'last_updated': datetime.now(timezone.utc).isoformat(),
                'error': str(e)
            }

# Create singleton instance
_ai_chat_service = None

def get_ai_chat_service() -> AIChatService:
    """Get singleton AI chat service instance"""
    global _ai_chat_service
    if _ai_chat_service is None:
        _ai_chat_service = AIChatService()
    return _ai_chat_service
