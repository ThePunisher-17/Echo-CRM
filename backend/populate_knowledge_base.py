#!/usr/bin/env python3
"""
Knowledge Base Population Script for Echo-CRM
Populates comprehensive knowledge base data for AI chatbot
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import create_app
from app.models.knowledge_base import KnowledgeArticle, KnowledgeCategory, KnowledgeStatus
from app.models import db

# Comprehensive Knowledge Base Data
KNOWLEDGE_BASE_DATA = [
    # FAQ Articles
    {
        "title": "What is Echo-CRM and how does it work?",
        "content": """Echo-CRM is an advanced AI-powered customer relationship management platform designed to revolutionize how businesses handle customer interactions. Here's how it works:

**Core Features:**
• AI-powered call center with intelligent routing
• Real-time conversation analysis and sentiment detection
• Multi-agent AI system for complex query resolution
• Comprehensive customer data management
• Advanced analytics and reporting dashboard

**How it works:**
1. **Customer Contact**: Customers can reach out via phone, web chat, or email
2. **AI Assessment**: Our AI analyzes the inquiry and determines the best response strategy
3. **Intelligent Routing**: Queries are routed to the most suitable AI agent or human representative
4. **Real-time Processing**: Conversations are processed in real-time with sentiment analysis
5. **Knowledge Integration**: AI agents access our comprehensive knowledge base for accurate responses
6. **Analytics**: All interactions are analyzed for insights and continuous improvement

**Benefits:**
• 24/7 customer support availability
• Faster response times (average 30 seconds)
• 95% query resolution rate
• Improved customer satisfaction scores
• Reduced operational costs by up to 40%""",
        "summary": "Overview of Echo-CRM platform, its AI-powered features, and how it transforms customer service operations.",
        "category": KnowledgeCategory.FAQ,
        "subcategory": "Platform Overview",
        "tags": ["echo-crm", "ai", "customer-service", "platform", "features"],
        "keywords": "Echo-CRM, AI customer service, CRM platform, automated support",
        "author": "Product Team",
        "status": KnowledgeStatus.PUBLISHED,
        "is_featured": True
    },
    {
        "title": "How to set up your first AI agent?",
        "content": """Setting up your first AI agent in Echo-CRM is straightforward. Follow these steps:

**Step 1: Access Agent Configuration**
• Navigate to the 'AI Agents' section in your dashboard
• Click 'Create New Agent' button
• Choose from pre-built templates or start from scratch

**Step 2: Basic Configuration**
• **Agent Name**: Choose a descriptive name (e.g., "Customer Support Bot")
• **Description**: Brief description of the agent's purpose
• **Language**: Select primary language (English, Spanish, French, etc.)
• **Personality**: Choose tone (Professional, Friendly, Technical)

**Step 3: Knowledge Assignment**
• Select relevant knowledge base categories
• Assign specific documents or FAQs
• Set confidence thresholds for responses

**Step 4: Response Configuration**
• Set maximum response length (recommended: 150-300 words)
• Configure escalation triggers
• Define fallback responses for unknown queries

**Step 5: Testing and Deployment**
• Use the built-in testing interface
• Run sample conversations
• Adjust settings based on test results
• Deploy to production when satisfied

**Best Practices:**
• Start with a narrow focus area
• Monitor performance regularly
• Update knowledge base frequently
• Train with real customer interactions""",
        "summary": "Step-by-step guide to creating and configuring your first AI agent in Echo-CRM.",
        "category": KnowledgeCategory.SOP,
        "subcategory": "Agent Setup",
        "tags": ["ai-agent", "setup", "configuration", "getting-started"],
        "keywords": "AI agent setup, create bot, agent configuration, first time setup",
        "author": "Technical Team",
        "status": KnowledgeStatus.PUBLISHED
    },
    {
        "title": "Understanding customer sentiment analysis",
        "content": """Echo-CRM's sentiment analysis feature helps you understand customer emotions and satisfaction levels in real-time.

**What is Sentiment Analysis?**
Sentiment analysis uses natural language processing to determine the emotional tone behind customer communications. Our AI analyzes text, voice tone, and contextual cues to classify sentiment.

