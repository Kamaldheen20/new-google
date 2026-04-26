"""
Google Workspace API Server with Advanced Document Generation
================================================================
Flask backend server for Google Workspace Dashboard with NLP-powered document generation.
Provides REST API endpoints for all Google Workspace operations plus intelligent document creation.

Run: python server.py
Then open http://localhost:5000 in your browser
"""

import os
import re
import json
import openai
from datetime import datetime
from collections import defaultdict
from dotenv import load_dotenv
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import string
from typing import Dict, List, Tuple, Any

# Load environment variables from .env file
load_dotenv()

# Import Google Workspace functions
from google_workspace import (
    send_gmail,
    read_gmail,
    create_google_doc,
    read_google_doc,
    create_google_sheet,
    append_google_sheet,
    create_calendar_event,
    list_calendar_events,
    upload_drive_file,
    search_drive,
    get_credentials,
    is_authenticated,
    SCOPES
)

# =============================================================================
# NLP Analysis Engine - Advanced Topic Understanding
# =============================================================================

class NLPAnalyzer:
    """Advanced NLP analyzer for understanding user intent and extracting key information."""
    
    # Common stop words to filter out
    STOP_WORDS = {
        'a', 'an', 'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'from',
        'that', 'this', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did',
        'will', 'would', 'should', 'could', 'may', 'might', 'must', 'can', 'shall', 'i', 'you', 'he', 'she', 'it', 'we', 'they',
        'me', 'him', 'her', 'us', 'them', 'my', 'your', 'his', 'its', 'our', 'their', 'mine', 'yours', 'hers', 'ours', 'theirs'
    }
    
    # Document type keywords
    DOCUMENT_TYPES = {
        'report': ['report', 'analysis', 'study', 'findings', 'research', 'summary', 'overview'],
        'proposal': ['proposal', 'plan', 'project', 'initiative', 'suggestion', 'recommendation'],
        'memo': ['memo', 'note', 'reminder', 'announcement', 'update', 'briefing'],
        'letter': ['letter', 'correspondence', 'communication', 'message', 'email', 'note'],
        'contract': ['contract', 'agreement', 'terms', 'conditions', 'legal', 'document'],
        'presentation': ['presentation', 'slides', 'deck', 'overview', 'summary', 'brief'],
        'manual': ['manual', 'guide', 'instructions', 'how-to', 'tutorial', 'documentation'],
        'form': ['form', 'application', 'request', 'survey', 'questionnaire', 'feedback']
    }
    
    # Document structures
    DOCUMENT_STRUCTURES = {
        'report': ['introduction', 'background', 'methodology', 'findings', 'analysis', 'conclusion', 'recommendations'],
        'proposal': ['executive summary', 'problem statement', 'solution', 'benefits', 'timeline', 'budget', 'conclusion'],
        'memo': ['subject', 'purpose', 'background', 'action items', 'next steps', 'conclusion'],
        'letter': ['salutation', 'introduction', 'body', 'closing', 'signature'],
        'contract': ['parties', 'terms', 'conditions', 'obligations', 'payment', 'duration', 'signatures'],
        'presentation': ['title', 'agenda', 'overview', 'key points', 'summary', 'conclusion'],
        'manual': ['introduction', 'overview', 'instructions', 'troubleshooting', 'faq', 'appendix']
    }
    
    # Content type keywords
    CONTENT_TYPES = {
        'technical': ['technical', 'technical', 'system', 'software', 'hardware', 'code', 'programming', 'development'],
        'business': ['business', 'company', 'organization', 'strategy', 'marketing', 'sales', 'finance'],
        'academic': ['academic', 'research', 'study', 'paper', 'thesis', 'dissertation', 'education'],
        'legal': ['legal', 'law', 'contract', 'agreement', 'compliance', 'regulation', 'policy'],
        'medical': ['medical', 'health', 'patient', 'doctor', 'hospital', 'treatment', 'diagnosis'],
        'financial': ['financial', 'budget', 'investment', 'accounting', 'tax', 'audit', 'finance']
    }
    
    def __init__(self):
        self.openai_api_key = os.getenv('OPENAI_API_KEY')
        self.client = None
        if self.openai_api_key:
            try:
                import openai
                self.client = openai.OpenAI(api_key=self.openai_api_key)
            except ImportError:
                self.client = None
    
    def analyze_intent(self, user_input: str) -> Dict[str, Any]:
        """Analyze user input to determine document intent and requirements."""
        if not user_input:
            return {'error': 'No input provided'}
        
        # Clean and preprocess input
        cleaned_input = self._clean_text(user_input)
        
        # Extract key information
        intent = self._extract_intent(cleaned_input)
        document_type = self._identify_document_type(cleaned_input)
        content_type = self._identify_content_type(cleaned_input)
        structure = self._determine_structure(document_type, cleaned_input)
        
        return {
            'intent': intent,
            'document_type': document_type,
            'content_type': content_type,
            'structure': structure,
            'confidence': self._calculate_confidence(intent, document_type, content_type),
            'original_input': user_input
        }
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text."""
        # Remove special characters and normalize whitespace
        text = re.sub(r'[^a-zA-Z0-9\s]', ' ', text)
        text = re.sub(r'\s+', ' ', text).strip().lower()
        return text
    
    def _extract_intent(self, text: str) -> str:
        """Extract the main intent from the text."""
        # Look for action words and key phrases
        intent_keywords = {
            'create': ['create', 'make', 'generate', 'produce', 'write', 'draft'],
            'analyze': ['analyze', 'examine', 'review', 'study', 'investigate'],
            'summarize': ['summarize', 'summarize', 'abstract', 'overview', 'brief'],
            'report': ['report', 'document', 'record', 'log', 'track'],
            'propose': ['propose', 'suggest', 'recommend', 'pitch', 'offer']
        }
        
        for intent, keywords in intent_keywords.items():
            for keyword in keywords:
                if keyword in text:
                    return intent
        
        # Default to 'create' if no specific intent found
        return 'create'
    
    def _identify_document_type(self, text: str) -> str:
        """Identify the document type based on keywords."""
        for doc_type, keywords in self.DOCUMENT_TYPES.items():
            for keyword in keywords:
                if keyword in text:
                    return doc_type
        
        # Default to 'report' if no specific type found
        return 'report'
    
    def _identify_content_type(self, text: str) -> str:
        """Identify the content type based on keywords."""
        for content_type, keywords in self.CONTENT_TYPES.items():
            for keyword in keywords:
                if keyword in text:
                    return content_type
        
        # Default to 'business' if no specific content type found
        return 'business'
    
    def _determine_structure(self, document_type: str, text: str) -> List[str]:
        """Determine the document structure based on type and content."""
        if document_type in self.DOCUMENT_STRUCTURES:
            return self.DOCUMENT_STRUCTURES[document_type]
        
        # Default structure for unknown types
        return ['introduction', 'body', 'conclusion']
    
    def _calculate_confidence(self, intent: str, doc_type: str, content_type: str) -> float:
        """Calculate confidence score for the analysis."""
        # Simple confidence calculation based on matches
        confidence = 0.7  # Base confidence
        
        # Add confidence for each match found
        if intent != 'create':
            confidence += 0.1
        if doc_type != 'report':
            confidence += 0.1
        if content_type != 'business':
            confidence += 0.1
        
        return min(confidence, 1.0)
    
    def generate_content(self, user_input: str) -> str:
        """Generate content using OpenAI if available."""
        if not self.client:
            return f"Content generation requires OpenAI API. Please provide the content for your {self._identify_document_type(user_input)} document."
        
        try:
            prompt = f"Generate a detailed {self._identify_document_type(user_input)} document based on this user input: {user_input}"
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=1000,
                temperature=0.7
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"Error generating content: {str(e)}"

    # Intent patterns for topic analysis
    INTENT_PATTERNS = {
        'tutorial': ['how to', 'tutorial', 'guide', 'step by step', 'learn', 'teach', 'instructions', 'beginner'],
        'explanation': ['what is', 'explain', 'understand', 'definition', 'meaning', 'concept', 'overview'],
        'comparison': ['vs', 'versus', 'compare', 'comparison', 'difference', 'better', 'best', 'which'],
        'list': ['list', 'top', 'best', 'tips', 'ways', 'things', 'ideas', 'examples', 'benefits'],
        'case_study': ['case study', 'example', 'real world', 'implementation', 'success story', 'experience'],
        'faq': ['faq', 'questions', 'answers', 'common', 'frequently', 'asked'],
        'technical': ['technical', 'advanced', 'deep dive', 'architecture', 'implementation', 'code', 'programming'],
        'business': ['business', 'strategy', 'marketing', 'sales', 'management', 'enterprise', 'company'],
        'creative': ['creative', 'design', 'art', 'writing', 'content', 'storytelling']
    }
    
    # Domain keywords
    DOMAIN_KEYWORDS = {
        'technology': ['programming', 'software', 'development', 'coding', 'tech', 'computer', 'ai', 'machine learning', 'data'],
        'business': ['marketing', 'sales', 'management', 'strategy', 'finance', 'investment', 'startup', 'entrepreneur'],
        'health': ['health', 'fitness', 'wellness', 'medical', 'nutrition', 'exercise', 'mental health'],
        'education': ['learning', 'education', 'teaching', 'course', 'training', 'skill', 'knowledge'],
        'creative': ['design', 'art', 'writing', 'photography', 'video', 'music', 'creative'],
        'lifestyle': ['travel', 'food', 'fashion', 'home', 'garden', 'hobby', 'entertainment']
    }
    
    @staticmethod
    def analyze_topic(topic: str) -> Dict[str, Any]:
        """
        Perform comprehensive NLP analysis on the topic to understand user intent.
        
        Returns:
            Dictionary containing:
            - keywords: List of important keywords
            - intent: Primary user intent
            - domain: Topic domain/category
            - specificity: How specific the topic is (0-1)
            - requirements: List of specific requirements mentioned
            - context: Additional context clues
            - enhanced_topic: Refined topic for better generation
        """
        topic_lower = topic.lower().strip()
        
        # Extract keywords (remove stop words and short words)
        words = re.findall(r'\b\w+\b', topic_lower)
        keywords = [w for w in words if w not in NLPAnalyzer.STOP_WORDS and len(w) > 2]
        
        # Extract noun phrases (2-3 word combinations)
        noun_phrases = []
        for i in range(len(words) - 1):
            if words[i] not in NLPAnalyzer.STOP_WORDS and words[i+1] not in NLPAnalyzer.STOP_WORDS:
                noun_phrases.append(f"{words[i]} {words[i+1]}")
        
        # Detect intent
        intent_scores = defaultdict(int)
        for intent, patterns in NLPAnalyzer.INTENT_PATTERNS.items():
            for pattern in patterns:
                if pattern in topic_lower:
                    intent_scores[intent] += 2
                # Partial matching
                pattern_words = pattern.split()
                if all(word in topic_lower for word in pattern_words):
                    intent_scores[intent] += 1
        
        primary_intent = max(intent_scores.items(), key=lambda x: x[1])[0] if intent_scores else 'explanation'
        
        # Detect domain
        domain_scores = defaultdict(int)
        for domain, domain_keywords in NLPAnalyzer.DOMAIN_KEYWORDS.items():
            for keyword in domain_keywords:
                if keyword in topic_lower:
                    domain_scores[domain] += 1
        
        primary_domain = max(domain_scores.items(), key=lambda x: x[1])[0] if domain_scores else 'general'
        
        # Calculate specificity (0-1)
        specificity = min(1.0, (len(keywords) + len(noun_phrases)) / 10)
        
        # Extract specific requirements
        requirements = []
        requirement_patterns = [
            (r'(\d+)\s*(?:steps?|ways?|tips?|things?)', 'count'),
            (r'(?:for|targeting|aimed at)\s+(\w+)', 'audience'),
            (r'(?:using|with|about)\s+(\w+(?:\s+\w+)?)', 'focus'),
            (r'(?:beginner|intermediate|advanced)', 'level'),
            (r'(?:quick|fast|comprehensive|detailed|brief)', 'depth')
        ]
        
        for pattern, req_type in requirement_patterns:
            matches = re.findall(pattern, topic_lower)
            if matches:
                requirements.append({'type': req_type, 'value': matches[0]})
        
        # Extract context clues
        context_clues = []
        if 'for beginners' in topic_lower or 'beginner' in topic_lower:
            context_clues.append('beginner-friendly')
        if 'advanced' in topic_lower or 'expert' in topic_lower:
            context_clues.append('advanced-level')
        if 'practical' in topic_lower or 'hands-on' in topic_lower:
            context_clues.append('practical-focus')
        if 'theoretical' in topic_lower or 'concept' in topic_lower:
            context_clues.append('theoretical-focus')
        
        # Generate enhanced topic
        enhanced_topic = topic.strip()
        if primary_intent == 'tutorial' and 'how to' not in enhanced_topic.lower():
            enhanced_topic = f"How to {enhanced_topic}"
        elif primary_intent == 'comparison' and 'vs' not in enhanced_topic.lower():
            enhanced_topic = f"{enhanced_topic}: A Comprehensive Comparison"
        
        return {
            'keywords': keywords[:10],  # Top 10 keywords
            'noun_phrases': noun_phrases[:5],  # Top 5 noun phrases
            'intent': primary_intent,
            'domain': primary_domain,
            'specificity': round(specificity, 2),
            'requirements': requirements,
            'context_clues': context_clues,
            'enhanced_topic': enhanced_topic,
            'word_count': len(words),
            'has_numbers': bool(re.search(r'\d', topic)),
            'question_marks': topic.count('?')
        }
    
    @staticmethod
    def generate_contextual_prompt(topic: str, template: str, word_count: int, tone: str, analysis: Dict) -> str:
        """Generate a context-aware prompt based on NLP analysis."""
        
        # Base prompt components
        intent_specific_instructions = {
            'tutorial': """