**Sentiment Classifications:**
• **Positive** (😊): Happy, satisfied, appreciative customers
• **Neutral** (😐): Factual inquiries, routine transactions
• **Negative** (😞): Complaints, frustrations, problems
• **Mixed** (🤔): Complex emotions, both positive and negative elements

**How We Analyze Sentiment:**
1. **Text Analysis**: Keywords, phrases, and language patterns
2. **Contextual Understanding**: Previous interactions and customer history
3. **Tone Detection**: Voice analysis for phone calls
4. **Behavioral Patterns**: Response times and interaction frequency

**Key Metrics:**
• Overall satisfaction score (1-10 scale)
• Sentiment trend over time
• Issue resolution correlation
• Agent performance impact

**Using Sentiment Data:**
• **Proactive Support**: Identify at-risk customers early
• **Agent Training**: Highlight areas for improvement
• **Product Development**: Understand common pain points
• **Customer Retention**: Focus on negative sentiment cases

**Alert Thresholds:**
• Negative sentiment score < 3: Immediate escalation
• Declining trend over 3 interactions: Manager notification
• Multiple negative interactions: Retention specialist assignment""",
        "summary": "Comprehensive guide to understanding and utilizing Echo-CRM's sentiment analysis capabilities.",
        "category": KnowledgeCategory.PRODUCT_INFO,
        "subcategory": "Analytics Features",
        "tags": ["sentiment-analysis", "customer-emotions", "analytics", "satisfaction"],
        "keywords": "sentiment analysis, customer emotions, satisfaction tracking, AI analysis",
        "author": "Data Science Team",
        "status": KnowledgeStatus.PUBLISHED
    },
    {
        "title": "Troubleshooting common integration issues",
        "content": """Common integration issues and their solutions for Echo-CRM platform:

**1. API Connection Failures**
**Problem**: Unable to connect to Echo-CRM API
**Symptoms**: Timeout errors, authentication failures
**Solutions**:
• Verify API credentials are correct
• Check firewall settings and whitelist our IP ranges
• Ensure SSL certificates are up to date
• Test with our API health check endpoint: /api/health

**2. Webhook Delivery Issues**
**Problem**: Webhooks not being received
**Symptoms**: Missing event notifications, delayed updates
**Solutions**:
• Verify webhook URL is publicly accessible
• Check endpoint returns 200 status for OPTIONS requests
• Ensure proper JSON content-type headers
• Review webhook logs in dashboard settings

**3. Data Synchronization Problems**
**Problem**: Customer data not syncing properly
**Symptoms**: Outdated information, missing records
**Solutions**:
• Check data mapping configuration
• Verify field types match between systems
• Review sync frequency settings
• Use manual sync option to test connection

**4. Authentication Token Expiry**
**Problem**: Sudden authentication failures
**Symptoms**: 401 Unauthorized errors
**Solutions**:
• Implement automatic token refresh logic
• Monitor token expiry times
• Use refresh tokens where available
• Contact support for extended token validity

**5. Rate Limiting Issues**
**Problem**: API requests being rejected
**Symptoms**: 429 Too Many Requests errors
**Solutions**:
• Implement exponential backoff strategy
• Review and optimize request frequency
• Consider upgrading to higher tier plan
• Use batch operations where possible

**Need Help?**
Contact our technical support team at support@echo-crm.com with:
• Error logs and timestamps
• Integration platform details
• Steps to reproduce the issue""",
        "summary": "Troubleshooting guide for common Echo-CRM integration issues with step-by-step solutions.",
        "category": KnowledgeCategory.TROUBLESHOOTING,
        "subcategory": "Integration Support",
        "tags": ["integration", "troubleshooting", "api", "webhooks", "sync"],
        "keywords": "integration issues, API problems, webhook troubleshooting, sync errors",
        "author": "Technical Support Team",
        "status": KnowledgeStatus.PUBLISHED
    },
    {
        "title": "Data privacy and security policies",
        "content": """Echo-CRM is committed to maintaining the highest standards of data privacy and security.

**Data Protection Framework:**
• **GDPR Compliance**: Full compliance with European data protection regulations
• **CCPA Compliance**: California Consumer Privacy Act adherence
• **SOC 2 Type II**: Annual security audits and certifications
• **ISO 27001**: International security management standards

**Data Encryption:**
• **At Rest**: AES-256 encryption for all stored data
• **In Transit**: TLS 1.3 for all data transmissions
• **Database**: Encrypted database connections and storage
• **Backups**: Encrypted backup storage with geographic distribution

**Access Controls:**
• **Multi-Factor Authentication**: Required for all admin accounts
• **Role-Based Access**: Granular permissions based on user roles
• **Regular Audits**: Quarterly access reviews and cleanup
• **Session Management**: Automatic session timeouts and security

**Data Processing:**
• **Purpose Limitation**: Data used only for specified business purposes
• **Data Minimization**: Collection of only necessary information
• **Retention Policies**: Automatic data purging based on legal requirements
• **Right to Erasure**: Customer data deletion upon request

**Customer Rights:**
• **Data Portability**: Export your data in standard formats
• **Access Requests**: View all data we store about you
• **Correction Rights**: Update or correct personal information
• **Deletion Requests**: Complete data removal within 30 days

**Security Measures:**
• **Network Security**: Firewall protection and intrusion detection
• **Vulnerability Management**: Regular security scans and patches
• **Incident Response**: 24/7 security monitoring and response team
• **Employee Training**: Regular security awareness programs

**Data Breach Protocol:**
1. **Detection**: Automated monitoring and alerting systems
2. **Assessment**: Impact evaluation within 1 hour
3. **Notification**: Customer notification within 72 hours
4. **Remediation**: Immediate containment and resolution
5. **Follow-up**: Detailed incident report and prevention measures

**Contact Information:**
• Data Protection Officer: dpo@echo-crm.com
• Security Team: security@echo-crm.com
• Privacy Inquiries: privacy@echo-crm.com""",
        "summary": "Comprehensive overview of Echo-CRM's data privacy and security policies, compliance standards, and customer rights.",
        "category": KnowledgeCategory.POLICY,
        "subcategory": "Data Protection",
        "tags": ["privacy", "security", "gdpr", "compliance", "data-protection"],
        "keywords": "data privacy, security policy, GDPR, compliance, encryption",
        "author": "Legal & Compliance Team",
        "status": KnowledgeStatus.PUBLISHED,
        "is_featured": True
    },
    {
        "title": "Pricing plans and billing information",
        "content": """Echo-CRM offers flexible pricing plans to suit businesses of all sizes:

**Starter Plan - $29/month**
Perfect for small businesses and startups
• Up to 100 customer interactions/month
• 1 AI agent
• Basic analytics dashboard
• Email support
• Standard integrations (5 platforms)
• 1GB data storage

**Professional Plan - $99/month** ⭐ Most Popular
Ideal for growing businesses
• Up to 1,000 customer interactions/month
• 5 AI agents
• Advanced analytics and reporting
• Priority email & chat support
• All integrations (50+ platforms)
• 10GB data storage
• Custom branding
• API access

**Enterprise Plan - $299/month**
For large organizations with complex needs
• Unlimited customer interactions
• Unlimited AI agents
• Real-time analytics and custom dashboards
• 24/7 phone and email support
• Custom integrations and development
• 100GB data storage
• Advanced security features
• Dedicated account manager
• SLA guarantees

**Enterprise Plus - Custom Pricing**
For enterprise customers with specific requirements
• All Enterprise features
• On-premises deployment options
• Custom AI model training
• White-label solutions
• Multi-region deployment
• Custom data retention policies
• Compliance certifications (HIPAA, PCI-DSS)

**Billing Information:**
• **Payment Methods**: Credit card, wire transfer, ACH
• **Billing Cycle**: Monthly or annual (20% discount for annual)
• **Invoicing**: Automatic billing on the same date each month
• **Taxes**: Applied based on customer location
• **Refund Policy**: 30-day money-back guarantee

**Usage-Based Add-ons:**
• Additional interactions: $0.10 per interaction above plan limit
• Extra AI agents: $10/month per additional agent
• Premium integrations: $15/month per integration
• Additional storage: $5/month per GB
• Advanced training: $50/hour consulting

**Free Trial:**
• 14-day free trial on all plans
• No credit card required for trial signup
• Full access to all features during trial
• Easy upgrade or cancellation