Create a step-by-step tutorial that is easy to follow. Include:
- Clear prerequisites and requirements
- Numbered steps with detailed explanations
- Practical examples and code snippets where relevant
- Common pitfalls and how to avoid them
- Tips for success
""",
            'explanation': """
Provide a comprehensive explanation that covers:
- Clear definition and core concepts
- Why this topic is important
- Key components and how they work together
- Real-world applications and examples
- Common misconceptions clarified
""",
            'comparison': """
Create a detailed comparison that includes:
- Clear criteria for comparison
- Side-by-side analysis of options
- Pros and cons for each option
- Use cases where each option excels
- Recommendation based on different scenarios
""",
            'list': """
Create an engaging, well-structured list that includes:
- Compelling introduction explaining the value
- Numbered items with detailed explanations
- Practical examples for each point
- Actionable takeaways
- Conclusion with next steps
""",
            'case_study': """
Develop a professional case study with:
- Executive summary
- Background and challenge description
- Solution approach and implementation
- Results with specific metrics
- Key learnings and recommendations
""",
            'faq': """
Create a comprehensive FAQ document with:
- Clear, concise questions
- Detailed, helpful answers
- Logical organization by category
- Links to additional resources where relevant
- Common follow-up questions addressed
""",
            'technical': """
Provide technical deep-dive content including:
- Architecture and design patterns
- Code examples and implementation details
- Performance considerations
- Best practices and anti-patterns
- Debugging and troubleshooting tips
""",
            'business': """
Create business-focused content covering:
- Strategic overview and market context
- Implementation roadmap
- ROI and business impact
- Risk assessment and mitigation
- Success metrics and KPIs
""",
            'creative': """