**Payment Terms:**
• Monthly plans: Pay-as-you-go
• Annual plans: Paid upfront with discount
• Enterprise: Net 30 payment terms available
• Overages: Billed on next invoice

**Need Help Choosing?**
Contact our sales team at sales@echo-crm.com or schedule a demo to find the right plan for your business.""",
        "summary": "Detailed pricing information for all Echo-CRM plans, including features, billing terms, and add-on services.",
        "category": KnowledgeCategory.FAQ,
        "subcategory": "Pricing & Billing",
        "tags": ["pricing", "billing", "plans", "payment", "subscription"],
        "keywords": "pricing plans, billing, subscription, costs, payment methods",
        "author": "Sales Team",
        "status": KnowledgeStatus.PUBLISHED,
        "is_featured": True
    },
    {
        "title": "Getting started with Echo-CRM dashboard",
        "content": """Welcome to Echo-CRM! This guide will help you navigate and utilize your dashboard effectively.

**Dashboard Overview:**
The Echo-CRM dashboard is your central command center for managing customer interactions, monitoring AI agents, and analyzing performance.

**Main Navigation Sections:**

**1. Dashboard (Home)**
• Real-time metrics and KPIs
• Recent conversation highlights
• Agent performance summary
• Quick action buttons

**2. Conversations**
• Active customer interactions
• Conversation history and search
• Real-time chat monitoring
• Escalation management

**3. AI Chat**
• Interactive AI chatbot testing
• Multi-agent conversation simulator
• Knowledge base integration testing
• Response quality evaluation

**4. AI Agents**
• Agent configuration and management
• Performance monitoring
• Training data management
• A/B testing capabilities

**5. Customers**
• Customer profile management
• Interaction history
• Segmentation and tagging
• Contact information updates

**6. Support Tickets**
• Ticket creation and management
• Priority assignment
• Resolution tracking
• Team collaboration

**7. Knowledge Base**
• Article creation and editing
• Content organization
• Search and categorization
• Usage analytics

**8. Analytics**
• Performance metrics and trends
• Customer satisfaction reports
• Agent efficiency analysis
• Business intelligence insights

**9. Admin Panel**
• User management
• System configuration
• Integration settings
• Security controls

**Getting Started Checklist:**
□ Complete account setup and team invitation
□ Configure your first AI agent
□ Import customer data or create sample customers
□ Set up integrations with existing tools
□ Customize dashboard widgets and preferences
□ Configure notification and alert settings
□ Review analytics and reporting options
□ Train your team on key features

**Key Metrics to Monitor:**
• **Response Time**: Average time to first response
• **Resolution Rate**: Percentage of issues resolved
• **Customer Satisfaction**: Average CSAT scores
• **Agent Utilization**: Efficiency of AI and human agents
• **Escalation Rate**: Percentage of conversations requiring human intervention

**Customization Options:**
• Rearrange dashboard widgets
• Set custom date ranges for reports
• Create personalized alert rules
• Configure role-based permissions
• Brand customization for customer-facing elements

**Tips for Success:**
• Start with basic features and gradually explore advanced options
• Regularly review analytics to identify improvement opportunities
• Keep your knowledge base updated with new information
• Train your team on best practices for AI agent management
• Use the testing features to optimize AI responses before deployment""",
        "summary": "Comprehensive guide to navigating and utilizing the Echo-CRM dashboard for new users.",
        "category": KnowledgeCategory.TRAINING,
        "subcategory": "User Onboarding",
        "tags": ["dashboard", "getting-started", "navigation", "onboarding", "features"],
        "keywords": "dashboard guide, getting started, navigation, Echo-CRM tutorial",
        "author": "User Experience Team",
        "status": KnowledgeStatus.PUBLISHED,
        "is_featured": True
    },
    {
        "title": "Advanced AI agent configuration",
        "content": """Maximize your AI agent's effectiveness with advanced configuration options:

**Advanced Personality Settings:**

**Tone Customization:**
• **Professional**: Formal, business-appropriate language
• **Friendly**: Warm, approachable, conversational
• **Technical**: Precise, detailed, expert-level responses
• **Empathetic**: Understanding, supportive, caring
• **Custom**: Define your own personality traits

**Response Strategies:**
• **Concise**: Brief, to-the-point answers
• **Detailed**: Comprehensive, thorough explanations
• **Structured**: Organized with bullet points and steps
• **Conversational**: Natural, flowing dialogue style

**Knowledge Integration:**

**Semantic Search Configuration:**
• Similarity threshold settings (0.1-1.0)
• Context window size for relevant information
• Multi-document synthesis capabilities
• Real-time knowledge base updates

**Confidence Scoring:**
• High confidence (>80%): Direct answers
• Medium confidence (50-80%): Qualified responses with sources
• Low confidence (<50%): Escalation or "I don't know" responses

**Advanced Routing Rules:**

**Intent Recognition:**
• Customer service inquiries
• Technical support requests
• Sales and product questions
• Billing and account issues
• General information requests

**Escalation Triggers:**
• Negative sentiment detection
• Complex multi-part questions
• Repetitive failed interactions
• Specific keyword mentions
• Customer request for human agent

**Contextual Awareness:**

**Conversation Memory:**
• Short-term memory: Current conversation context
• Long-term memory: Customer history and preferences
• Cross-session continuity: Remember previous interactions
• Personalization: Adapt responses based on customer profile

**Integration Capabilities:**

**CRM Integration:**
• Real-time customer data access
• Automatic record updates
• Lead qualification and scoring
• Sales opportunity identification

**External API Connections:**
• Live inventory checks
• Order status updates
• Account balance inquiries
• Appointment scheduling

**Performance Optimization:**

**A/B Testing Framework:**
• Response variation testing
• Personality setting comparisons
• Knowledge base effectiveness
• User satisfaction metrics

**Continuous Learning:**
• Feedback incorporation
• Response quality improvement
• Knowledge gap identification
• Performance trend analysis

**Quality Assurance:**

**Response Monitoring:**
• Real-time conversation oversight
• Quality scoring algorithms
• Customer feedback integration
• Error detection and correction

**Training Data Management:**
• Custom training dataset creation
• Domain-specific knowledge addition
• Response template library
• Best practice examples

**Security and Compliance:**
• PII detection and handling
• Compliance rule enforcement
• Audit trail maintenance
• Access control integration""",
        "summary": "Advanced configuration guide for optimizing AI agent performance with sophisticated settings and features.",
        "category": KnowledgeCategory.TRAINING,
        "subcategory": "Advanced Configuration",
        "tags": ["ai-agent", "advanced", "configuration", "optimization", "performance"],
        "keywords": "advanced AI configuration, agent optimization, performance tuning",
        "author": "AI Engineering Team",
        "status": KnowledgeStatus.PUBLISHED
    },
    {
        "title": "Customer data management best practices",
        "content": """Effective customer data management is crucial for providing excellent service and maintaining compliance.

**Data Collection Strategies:**

**Contact Information:**
• **Primary Data**: Name, email, phone number
• **Verification**: Email and phone verification processes
• **Updates**: Regular data freshness checks
• **Preferences**: Communication channel preferences

**Interaction History:**
• **Conversation Logs**: Complete interaction records
• **Sentiment Tracking**: Customer satisfaction over time
• **Issue Resolution**: Problem types and solutions
• **Agent Notes**: Contextual information and insights

**Customer Segmentation:**

**Behavioral Segments:**
• **High Value**: Frequent purchasers, large orders
• **At Risk**: Declining engagement, negative sentiment
• **New Customers**: Recent acquisitions, onboarding needed
• **Advocates**: High satisfaction, referral potential

**Demographic Segments:**
• Company size and industry
• Geographic location
• Job titles and decision-making roles
• Technology adoption levels

**Data Quality Management:**

**Data Validation:**
• Real-time validation during data entry
• Regular data quality audits
• Duplicate detection and merging
• Standardized data formats

**Enrichment Services:**
• Social media profile matching
• Company information updates
• Contact verification services
• Industry classification

**Privacy Compliance:**

**Consent Management:**
• Clear opt-in processes
• Granular permission settings
• Easy opt-out mechanisms
• Consent renewal procedures