Develop creative, engaging content with:
- Compelling narrative structure
- Vivid examples and illustrations
- Practical creative techniques
- Inspiration and motivation
- Resources for further exploration
"""
        }
        
        domain_context = {
            'technology': 'Use technical terminology appropriately. Include code examples where relevant. Focus on practical implementation.',
            'business': 'Use professional business language. Include metrics and ROI considerations. Focus on strategic value.',
            'health': 'Use evidence-based information. Include practical tips. Focus on actionable advice.',
            'education': 'Use clear, pedagogical language. Include learning objectives. Focus on knowledge transfer.',
            'creative': 'Use engaging, inspiring language. Include creative examples. Focus on innovation.',
            'general': 'Use clear, accessible language. Include practical examples. Focus on broad applicability.'
        }
        
        tone_instructions = {
            'professional': 'Maintain a professional, authoritative tone. Use industry-standard terminology.',
            'friendly': 'Use a warm, approachable tone. Include conversational elements and relatable examples.',
            'casual': 'Use a relaxed, informal tone. Include humor where appropriate. Make it feel like a conversation.',
            'academic': 'Use a scholarly, research-oriented tone. Include citations and references where relevant.',
            'technical': 'Use precise, technical language. Include detailed specifications and implementation details.'
        }

        primary_domain = analysis.get('domain', 'general')
        primary_intent = analysis.get('intent', 'explanation')
        
        # Build the enhanced prompt
        prompt_parts = [
            f"Create a {word_count}-word {template.replace('-', ' ')} about: {topic}",
            "",
            f"TONE: {tone_instructions.get(tone, tone_instructions['professional'])}",
            "",
            f"DOMAIN CONTEXT: {domain_context.get(primary_domain, domain_context['general'])}",
            "",
            f"CONTENT STRUCTURE: {intent_specific_instructions.get(primary_intent, intent_specific_instructions['explanation'])}",
        ]
        
        # Add specific requirements if found
        if analysis.get('requirements'):
            prompt_parts.append("")
            prompt_parts.append("SPECIFIC REQUIREMENTS:")
            for req in analysis['requirements']:
                if req['type'] == 'count':
                    prompt_parts.append(f"- Include exactly {req['value']} items/points")
                elif req['type'] == 'audience':
                    prompt_parts.append(f"- Target audience: {req['value']}")
                elif req['type'] == 'level':
                    prompt_parts.append(f"- Difficulty level: {req['value']}")
        
        # Add context clues
        if analysis.get('context_clues'):
            prompt_parts.append("")
            prompt_parts.append("ADDITIONAL CONTEXT:")
            for clue in analysis['context_clues']:
                prompt_parts.append(f"- {clue.replace('-', ' ').title()}")
        
        # Add quality instructions
        prompt_parts.extend([
            "",
            "QUALITY REQUIREMENTS:",
            "- Be specific and actionable, not generic",
            "- Include real-world examples and use cases",
            "- Provide practical value to the reader",
            "- Use clear, engaging language",
            "- Structure content with headers and subheaders",
            "- Include a compelling introduction and conclusion"
        ])
        
        return "\n".join(prompt_parts)

# =============================================================================
# Document Generation Engine
# =============================================================================

class DocumentGenerator:
    """Advanced document generation engine."""
    
    def __init__(self):
        self.analyzer = NLPAnalyzer()
    
    def generate_document(self, user_input: str) -> Dict[str, Any]:
        """Generate a complete document based on user input."""
        analysis = self.analyzer.analyze_intent(user_input)
        
        if 'error' in analysis:
            return {'error': analysis['error']}
        
        # Generate content
        content = self.analyzer.generate_content(user_input)
        
        # Create document structure
        document = self._create_document_structure(analysis, content)
        
        return {
            'analysis': analysis,
            'content': content,
            'document': document,
            'status': 'success'
        }
    
    def _create_document_structure(self, analysis: Dict[str, Any], content: str) -> Dict[str, Any]:
        """Create a structured document based on analysis."""
        structure = analysis['structure']
        document = {}
        
        # Create sections based on structure
        for section in structure:
            document[section] = self._generate_section_content(section, content)
        
        return document
    
    def _generate_section_content(self, section: str, content: str) -> str:
        """Generate content for a specific section."""
        # Simple content distribution - in a real system, this would be more sophisticated
        if section == 'introduction':
            return f"Introduction to the document:\n\n{content[:200]}..."
        elif section == 'conclusion':
            return f"Conclusion:\n\n{content[-200:]}"
        else:
            return f"{section.capitalize()}:\n\n{content[:300]}..."

# Initialize the document generator
DOCUMENT_GENERATOR = DocumentGenerator()

# =============================================================================
# API Endpoints
# =============================================================================

app = Flask(__name__, static_folder='.')
CORS(app)

@app.route('/api/analyze', methods=['POST'])
def analyze_intent():
    """Analyze user input to determine document intent."""
    try:
        data = request.get_json()
        user_input = data.get('input', '')
        
        analysis = DOCUMENT_GENERATOR.analyzer.analyze_intent(user_input)
        return jsonify(analysis)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/generate', methods=['POST'])
def generate_document():
    """Generate a complete document based on user input."""
    try:
        data = request.get_json()
        user_input = data.get('input', '')
        
        result = DOCUMENT_GENERATOR.generate_document(user_input)
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/create-google-doc', methods=['POST'])
def create_google_doc_from_input():
    """Create a Google Doc from user input."""
    try:
        data = request.get_json()
        user_input = data.get('input', '')
        
        # Analyze and generate document
        result = DOCUMENT_GENERATOR.generate_document(user_input)
        
        if 'error' in result:
            return jsonify(result), 400
        
        # Create Google Doc
        doc_result = create_google_doc(
            title=f"Generated Document - {result['analysis']['document_type'].capitalize()}",
            content=result['content']
        )
        
        return jsonify({
            'analysis': result['analysis'],
            'content': result['content'],
            'document': result['document'],
            'google_doc': doc_result,
            'status': 'success'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/test', methods=['GET'])
def test_document_generator():
    """Test the document generator with sample inputs."""
    try:
        test_inputs = [
            "Create a business report about Q4 sales performance",
            "Generate a technical proposal for a new software system",
            "Write a legal contract for freelance services",
            "Create a medical research summary about diabetes treatment"
        ]
        
        results = []
        for input_text in test_inputs:
            result = DOCUMENT_GENERATOR.generate_document(input_text)
            results.append({
                'input': input_text,
                'result': result
            })
        
        return jsonify({
            'status': 'success',
            'test_results': results,
            'message': 'Document generator test completed successfully'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500
# =============================================================================
# Activity Dashboard - Professional Feature
# =============================================================================

class ActivityTracker:
    """Track all user activities for the professional dashboard"""
    
    def __init__(self):
        self.activities = []
        self.stats = defaultdict(int)
        self.quick_actions = []
        self.max_activities = 100
    
    def log_activity(self, action_type, title, details='', status='success'):
        """Log an activity with timestamp"""
        activity = {
            'id': len(self.activities) + 1,
            'timestamp': datetime.now().isoformat(),
            'type': action_type,
            'title': title,
            'details': details,
            'status': status
        }
        self.activities.insert(0, activity)
        if len(self.activities) > self.max_activities:
            self.activities = self.activities[:self.max_activities]
        
        # Update stats
        self.stats[action_type] += 1
        self.stats['total'] += 1
        return activity
    
    def get_activities(self, limit=20):
        """Get recent activities"""
        return self.activities[:limit]
    
    def get_stats(self):
        """Get usage statistics"""
        return {
            'total': self.stats['total'],
            'emails': self.stats.get('email', 0),
            'documents': self.stats.get('document', 0),
            'sheets': self.stats.get('sheet', 0),
            'calendar': self.stats.get('calendar', 0),
            'drive': self.stats.get('drive', 0),
            'ai_commands': self.stats.get('ai_command', 0),
            'generated_docs': self.stats.get('generated_doc', 0)
        }
    
    def add_quick_action(self, name, action_type, data):
        """Add a quick action shortcut"""
        quick_action = {
            'id': len(self.quick_actions) + 1,
            'name': name,
            'type': action_type,
            'data': data,
            'created_at': datetime.now().isoformat()
        }
        self.quick_actions.append(quick_action)
        return quick_action
    
    def get_quick_actions(self):
        """Get all quick actions"""
        return self.quick_actions
    
    def delete_quick_action(self, action_id):
        """Delete a quick action"""
        self.quick_actions = [a for a in self.quick_actions if a['id'] != action_id]
        return True

# Initialize activity tracker
activity_tracker = ActivityTracker()

# Serve the main HTML file
@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/generator.html')
def generator():
    return send_from_directory('.', 'generator.html')

@app.route('/services.html')
def services():
    return send_from_directory('.', 'services.html')

# OAuth callback route
@app.route('/callback')
def oauth_callback():
    """Handle OAuth2 callback from Google."""
    from google_auth_oauthlib.flow import Flow
    from urllib.parse import urlparse, parse_qs
    
    code = request.args.get('code')
    error = request.args.get('error')
    
    if error:
        return f"<h1>Authorization Failed</h1><p>{error}</p><p><a href='/'>Go back</a></p>"
    
    if not code:
        return "<h1>No authorization code received</h1><p><a href='/'>Go back</a></p>"
    
    try:
        # Exchange code for tokens
        from google.oauth2.credentials import Credentials
        import requests
        
        # Load credentials from file
        import json
        with open('credentials.json', 'r') as f:
            creds_data = json.load(f)
        
        client_config = creds_data.get('installed', creds_data.get('web', {}))
        client_id = client_config.get('client_id')
        client_secret = client_config.get('client_secret')
        
        # Exchange code for tokens
        token_url = 'https://oauth2.googleapis.com/token'
        data = {
            'code': code,
            'client_id': client_id,
            'client_secret': client_secret,
            'redirect_uri': 'http://localhost:5000/callback',
            'grant_type': 'authorization_code'
        }
        
        response = requests.post(token_url, data=data)
        token_data = response.json()
        
        if 'error' in token_data:
            return f"<h1>Token Exchange Failed</h1><p>{token_data.get('error_description', token_data.get('error'))}</p><p><a href='/'>Go back</a></p>"
        
        # Save token
        token_data['client_id'] = client_id
        token_data['client_secret'] = client_secret
        token_data['scopes'] = list(SCOPES)
        
        with open('token.json', 'w') as f:
            json.dump(token_data, f)
        
        return """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Authorization Successful</title>
            <style>
                body { font-family: Arial, sans-serif; text-align: center; padding: 50px; }
                .success { color: green; font-size: 24px; }
                .redirect { color: #666; margin-top: 20px; }
            </style>
        </head>
        <body>
            <h1 class="success">✓ Authorization Successful!</h1>
            <p>Your Google Workspace has been connected.</p>
            <p class="redirect">Redirecting to dashboard...</p>
            <script>setTimeout(function() { window.location.href = '/'; }, 2000);</script>
        </body>
        </html>
        """
        
    except Exception as e:
        return f"<h1>Authorization Error</h1><p>{str(e)}</p><p><a href='/'>Go back</a></p>"

# =============================================================================
# AI Command Parser
# =============================================================================

def parse_command(command):
    """Parse natural language commands and extract intent and entities."""
    command = command.lower().strip()
    
    result = {
        'action': None,
        'recipient': None,
        'subject': None,
        'content_topic': None,
        'content': None,
        'title': None,
        'start_time': None,
        'end_time': None,
        'raw_command': command
    }
    
    # Email patterns
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    emails = re.findall(email_pattern, command)
    
    # Send email patterns
    if 'send' in command and ('mail' in command or 'email' in command):
        result['action'] = 'send_email'
        if emails:
            result['recipient'] = emails[0]
        
        if 'about' in command:
            parts = command.split('about')
            if len(parts) > 1:
                topic_part = parts[1].strip()
                topic_part = re.sub(r'^(the |a |an |to |for )', '', topic_part)
                for ending in ['in the doc format', 'in doc format', 'in document format', 'document format', 'as doc', 'as document', 'in format']:
                    topic_part = topic_part.replace(ending, '').strip()
                result['subject'] = topic_part.title()
                result['content_topic'] = topic_part
    
    # Create document patterns
    elif 'create' in command and ('doc' in command or 'document' in command):
        result['action'] = 'create_doc'
        topic_part = command
        for prefix in ['create a doc about', 'create doc about', 'create a document about', 'create document about', 
                       'create a doc', 'create doc', 'create a document', 'create document']:
            topic_part = topic_part.replace(prefix, '').strip()
        for ending in ['and send it', 'and send', 'and email', 'to ', 'for ']:
            topic_part = topic_part.split(ending)[0].strip()
        result['title'] = topic_part.title() if topic_part else "New Document"
    
    # Create calendar event patterns
    elif 'schedule' in command or 'meeting' in command or 'event' in command:
        result['action'] = 'create_event'
        for prefix in ['schedule a', 'schedule', 'create a event', 'create event', 'add a event', 'add event']:
            if prefix in command:
                parts = command.split(prefix)
                if len(parts) > 1:
                    result['title'] = parts[1].strip().title()
                break
    
    # Create sheet patterns  
    elif 'create' in command and 'sheet' in command:
        result['action'] = 'create_sheet'
        for prefix in ['create a sheet', 'create sheet', 'create a spreadsheet', 'create spreadsheet']:
            if prefix in command:
                parts = command.split(prefix)
                if len(parts) > 1:
                    result['title'] = parts[1].strip().title()
                break
    
    return result


# Content Generators
# =============================================================================

def generate_simple_content(topic):
    """
    Generate simple plain text content for emails (without markdown formatting).
    """
    topic = topic.title()
    topic_lower = topic.lower()
    
    vowels = 'aeiouAEIOU'
    article = 'an' if topic[0] in vowels else 'a' if topic[0].isalpha() else ''
    
    return f"""{topic} - Overview

{article} {topic} is {article} significant subject that encompasses various aspects of knowledge and practice.

What is {topic}?
{topic} refers to a broad field that includes multiple dimensions and applications. It plays a crucial role in modern society and impacts various aspects of our daily lives.

Key Aspects:
- Fundamental concepts and core principles
- Historical development and evolution
- Current state and recent advancements
- Practical applications in various industries
- Real-world use cases and examples

Why is {topic} Important?
{topic} is essential because it provides valuable insights and solutions that address real-world challenges. Understanding {topic} can help individuals and organizations make informed decisions and stay competitive in today's rapidly evolving landscape.

Conclusion
{topic} continues to be a vital area of study and practice. Its relevance and impact will only grow as technology and society continue to evolve.

---
This email was sent from Google Workspace AI Assistant."""


def generate_content(topic):
    """Generate content about any topic using dynamic templates."""
    topic = topic.title()
    topic_lower = topic.lower()
    
    vowels = 'aeiouAEIOU'
    article = 'an' if topic[0] in vowels else 'a' if topic[0].isalpha() else ''
    
    return f"""{topic} - Comprehensive Overview
=====================================

Date: {datetime.now().strftime('%Y-%m-%d')}

Introduction
------------
{article} {topic} is {article} significant subject that encompasses various aspects of knowledge and practice. This document provides a comprehensive overview of {topic}.

What is {topic}?
-----------------
{topic} refers to a broad field that includes multiple dimensions and applications. It plays a crucial role in modern society and impacts various aspects of our daily lives.

Key Aspects
-----------
1. **Fundamental Concepts**
   - Core principles and theories
   - Historical development
   - Current state of the field

2. **Practical Applications**
   - Industry applications
   - Real-world use cases
   - Everyday applications

3. **Importance and Impact**
   - Economic significance
   - Social implications
   - Future potential

Benefits
--------
1. Enhanced understanding of the subject
2. Practical skills development
3. Career advancement opportunities
4. Problem-solving capabilities
5. Innovation potential

Challenges and Considerations
-----------------------------
- Keeping up with developments
- Resource requirements
- Skill acquisition
- Practical implementation

Future Outlook
-------------
The future of {topic} looks promising with ongoing advancements and increasing importance in various sectors. Continued learning and adaptation will be key to success.

Conclusion
----------
{topic} represents {article} important area of study and practice. Understanding its fundamentals and applications can provide valuable insights and opportunities.

---
Generated by Google Workspace AI Assistant
Date: {datetime.now().strftime('%Y-%m-%d')}"""


# =============================================================================
# API Endpoints
# =============================================================================

@app.route('/api/ai-command', methods=['POST'])
def ai_command():
    """Process AI command and execute appropriate action."""
    data = request.json
    command = data.get('command', '')
    
    parsed = parse_command(command)
    action = parsed.get('action')
    
    results = []
    
    # Handle different actions
    if action == 'send_email':
        recipient = parsed.get('recipient') or data.get('recipient')
        subject = parsed.get('subject') or data.get('subject', 'Hello')
        content_topic = parsed.get('content_topic')
        custom_body = data.get('body')  # Check for custom body
        
        if custom_body:
            # Use custom body if provided (from Generate & Send)
            body = custom_body
            print(f"[SERVER] Using custom body, length: {len(body)}")
        elif content_topic:
            # Use simple plain text for emails instead of markdown-formatted content
            body = generate_simple_content(content_topic)
        else:
            body = data.get('body', 'Hello from Google Workspace AI!')
        
        if recipient:
            print(f"[SERVER] Sending email to: {recipient}, subject: {subject}")
            result = send_gmail(to=recipient, subject=subject, body=body)
            print(f"[SERVER] Email result: {result}")
            results.append({'action': 'send_email', 'result': result})
        else:
            return jsonify({'error': 'Recipient email required', 'parsed': parsed}), 400
    
    elif action == 'create_doc':
        title = parsed.get('title') or data.get('title', 'New Document')
        content_topic = parsed.get('content_topic')
        
        if content_topic:
            content = generate_content(content_topic)
        else:
            content = data.get('content', 'Document created via Google Workspace Dashboard.')
        
        result = create_google_doc(title=title, content=content)
        results.append({'action': 'create_doc', 'result': result})
    
    elif action == 'create_sheet':
        title = parsed.get('title') or data.get('title', 'New Spreadsheet')
        result = create_google_sheet(title=title)
        results.append({'action': 'create_sheet', 'result': result})
        
        # Add default headers
        if result.get('status') == 'success':
            sheet_result = append_google_sheet(
                spreadsheet_id=result['spreadsheet_id'],
                values=[['Date', 'Description', 'Amount', 'Category']]
            )
    
    elif action == 'create_event':
        title = parsed.get('title') or data.get('title', 'New Event')
        start_time = data.get('start_time', datetime.now().isoformat())
        end_time = data.get('end_time', (datetime.now().replace(hour=datetime.now().hour + 1)).isoformat())
        
        result = create_calendar_event(
            summary=title,
            start_time=start_time,
            end_time=end_time,
            description=data.get('description', ''),
            location=data.get('location', '')
        )
        results.append({'action': 'create_event', 'result': result})
    
    else:
        return jsonify({'error': 'Could not understand command', 'parsed': parsed}), 400
    
    # Log activity for each action
    for r in results:
        action_type = r.get('action', 'unknown')
        result_data = r.get('result', {})
        status = result_data.get('status', 'success') if isinstance(result_data, dict) else 'success'
        
        if action_type == 'send_email':
            activity_tracker.log_activity('email', 'Sent Email', f"To: {recipient}", status)
        elif action_type == 'create_doc':
            activity_tracker.log_activity('document', 'Created Document', f"Title: {title}", status)
        elif action_type == 'create_sheet':
            activity_tracker.log_activity('sheet', 'Created Spreadsheet', f"Title: {title}", status)
        elif action_type == 'create_event':
            activity_tracker.log_activity('calendar', 'Created Calendar Event', f"Title: {title}", status)
    
    activity_tracker.log_activity('ai_command', 'AI Command Executed', command[:50])
    
    return jsonify({
        'success': True,
        'command': command,
        'parsed': parsed,
        'results': results
    })


# =============================================================================
# Gmail Endpoints
# =============================================================================

@app.route('/api/send-email', methods=['POST'])
def api_send_email():
    """Send an email."""
    data = request.json
    to = data.get('to')
    subject = data.get('subject', 'AI Generated Document')
    body = data.get('body', '')
    
    print(f"[EMAIL API] Sending to: {to}, subject: {subject}")
    
    if not to:
        return jsonify({'status': 'error', 'message': 'Recipient email required'}), 400
    
    result = send_gmail(to=to, subject=subject, body=body)
    
    # Log activity
    status = result.get('status', 'success')
    activity_tracker.log_activity('email', 'Sent Email', f"To: {to}, Subject: {subject}", status)
    
    return jsonify(result)


@app.route('/api/read-emails', methods=['GET'])
def api_read_emails():
    """Read emails from inbox."""
    query = request.args.get('query', '')
    max_results = int(request.args.get('max_results', 10))
    result = read_gmail(query=query, max_results=max_results)
    return jsonify(result)


# =============================================================================
# Docs Endpoints
# =============================================================================

@app.route('/api/create-doc', methods=['POST'])
def api_create_doc():
    """Create a new Google Doc."""
    data = request.json
    title = data.get('title', 'Untitled Document')
    result = create_google_doc(
        title=title,
        content=data.get('content', '')
    )
    
    # Log activity
    status = result.get('status', 'success')
    activity_tracker.log_activity('document', 'Created Document', f"Title: {title}", status)
    
    return jsonify(result)


@app.route('/api/read-doc', methods=['GET'])
def api_read_doc():
    """Read a Google Doc."""
    doc_id = request.args.get('doc_id')
    if not doc_id:
        return jsonify({'error': 'doc_id required'}), 400
    result = read_google_doc(doc_id=doc_id)
    return jsonify(result)


# =============================================================================
# Sheets Endpoints
# =============================================================================

@app.route('/api/create-sheet', methods=['POST'])
def api_create_sheet():
    """Create a new Google Sheet."""
    data = request.json
    title = data.get('title', 'Untitled Spreadsheet')
    result = create_google_sheet(title=title)
    
    # Log activity
    status = result.get('status', 'success')
    activity_tracker.log_activity('sheet', 'Created Spreadsheet', f"Title: {title}", status)
    
    return jsonify(result)


@app.route('/api/append-sheet', methods=['POST'])
def api_append_sheet():
    """Add rows to a Google Sheet."""
    data = request.json
    result = append_google_sheet(
        spreadsheet_id=data.get('spreadsheet_id'),
        values=data.get('values', [])
    )
    
    # Log activity
    status = result.get('status', 'success')
    if status == 'success':
        activity_tracker.log_activity('sheet', 'Appended Data to Sheet', f"Rows: {len(data.get('values', []))}", status)
    
    return jsonify(result)


# =============================================================================
# Calendar Endpoints
# =============================================================================

@app.route('/api/create-event', methods=['POST'])
def api_create_event():
    """Create a calendar event."""
    data = request.json
    title = data.get('title', 'New Event')
    result = create_calendar_event(
        summary=title,
        start_time=data.get('start_time'),
        end_time=data.get('end_time'),
        description=data.get('description', ''),
        location=data.get('location', '')
    )
    
    # Log activity
    status = result.get('status', 'success')
    activity_tracker.log_activity('calendar', 'Created Calendar Event', f"Title: {title}", status)
    
    return jsonify(result)


@app.route('/api/list-events', methods=['GET'])
def api_list_events():
    """List calendar events."""
    max_results = int(request.args.get('max_results', 10))
    result = list_calendar_events(max_results=max_results)
    return jsonify(result)


# =============================================================================
# Drive Endpoints
# =============================================================================

@app.route('/api/upload-file', methods=['POST'])
def api_upload_file():
    """Upload a file to Google Drive."""
    # For now, handle as file path
    data = request.json
    file_name = data.get('file_name', 'Untitled')
    result = upload_drive_file(
        file_name=file_name,
        file_path=data.get('file_path')
    )
    
    # Log activity
    status = result.get('status', 'success')
    activity_tracker.log_activity('drive', 'Uploaded File to Drive', f"File: {file_name}", status)
    
    return jsonify(result)


@app.route('/api/search-drive', methods=['GET'])
def api_search_drive():
    """Search Google Drive."""
    query = request.args.get('query', '')
    result = search_drive(query=query)
    return jsonify(result)


# =============================================================================
# Status Endpoint
# =============================================================================

@app.route('/api/status', methods=['GET'])
def api_status():
    """Check if API is working."""
    return jsonify({
        'status': 'online',
        'message': 'Google Workspace API Server is running'
    })


@app.route('/api/auth-status', methods=['GET'])
def api_auth_status():
    """Check if user is authenticated."""
    authenticated = is_authenticated()
    return jsonify({
        'authenticated': authenticated,
        'message': 'User is authenticated' if authenticated else 'User needs to authenticate'
    })


@app.route('/api/auth', methods=['POST'])
def api_auth():
    """Start OAuth flow to authenticate with Google."""
    from google_auth_oauthlib.flow import Flow
    import json
    
    try:
        # Load credentials
        with open('credentials.json', 'r') as f:
            creds_data = json.load(f)
        
        client_config = {
            'installed': creds_data.get('installed', creds_data.get('web', {}))
        }
        
        flow = Flow.from_client_config(client_config, scopes=SCOPES)
        flow.redirect_uri = 'http://localhost:5000/callback'
        
        auth_url, _ = flow.authorization_url(
            access_type='offline',
            include_granted_scopes='true'
        )
        
        return jsonify({
            'status': 'success',
            'auth_url': auth_url
        })
        
    except FileNotFoundError:
        return jsonify({
            'status': 'error',
            'message': 'credentials.json not found. Please download from Google Cloud Console.'
        }), 400
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500


# =============================================================================
# OpenAI Document Generation Endpoints
# =============================================================================

# Document templates
DOCUMENT_TEMPLATES = {
    'how-to-guide': {
        'name': 'How-To Guide',
        'description': 'Step-by-step instructions for completing a task',
        'prompt_template': 'Create a comprehensive how-to guide about {topic}. Include: introduction, prerequisites, step-by-step instructions with clear numbering, tips for success, common mistakes to avoid, and conclusion. Word count: {word_count}. Tone: {tone}.'
    },
    'comparison': {
        'name': 'Comparison Article',
        'description': 'Compare and contrast different options or products',
        'prompt_template': 'Create a detailed comparison article about {topic}. Include: introduction explaining what is being compared, key comparison criteria, pros and cons for each option, a comparison table, and a conclusion with recommendations. Word count: {word_count}. Tone: {tone}.'
    },
    'listicle': {
        'name': 'Listicle',
        'description': 'List-based article with multiple items',
        'prompt_template': 'Create an engaging listicle about {topic}. Include a catchy title, introduction, and at least 10 numbered items with detailed explanations for each. Add a brief conclusion. Word count: {word_count}. Tone: {tone}.'
    },
    'case-study': {
        'name': 'Case Study',
        'description': 'In-depth analysis of a real-world example',
        'prompt_template': 'Create a professional case study about {topic}. Include: executive summary, background/challenge, approach/solution, results/metrics, key learnings, and conclusion with recommendations. Word count: {word_count}. Tone: {tone}.'
    },
    'faq': {
        'name': 'FAQ Document',
        'description': 'Frequently asked questions and answers',
        'prompt_template': 'Create a comprehensive FAQ document about {topic}. Include at least 10 common questions with detailed answers, organized by categories. Add an introduction and conclusion. Word count: {word_count}. Tone: {tone}.'
    },
    'blog-post': {
        'name': 'Blog Post',
        'description': 'Engaging blog article on any topic',
        'prompt_template': 'Create an engaging blog post about {topic}. Include: catchy headline, introduction, main body with subheadings, practical takeaways, and conclusion. Word count: {word_count}. Tone: {tone}.'
    }
}


@app.route('/api/document-templates', methods=['GET'])
def api_document_templates():
    """Return available document templates."""
    templates = {}
    for key, value in DOCUMENT_TEMPLATES.items():
        templates[key] = {
            'name': value['name'],
            'description': value['description']
        }
    return jsonify({
        'templates': templates
    })


@app.route('/api/generate-document', methods=['POST'])
def api_generate_document():
    """Generate document content using OpenAI with NLP-enhanced understanding."""
    data = request.json
    
    # Validate required fields
    topic = data.get('topic', '').strip()
    if not topic:
        return jsonify({'error': 'Topic is required'}), 400
    
    template = data.get('template', 'blog-post')
    word_count = min(int(data.get('word_count', 500)), 2000)  # Cap at 2000 words
    tone = data.get('tone', 'professional')
    
    # Validate template
    if template not in DOCUMENT_TEMPLATES:
        return jsonify({
            'error': f'Invalid template. Available: {list(DOCUMENT_TEMPLATES.keys())}'
        }), 400
    
    # Perform NLP analysis on the topic
    nlp_analysis = NLPAnalyzer.analyze_topic(topic)
    
    # Build enhanced prompt using NLP analysis
    template_info = DOCUMENT_TEMPLATES[template]
    prompt = NLPAnalyzer.generate_contextual_prompt(
        topic=nlp_analysis['enhanced_topic'],
        template=template,
        word_count=word_count,
        tone=tone,
        analysis=nlp_analysis
    )
    
    try:
        # Try to use OpenAI API
        openai_api_key = os.getenv('OPENAI_API_KEY')
        client = openai.OpenAI(api_key=openai_api_key)
        
        # Try the newer responses API first, fall back to chat completions
        try:
            response = client.responses.create(
                model="gpt-3.5-turbo",
                input=prompt,
                store=False
            )
            content = response.output_text
        except Exception as e:
            # Fall back to chat completions if responses API fails
            print(f"[SERVER] Responses API failed: {e}")
            # Fall back to chat completions
            try:
                response = client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {"role": "system", "content": "You are a professional content writer. Create well-structured, engaging content."},
                        {"role": "user", "content": prompt}
                    ],
                    max_tokens=word_count * 2,
                    temperature=0.7
                )
                content = response.choices[0].message.content
            except Exception as e:
                raise Exception(str(e))
        
        return jsonify({
            'status': 'success',
            'topic': topic,
            'template': template,
            'template_name': template_info['name'],
            'word_count': word_count,
            'tone': tone,
            'content': content,
            'source': 'openai',
            'nlp_analysis': {
                'intent': nlp_analysis['intent'],
                'domain': nlp_analysis['domain'],
                'keywords': nlp_analysis['keywords'],
                'specificity': nlp_analysis['specificity'],
                'enhanced_topic': nlp_analysis['enhanced_topic']
            }
        })
        
    except openai.APIError as e:
        # Handle API errors gracefully
        error_msg = str(e)
        if 'quota' in error_msg.lower() or 'insufficient' in error_msg.lower():
            # Use fallback template-based generation
            fallback_content = generate_fallback_content(topic, template, word_count, tone, nlp_analysis)
            return jsonify({
                'status': 'success',
                'topic': topic,
                'template': template,
                'template_name': template_info['name'],
                'word_count': word_count,
                'tone': tone,
                'content': fallback_content,
                'source': 'template',
                'note': 'Using template fallback due to OpenAI quota limits',
                'nlp_analysis': {
                    'intent': nlp_analysis['intent'],
                    'domain': nlp_analysis['domain'],
                    'keywords': nlp_analysis['keywords'],
                    'specificity': nlp_analysis['specificity'],
                    'enhanced_topic': nlp_analysis['enhanced_topic']
                }
            })
        else:
            return jsonify({
                'error': f'OpenAI API error: {error_msg}',
                'fallback': 'Using template-based generation instead'
            }), 503
    
    except Exception as e:
        # Fallback to template-based generation
        fallback_content = generate_fallback_content(topic, template, word_count, tone, nlp_analysis)
        result = {
            'status': 'success',
            'topic': topic,
            'template': template,
            'template_name': template_info['name'],
            'word_count': word_count,
            'tone': tone,
            'content': fallback_content,
            'source': 'template',
            'nlp_analysis': {
                'intent': nlp_analysis['intent'],
                'domain': nlp_analysis['domain'],
                'keywords': nlp_analysis['keywords'],
                'specificity': nlp_analysis['specificity'],
                'enhanced_topic': nlp_analysis['enhanced_topic']
            }
        }
        
        # Log activity
        activity_tracker.log_activity('generated_doc', 'Generated Document', f"Topic: {topic}, Template: {template}", 'success')
        
        return jsonify(result)


@app.route('/api/generate-and-send-doc', methods=['POST'])
def api_generate_and_send_doc():
    """
    Generate document from prompt, create Google Doc, and send to user via email.
    This endpoint combines: generate content -> create doc -> send email
    """
    data = request.json
    
    # Get required fields
    topic = data.get('topic', '').strip()
    recipient_email = data.get('recipient_email', '').strip()
    
    # Optional fields
    template = data.get('template', 'blog-post')
    word_count = min(int(data.get('word_count', 500)), 2000)
    tone = data.get('tone', 'professional')
    doc_title = data.get('doc_title', f"Document: {topic}")
    email_subject = data.get('email_subject', f"Your Generated Document: {topic}")
    
    # Validate required fields
    if not topic:
        return jsonify({'error': 'Topic is required'}), 400
    if not recipient_email:
        return jsonify({'error': 'Recipient email is required'}), 400
    
    # Validate template
    if template not in DOCUMENT_TEMPLATES:
        return jsonify({
            'error': f'Invalid template. Available: {list(DOCUMENT_TEMPLATES.keys())}'
        }), 400
    
    # Perform NLP analysis on the topic
    nlp_analysis = NLPAnalyzer.analyze_topic(topic)
    
    # Build enhanced prompt using NLP analysis
    template_info = DOCUMENT_TEMPLATES[template]
    prompt = NLPAnalyzer.generate_contextual_prompt(
        topic=nlp_analysis['enhanced_topic'],
        template=template,
        word_count=word_count,
        tone=tone,
        analysis=nlp_analysis
    )
    
    try:
        # Step 1: Generate content using OpenAI
        openai_api_key = os.getenv('OPENAI_API_KEY')
        client = openai.OpenAI(api_key=openai_api_key)
        
        content = None
        content_source = 'template'
        
        # Try responses API first
        try:
            response = client.responses.create(
                model="gpt-3.5-turbo",
                input=prompt,
                store=False
            )
            content = response.output_text
            content_source = 'openai'
        except Exception as e:
            error_str = str(e)
            print(f"[SERVER] Responses API failed: {error_str}")
            
            # Check for quota error and use fallback directly
            if 'quota' in error_str.lower() or 'insufficient' in error_str.lower():
                fallback_content = generate_fallback_content(topic, template, word_count, tone, nlp_analysis)
                content = fallback_content
                content_source = 'template'
            else:
                # Try chat completions as fallback
                try:
                    response = client.chat.completions.create(
                        model="gpt-3.5-turbo",
                        messages=[
                            {"role": "system", "content": "You are a professional content writer. Create well-structured, engaging content."},
                            {"role": "user", "content": prompt}
                        ],
                        max_tokens=word_count * 2,
                        temperature=0.7
                    )
                    content = response.choices[0].message.content
                    content_source = 'openai'
                except Exception as ce:
                    ce_str = str(ce)
                    print(f"[SERVER] Chat completions also failed: {ce_str}")
                    # Use fallback
                    fallback_content = generate_fallback_content(topic, template, word_count, tone, nlp_analysis)
                    content = fallback_content
                    content_source = 'template'
        
        if content is None:
            fallback_content = generate_fallback_content(topic, template, word_count, tone, nlp_analysis)
            content = fallback_content
            content_source = 'template'
        
        # Step 2: Create Google Doc with generated content
        doc_result = create_google_doc(title=doc_title, content=content)
        
        if doc_result.get('status') != 'success':
            return jsonify({
                'error': 'Failed to create Google Doc',
                'details': doc_result.get('message', 'Unknown error')
            }), 500
        
        doc_url = doc_result.get('url', '')
        doc_id = doc_result.get('document_id', '')
        
        # Step 3: Send email with document link
        email_body = f"""Hello,

I've created a document for you based on the topic: {topic}

Template: {template_info['name']}
Tone: {tone}
Word Count: {word_count}

The document has been created and saved to Google Docs.

You can view it here: {doc_url}

Best regards,
Google Workspace AI Assistant"""
        
        email_result = send_gmail(
            to=recipient_email,
            subject=email_subject,
            body=email_body
        )
        
        if email_result.get('status') != 'success':
            return jsonify({
                'warning': 'Document created but failed to send email',
                'document': doc_result,
                'email_error': email_result.get('message', 'Unknown error')
            }), 200
        
        # Log activity
        activity_tracker.log_activity('generated_doc', 'Generated & Sent Document', 
            f"Topic: {topic}, Template: {template}, Recipient: {recipient_email}", 'success')
        
        return jsonify({
            'status': 'success',
            'message': 'Document created and sent successfully',
            'topic': topic,
            'template': template,
            'template_name': template_info['name'],
            'word_count': word_count,
            'tone': tone,
            'recipient': recipient_email,
            'document': {
                'id': doc_id,
                'url': doc_url,
                'title': doc_title
            },
            'email_sent': True,
            'content_source': content_source,
            'nlp_analysis': {
                'intent': nlp_analysis['intent'],
                'domain': nlp_analysis['domain'],
                'keywords': nlp_analysis['keywords'],
                'specificity': nlp_analysis['specificity'],
                'enhanced_topic': nlp_analysis['enhanced_topic']
            }
        })
        
    except openai.APIError as e:
        # Handle API errors gracefully - fall back to template-based generation
        error_msg = str(e)
        if 'quota' in error_msg.lower() or 'insufficient' in error_msg.lower():
            # Use fallback template-based generation
            fallback_content = generate_fallback_content(topic, template, word_count, tone, nlp_analysis)
            
            # Create Google Doc
            doc_result = create_google_doc(title=doc_title, content=fallback_content)
            
            if doc_result.get('status') != 'success':
                return jsonify({
                    'error': 'Failed to create Google Doc',
                    'details': doc_result.get('message', 'Unknown error')
                }), 500
            
            doc_url = doc_result.get('url', '')
            doc_id = doc_result.get('document_id', '')
            
            # Send email with document link
            email_body = f"""Hello,

I've created a document for you based on the topic: {topic}

Template: {template_info['name']}
Tone: {tone}
Word Count: {word_count}

The document has been created and saved to Google Docs.

You can view it here: {doc_url}

Note: Due to OpenAI quota limits, this document was generated using our template system.

Best regards,
Google Workspace AI Assistant"""
            
            email_result = send_gmail(
                to=recipient_email,
                subject=email_subject,
                body=email_body
            )
            
            activity_tracker.log_activity('generated_doc', 'Generated & Sent Document (Template)', 
                f"Topic: {topic}, Template: {template}, Recipient: {recipient_email}", 'success')
            
            return jsonify({
                'status': 'success',
                'message': 'Document created and sent successfully (using template fallback)',
                'topic': topic,
                'template': template,
                'template_name': template_info['name'],
                'word_count': word_count,
                'tone': tone,
                'recipient': recipient_email,
                'document': {
                    'id': doc_id,
                    'url': doc_url,
                    'title': doc_title
                },
                'email_sent': email_result.get('status') == 'success',
                'content_source': 'template',
                'nlp_analysis': {
                    'intent': nlp_analysis['intent'],
                    'domain': nlp_analysis['domain'],
                    'keywords': nlp_analysis['keywords'],
                    'specificity': nlp_analysis['specificity'],
                    'enhanced_topic': nlp_analysis['enhanced_topic']
                }
            })
        else:
            return jsonify({
                'error': f'OpenAI API error: {error_msg}'
            }), 503
        
    except Exception as e:
        # Log error
        activity_tracker.log_activity('generated_doc', 'Generated & Sent Document', 
            f"Topic: {topic}", 'error')
        return jsonify({
            'error': f'Failed to generate and send document: {str(e)}'
        }), 500


def generate_fallback_content(topic, template, word_count, tone, nlp_analysis=None):
    """Generate content using templates when OpenAI is unavailable, enhanced with NLP analysis."""
    topic = topic.title()
    
    # Use NLP analysis to customize content if available
    if nlp_analysis:
        intent = nlp_analysis.get('intent', 'explanation')
        domain = nlp_analysis.get('domain', 'general')
        keywords = nlp_analysis.get('keywords', [])
        context_clues = nlp_analysis.get('context_clues', [])
        
        # Generate domain-specific examples
        domain_examples = {
            'technology': 'software development, data analysis, automation',
            'business': 'marketing strategies, sales processes, management techniques',
            'health': 'fitness routines, nutrition plans, wellness practices',
            'education': 'learning methods, teaching strategies, skill development',
            'creative': 'design projects, writing techniques, artistic expression',
            'general': 'various applications, practical scenarios, real-world situations'
        }
        
        examples = domain_examples.get(domain, domain_examples['general'])
        
        # Generate keyword-specific content
        keyword_section = ""
        if keywords:
            keyword_section = f"\n\n## Key Concepts\nThe following concepts are central to understanding {topic}:\n"
            for i, keyword in enumerate(keywords[:5], 1):
                keyword_section += f"{i}. **{keyword.title()}** - A fundamental aspect that requires attention\n"
    else:
        examples = 'various applications, practical scenarios, real-world situations'
        keyword_section = ""
        intent = 'explanation'
        context_clues = []
    
    templates = {
        'how-to-guide': f"""# {topic} - Complete How-To Guide

## Introduction
This comprehensive guide will walk you through everything you need to know about {topic}. By the end of this guide, you'll have the knowledge and skills to successfully work with {topic}.

## Prerequisites
Before getting started, make sure you have:
- Basic understanding of the subject
- Required tools and resources
- Access to necessary platforms

## Step-by-Step Instructions

### Step 1: Understanding the Basics
Begin by familiarizing yourself with the fundamental concepts of {topic}. This foundation is crucial for success.

### Step 2: Preparing Your Environment
Set up your workspace and ensure all necessary tools are available.

### Step 3: Implementation
Follow the core procedures carefully, taking your time to understand each component.

### Step 4: Testing and Verification
Verify your work and make any necessary adjustments.

### Step 5: Optimization
Fine-tune your approach for better results.

## Tips for Success
1. Take your time with each step
2. Document your progress
3. Ask for help when needed
4. Practice regularly

## Common Mistakes to Avoid
- Skipping foundational steps
- Not testing thoroughly
- Ignoring best practices

## Conclusion
With this knowledge, you're well-equipped to work with {topic}. Keep practicing and expanding your skills.

---
Generated by Google Workspace AI Assistant""",

        'comparison': f"""# {topic} - Comparison Guide

## Introduction
This article provides a comprehensive comparison of different aspects related to {topic}. Our goal is to help you make informed decisions.

## What is {topic}?
{topic} is an important subject that affects many areas of modern life. Understanding its various aspects is crucial for making smart choices.

## Key Comparison Criteria
- Performance
- Cost-effectiveness
- Ease of use
- Scalability
- Support and resources

## Pros and Cons
### Advantages
1. Multiple benefits for users
2. Wide range of applications
3. Strong community support
4. Continuous improvements

### Disadvantages
1. Learning curve involved
2. Resource requirements
3. Potential compatibility issues

## Conclusion
Based on our analysis, {topic} offers significant value. Choose the option that best fits your specific needs and requirements.

---
Generated by Google Workspace AI Assistant""",

        'listicle': f"""# 10 Essential Things About {topic}

## Introduction
Whether you're new to {topic} or looking to deepen your understanding, these key points will help you get started and succeed.

## 1. Understanding the Fundamentals
The core concepts form the foundation of {topic}. Master these basics first.

## 2. Getting Started
Learn the essential steps to begin your journey with {topic}.

## 3. Best Practices
Follow these proven strategies for optimal results.

## 4. Common Challenges
Be aware of potential obstacles and how to overcome them.

## 5. Tools and Resources
Utilize the best available resources to support your efforts.

## 6. Tips and Tricks
 insider tips to accelerate your progress.

## 7. Success Strategies
Learn from those who have achieved success in {topic}.

## 8. Advanced Techniques
Once you're comfortable with the basics, explore these advanced approaches.

## 9. Common Mistakes
Avoid these frequent errors that can hinder your progress.

## 10. Next Steps
Ready to take action? Here's how to continue your journey.

## Conclusion
{topic} offers tremendous value. Start implementing these insights today!

---
Generated by Google Workspace AI Assistant""",

        'case-study': f"""# {topic} - Case Study

## Executive Summary
This case study examines the implementation and results of {topic} in a real-world scenario.

## Background
### The Challenge
Organizations face significant obstacles when dealing with {topic}. Understanding these challenges is the first step toward finding effective solutions.

### The Approach
Our team developed a comprehensive strategy focused on:
- Thorough research and analysis
- Strategic planning
- Effective implementation
- Continuous monitoring

## Results
### Key Outcomes
- Improved efficiency
- Cost reduction
- Better outcomes
- Increased satisfaction

### Metrics
- 30% improvement in performance
- 25% cost savings
- 40% increase in productivity

## Key Learnings
1. Proper planning is essential
2. Team collaboration drives success
3. Continuous improvement matters
4. Data-driven decisions are crucial

## Recommendations
Based on this case study, we recommend:
- Investing in {topic} implementation
- Following best practices
- Monitoring progress regularly
- Adapting to changing needs

## Conclusion
{topic} can deliver significant benefits when implemented correctly. Organizations that invest in proper planning and execution see the best results.

---
Generated by Google Workspace AI Assistant""",

        'faq': f"""# Frequently Asked Questions About {topic}

## Introduction
This FAQ document addresses the most common questions about {topic}. Find quick answers to your pressing questions.

## General Questions

### What is {topic}?
{topic} refers to a broad field that encompasses various concepts and applications. It plays a crucial role in many areas of modern life.

### Why is {topic} important?
{topic} is important because it provides significant value in terms of efficiency, cost-effectiveness, and outcomes.

### Who can benefit from {topic}?
Everyone from beginners to experts can benefit from understanding and using {topic}.

## Getting Started

### How do I begin with {topic}?
Start by learning the fundamentals, then practice regularly. Take advantage of available resources and community support.

### What do I need to get started?
Basic requirements include: foundational knowledge, necessary tools, and access to learning resources.

### How long does it take to learn {topic}?
The learning curve varies based on prior experience and dedication. Most people can achieve basic proficiency within weeks.

## Best Practices

### What are the best practices for {topic}?
Key best practices include: starting with fundamentals, practicing consistently, seeking feedback, and staying updated with developments.

### What mistakes should I avoid?
Avoid: skipping foundational learning, not practicing enough, ignoring best practices, and giving up too early.

## Troubleshooting

### What if I encounter problems?
Common solutions include: reviewing documentation, seeking help from community, debugging systematically, and consulting experts.

## Conclusion
We hope this FAQ has answered your questions about {topic}. For more information, explore our additional resources.

---
Generated by Google Workspace AI Assistant""",

        'blog-post': f"""# Everything You Need to Know About {topic}

## Introduction
{topic} is an exciting and important subject that impacts many areas of our lives. In this article, we'll explore everything you need to know to get started and succeed.

## What is {topic}?
{topic} encompasses a wide range of concepts and applications. Whether you're completely new or looking to deepen your existing knowledge, this article has something for everyone.

## Key Concepts
Understanding these fundamental ideas is essential:
- Foundation principles
- Core components
- Practical applications
- Best practices

## Getting Started
Here are the essential steps to begin your journey:
1. Learn the basics
2. Gather necessary resources
3. Practice regularly
4. Join a community
5. Stay consistent

## Practical Applications
{topic} can be applied in many ways:
- Personal development
- Professional growth
- Problem-solving
- Innovation

## Tips for Success
- Start small and build gradually
- Learn from mistakes
- Seek mentorship
- Celebrate progress

## Common Challenges
Every journey has obstacles:
- Initial learning curve
- Time management
- Staying motivated
- Access to resources

## Conclusion
{topic} offers tremendous value for those willing to invest time and effort. Start your journey today and discover the benefits firsthand!

---
Generated by Google Workspace AI Assistant"""
    }
    
    return templates.get(template, templates['blog-post'])


# =============================================================================
# Main
# =============================================================================

# =============================================================================
# Activity Dashboard API - Professional Feature
# =============================================================================

@app.route('/api/activities', methods=['GET'])
def api_get_activities():
    """Get recent activities"""
    limit = request.args.get('limit', 20, type=int)
    return jsonify({
        'success': True,
        'activities': activity_tracker.get_activities(limit)
    })

@app.route('/api/stats', methods=['GET'])
def api_get_stats():
    """Get usage statistics"""
    return jsonify({
        'success': True,
        'stats': activity_tracker.get_stats()
    })

@app.route('/api/quick-actions', methods=['GET'])
def api_get_quick_actions():
    """Get all quick actions"""
    return jsonify({
        'success': True,
        'quick_actions': activity_tracker.get_quick_actions()
    })

@app.route('/api/quick-actions', methods=['POST'])
def api_add_quick_action():
    """Add a new quick action"""
    data = request.get_json()
    name = data.get('name')
    action_type = data.get('type')
    action_data = data.get('data', {})
    
    if not name or not action_type:
        return jsonify({'success': False, 'error': 'Name and type required'}), 400
    
    quick_action = activity_tracker.add_quick_action(name, action_type, action_data)
    return jsonify({'success': True, 'quick_action': quick_action})

@app.route('/api/quick-actions/<int:action_id>', methods=['DELETE'])
def api_delete_quick_action(action_id):
    """Delete a quick action"""
    activity_tracker.delete_quick_action(action_id)
    return jsonify({'success': True})

@app.route('/api/clear-activities', methods=['POST'])
def api_clear_activities():
    """Clear activity history"""
    activity_tracker.activities = []
    return jsonify({'success': True})


if __name__ == '__main__':
    print("=" * 60)
    print("Google Workspace Dashboard Server")
    print("=" * 60)
    print("Open http://localhost:5000 in your browser")
    print("=" * 60)
    app.run(debug=True, port=5000)