**Data Minimization:**
• Collect only necessary information
• Regular data purging schedules
• Purpose-specific data collection
• Retention policy enforcement

**Access Controls:**

**Role-Based Permissions:**
• **Administrators**: Full data access and management
• **Agents**: Customer interaction data only
• **Managers**: Team performance and aggregated data
• **Analysts**: Anonymized data for reporting

**Audit Logging:**
• User access tracking
• Data modification history
• Export and download logs
• System administration activities

**Data Integration:**

**CRM Synchronization:**
• Real-time bidirectional sync
• Field mapping configuration
• Conflict resolution rules
• Error handling and reporting

**Third-Party Integrations:**
• Marketing automation platforms
• Email service providers
• Analytics and reporting tools
• Communication platforms

**Backup and Recovery:**

**Data Protection:**
• Automated daily backups
• Geographic redundancy
• Point-in-time recovery
• Disaster recovery procedures

**Business Continuity:**
• Service level agreements
• Recovery time objectives
• Data availability guarantees
• Emergency contact procedures

**Analytics and Insights:**

**Customer Intelligence:**
• Behavioral pattern analysis
• Predictive analytics
• Churn risk identification
• Lifetime value calculations

**Performance Metrics:**
• Data accuracy rates
• Completeness scores
• Update frequency
• Usage analytics""",
        "summary": "Best practices for managing customer data effectively while maintaining quality, compliance, and security.",
        "category": KnowledgeCategory.PROCEDURE,
        "subcategory": "Data Management",
        "tags": ["customer-data", "data-management", "privacy", "compliance", "best-practices"],
        "keywords": "customer data management, data quality, privacy compliance, CRM data",
        "author": "Data Management Team",
        "status": KnowledgeStatus.PUBLISHED
    },
    {
        "title": "Multi-channel customer communication strategies",
        "content": """Deliver consistent, high-quality customer experiences across all communication channels.

**Channel Overview:**

**Primary Channels:**
• **Phone**: Traditional voice calls, VoIP systems
• **Email**: Automated and manual email responses
• **Live Chat**: Real-time web-based messaging
• **Social Media**: Twitter, Facebook, LinkedIn interactions
• **SMS/Text**: Short message support and notifications

**Emerging Channels:**
• **Video Chat**: Face-to-face remote support
• **Mobile Apps**: In-app messaging and support
• **Chatbots**: AI-powered automated interactions
• **Community Forums**: Self-service and peer support

**Channel-Specific Strategies:**

**Phone Support:**
• Average handle time optimization
• First call resolution focus
• Professional greeting scripts
• Warm transfer procedures
• Call quality monitoring

**Email Communication:**
• Response time commitments (within 24 hours)
• Professional email templates
• Auto-acknowledgment messages
• Escalation workflows
• Email signature standards

**Live Chat:**
• Proactive chat invitations
• Real-time typing indicators
• File sharing capabilities
• Session transcripts
• Queue management

**Social Media:**
• Public response guidelines
• Private message handling
• Brand voice consistency
• Crisis communication protocols
• Social listening integration

**Omnichannel Integration:**

**Unified Customer Profiles:**
• Cross-channel conversation history
• Customer preferences and context
• Interaction timeline visualization
• Agent handoff procedures
• Consistent data across platforms

**Routing Intelligence:**
• Channel preference detection
• Complexity-based routing
• Agent skill matching
• Load balancing
• Overflow management

**Response Time Standards:**

**Channel Priority Matrix:**
• **Critical**: Phone calls - immediate response
• **High**: Live chat - within 2 minutes
• **Medium**: Email - within 4 hours
• **Standard**: Social media - within 8 hours
• **Low**: Community forums - within 24 hours

**Quality Assurance:**

**Consistency Metrics:**
• Brand voice alignment
• Message accuracy
• Response completeness
• Professional tone
• Solution effectiveness

**Customer Experience Metrics:**
• Net Promoter Score (NPS)
• Customer Satisfaction (CSAT)
• Customer Effort Score (CES)
• First Contact Resolution (FCR)
• Average Response Time (ART)

**Technology Integration:**

**Unified Communications:**
• Single dashboard for all channels
• Cross-channel message threading
• Unified contact management
• Integrated analytics
• Shared knowledge base access

**Automation Capabilities:**
• Smart routing algorithms
• Automated acknowledgments
• Canned response suggestions
• Sentiment-based escalation
• Workflow automation

**Training and Development:**

**Channel-Specific Training:**
• Phone etiquette and techniques
• Email writing best practices
• Chat conversation management
• Social media guidelines
• Video communication skills

**Soft Skills Development:**
• Active listening techniques
• Empathy and emotional intelligence
• Problem-solving methodologies
• De-escalation strategies
• Cultural sensitivity training

**Performance Optimization:**

**Continuous Improvement:**
• Regular channel performance review
• Customer feedback integration
• Agent performance coaching
• Process refinement
• Technology upgrades

**Innovation Adoption:**
• New channel evaluation
• Pilot program implementation
• ROI assessment
• Change management
• Staff adaptation support""",
        "summary": "Comprehensive strategy for managing customer communications across multiple channels while maintaining consistency and quality.",
        "category": KnowledgeCategory.PROCEDURE,
        "subcategory": "Communication Management",
        "tags": ["multi-channel", "communication", "customer-experience", "omnichannel", "strategy"],
        "keywords": "multi-channel communication, omnichannel strategy, customer experience, communication channels",
        "author": "Customer Experience Team",
        "status": KnowledgeStatus.PUBLISHED
    }
]

def populate_knowledge_base():
    """Populate the database with comprehensive knowledge base data"""
    
    app = create_app()
    
    with app.app_context():
        print("🧠 Populating comprehensive knowledge base...")
        
        # Create database tables if they don't exist
        db.create_all()
        print("📋 Ensured database tables exist")
        
        # Clear existing knowledge base data
        try:
            KnowledgeArticle.query.delete()
            db.session.commit()
            print("🗑️ Cleared existing knowledge base data")
        except Exception as e:
            print(f"ℹ️ No existing knowledge base data to clear: {e}")
            db.session.rollback()
        
        # Add new comprehensive articles
        articles_created = 0
        
        for article_data in KNOWLEDGE_BASE_DATA:
            try:
                article = KnowledgeArticle(
                    title=article_data["title"],
                    content=article_data["content"],
                    summary=article_data["summary"],
                    category=article_data["category"],
                    subcategory=article_data.get("subcategory"),
                    status=article_data.get("status", KnowledgeStatus.PUBLISHED),
                    author=article_data["author"],
                    keywords=article_data.get("keywords", ""),
                    is_featured=article_data.get("is_featured", False),
                    version="1.0"
                )
                
                # Set tags
                if "tags" in article_data:
                    article.set_tags(article_data["tags"])
                
                db.session.add(article)
                articles_created += 1
                
            except Exception as e:
                print(f"❌ Error creating article '{article_data['title']}': {e}")
                continue
        
        # Commit all changes
        try:
            db.session.commit()
            print(f"✅ Successfully created {articles_created} knowledge base articles")
        except Exception as e:
            print(f"❌ Error committing to database: {e}")
            db.session.rollback()
            return
        
        # Display summary
        print("\n📊 Knowledge Base Summary:")
        for category in KnowledgeCategory:
            count = KnowledgeArticle.query.filter_by(
                category=category,
                status=KnowledgeStatus.PUBLISHED
            ).count()
            print(f"  • {category.value.replace('_', ' ').title()}: {count} articles")
        
        featured_count = KnowledgeArticle.query.filter_by(
            is_featured=True,
            status=KnowledgeStatus.PUBLISHED
        ).count()
        print(f"  • Featured Articles: {featured_count}")
        
        print(f"\n🎉 Knowledge base population complete!")
        print("Your AI chatbot now has access to comprehensive information covering:")
        print("  • Platform overview and features")
        print("  • Setup and configuration guides")
        print("  • Troubleshooting and support")
        print("  • Privacy and security policies")
        print("  • Pricing and billing information")
        print("  • Advanced training materials")
        print("  • Best practices and procedures")

if __name__ == "__main__":
    try:
        populate_knowledge_base()
    except Exception as e:
        print(f"❌ Error populating knowledge base: {e}")
        import traceback
        traceback.print_exc()
