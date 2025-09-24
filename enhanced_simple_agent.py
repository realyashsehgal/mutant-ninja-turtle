"""
Updated Simple Agent with Enhanced Database and Web Search Integration
Uses the new enhanced_schemes.db and includes web search capabilities
"""

import os
import sqlite3
from typing import List, Dict, Optional
from pathlib import Path
import requests
import json
import time
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import the enhanced query system
from enhanced_query_schemes import EnhancedSchemeSearcher
from data_cleaner import SchemeDataCleaner
from web_search_api import SchemeWebEnhancer

# WebSearchService is now replaced by SchemeWebEnhancer from web_search_api.py

class EnhancedPersonalizedAgent:
    """Enhanced AI agent with web search integration and improved database"""
    
    def __init__(self, db_path: str = "enhanced_schemes.db"):
        self.db_path = db_path
        self.searcher = EnhancedSchemeSearcher(db_path)
        self.cleaner = SchemeDataCleaner()
        
        # Initialize web search with environment variables
        # Check if Google API credentials are available
        api_key = os.environ.get('GOOGLE_SEARCH_API_KEY')
        engine_id = os.environ.get('GOOGLE_SEARCH_ENGINE_ID')
        use_google_api = bool(api_key and engine_id and 
                             api_key != 'your_google_search_api_key_here' and 
                             engine_id != 'your_custom_search_engine_id_here')
        
        self.web_search = SchemeWebEnhancer(use_google_api=use_google_api)
        
        if use_google_api:
            print("✅ Google Custom Search API enabled for web enhancement")
        else:
            print("ℹ️ Using static web enhancement (set GOOGLE_SEARCH_API_KEY and GOOGLE_SEARCH_ENGINE_ID in .env to enable API)")
    
    def get_relevant_schemes(self, user_profile: Dict, query: str = "", limit: int = 8) -> List[Dict]:
        """Get schemes relevant to user profile and query"""
        relevant_schemes = []
        
        # Get profession-based schemes
        profession = user_profile.get('profession', '').lower()
        profession_keywords = {
            'student': ['education', 'scholarship', 'student', 'merit'],
            'farmer': ['agriculture', 'crop', 'farming', 'irrigation', 'seeds'],
            'unemployed': ['employment', 'job', 'skill', 'training', 'placement'],
            'entrepreneur': ['business', 'startup', 'loan', 'investment', 'enterprise'],
            'women': ['women', 'girl', 'female', 'maternity'],
            'senior citizen': ['pension', 'elderly', 'senior citizen', 'welfare']
        }
        
        if profession in profession_keywords:
            try:
                for keyword in profession_keywords[profession]:
                    profession_schemes = self.searcher.search_schemes(keyword, limit=2)
                    relevant_schemes.extend(profession_schemes)
            except Exception as e:
                print(f"Error searching profession schemes for {profession}: {e}")
        
        # Search by state
        state = user_profile.get('state', '').lower()
        if state:
            try:
                state_schemes = self.searcher.filter_by_state(state, limit=3)
                relevant_schemes.extend(state_schemes)
            except Exception as e:
                print(f"Error filtering schemes by state {state}: {e}")
        
        # Search by user query if provided
        if query and query.strip():
            try:
                clean_query = ''.join(c for c in query if c.isalnum() or c.isspace()).strip()
                if len(clean_query) >= 2:
                    query_schemes = self.searcher.search_schemes(query, limit=3)
                    relevant_schemes.extend(query_schemes)
                else:
                    print(f"Query too short after cleaning: '{query}' -> '{clean_query}'")
            except Exception as e:
                print(f"Error searching schemes for query '{query}': {e}")
                # Try profession-based search as fallback
                try:
                    profession_schemes = self.searcher.search_schemes(profession, limit=2)
                    relevant_schemes.extend(profession_schemes)
                except Exception as fallback_error:
                    print(f"Fallback profession search also failed: {fallback_error}")
        
        # Remove duplicates while preserving order
        seen = set()
        unique_schemes = []
        for scheme in relevant_schemes:
            if scheme['id'] not in seen:
                seen.add(scheme['id'])
                unique_schemes.append(scheme)
        
        # Clean the schemes data before returning
        cleaned_schemes = self.cleaner.clean_schemes_list(unique_schemes)
        
        return cleaned_schemes[:limit]
    
    def create_personalized_response(self, user_profile: Dict, schemes: List[Dict], query: str, conversation_context: Optional[List[Dict]] = None) -> str:
        """Create a personalized response with web search enhancement"""
        name = user_profile.get('name', 'there')
        profession = user_profile.get('profession', 'citizen')
        state = user_profile.get('state', 'India')
        age = user_profile.get('age', 'N/A')
        
        # Analyze conversation context for personalization
        is_follow_up = False
        context_intent = 'general'
        
        if conversation_context and len(conversation_context) > 2:
            recent_queries = [msg['message'] for msg in conversation_context if msg.get('role') == 'user'][-3:]
            is_follow_up = len(recent_queries) > 1
            
            # Detect follow-up intent
            current_lower = query.lower()
            if any(word in current_lower for word in ['more', 'additional', 'other', 'different']):
                context_intent = 'more_options'
            elif any(word in current_lower for word in ['details', 'how', 'apply', 'process', 'eligibility']):
                context_intent = 'details'
            elif any(word in current_lower for word in ['thanks', 'thank you', 'got it', 'ok']):
                context_intent = 'acknowledgment'
        
        if not schemes:
            if context_intent == 'more_options':
                return f"""
I understand you're looking for more options, {name}! 

Let me suggest some different approaches for finding schemes as a {profession} in {state}:

🎯 **Alternative Search Terms:**
- Try "{profession} welfare schemes"
- Search for "skill development programs"
- Look for "{state} state government schemes"
- Check "startup and entrepreneurship schemes"

💡 **Pro Tip:** Government schemes are updated regularly. Visit your district collector's office or check your state's official portal for the most recent schemes!

{self.web_search.enhance_scheme_info(f"{profession} schemes")}
"""
            
            # Standard no-results response
            greeting = "Hello again" if is_follow_up else f"Hello {name}"
            return f"""
{greeting}! 👋

I understand you're looking for information about: "{query}"

As a {profession} from {state}, I'd love to help you find relevant government schemes, but I couldn't find specific matches in our database for your query right now.

Here are some suggestions:
🎯 **Try searching for:**
- "{profession} schemes" (e.g., "farmer schemes", "student schemes")
- "employment opportunities" 
- "business loans" or "startup schemes"
- "women empowerment schemes"
- "{state} government schemes"

💡 **General recommendations for {profession}s:**
- Check your state government's official portal
- Visit your nearest government office
- Look for schemes specific to your profession
- Consider skill development programs

{self.web_search.enhance_scheme_info(f"{profession} government schemes")}

Feel free to ask me about specific categories like "education", "agriculture", "employment", or "business" for more targeted results!
"""
        
        # Create context-aware personalized introduction
        response_parts = []
        
        if context_intent == 'acknowledgment':
            response_parts.append(f"You're welcome, {name}! 😊")
            response_parts.append("Here are some additional schemes that might interest you:")
        elif is_follow_up and context_intent == 'more_options':
            response_parts.append(f"Here are some different options for you, {name}! 🔄")
        elif is_follow_up:
            response_parts.append(f"Great question, {name}! Let me help you further.")
        else:
            response_parts.append(f"Hello {name}! 👋")
        
        if context_intent != 'acknowledgment':
            response_parts.append(f"Based on your profile as a {profession} from {state} (Age: {age}), here are relevant government schemes for your query: \"{query}\"\n")
        
        # Add schemes with enhanced information
        for i, scheme in enumerate(schemes[:5], 1):
            scheme_name = scheme.get('scheme_name', 'Government Scheme')
            category = scheme.get('category', 'General')
            scheme_state = scheme.get('state', 'Pan-India')
            objective = scheme.get('objective', 'Benefits for citizens')
            benefits = scheme.get('benefits', 'Various benefits available')
            eligibility = scheme.get('eligibility', 'Check eligibility criteria')
            quality_score = scheme.get('quality_score', 0)
            
            # Clean up the text
            objective_clean = self._clean_text(objective, 200) if objective else "Government initiative for citizen welfare"
            benefits_clean = self._clean_text(benefits, 200) if benefits else "Benefits as per government guidelines"
            eligibility_clean = self._clean_text(eligibility, 150) if eligibility else "Check with local authorities"
            
            # Add quality indicator
            quality_indicator = "🌟" if quality_score >= 75 else "⭐" if quality_score >= 50 else "📋"
            
            response_parts.append(f"""
**{i}. {scheme_name}** {quality_indicator}
📂 Category: {category}
📍 Applicable in: {scheme_state}
🎯 Objective: {objective_clean}
💰 Benefits: {benefits_clean}
✅ Eligibility: {eligibility_clean}
""")
            
            # Add web search enhancement for the first scheme
            if i == 1:
                web_info = self.web_search.enhance_scheme_info(scheme_name)
                if web_info:
                    response_parts.append(web_info)
        
        # Add enhanced next steps
        response_parts.append("\n💡 **Next Steps:**")
        response_parts.append("1. Visit your nearest government office for detailed information")
        response_parts.append("2. Prepare required documents (Aadhar card, income certificate, bank details)")
        response_parts.append("3. Check the official government portal for your state")
        response_parts.append("4. Contact the relevant ministry or department")
        
        if profession in ['farmer', 'student', 'unemployed']:
            response_parts.append(f"5. Look for additional {profession}-specific schemes in your area")
        
        return '\n'.join(response_parts)
    
    def _clean_text(self, text: str, max_length: int = 200) -> str:
        """Clean and truncate text"""
        if not text:
            return ""
        
        # Remove HTML tags
        import re
        text = re.sub(r'<[^>]+>', '', text)
        
        # Remove extra whitespace
        text = ' '.join(text.split())
        
        # Truncate if too long
        if len(text) > max_length:
            text = text[:max_length] + "..."
        
        return text
    
    def get_personalized_recommendations(self, user_profile: Dict, user_query: str, conversation_context: Optional[List[Dict]] = None) -> str:
        """Get personalized scheme recommendations with web search enhancement"""
        try:
            # Analyze conversation context to improve recommendations
            if conversation_context:
                analyzed_context = self._analyze_conversation_context(conversation_context, user_query)
                user_query = analyzed_context.get('enhanced_query', user_query)
            
            # Get relevant schemes from database
            relevant_schemes = self.get_relevant_schemes(user_profile, user_query)
            
            # Create personalized response with conversation awareness
            response = self.create_personalized_response(
                user_profile, 
                relevant_schemes, 
                user_query,
                conversation_context=conversation_context
            )
            
            return response
            
        except Exception as e:
            print(f"Error getting personalized recommendations: {e}")
            return self._fallback_response(user_profile, user_query)
    
    def _analyze_conversation_context(self, conversation_context: List[Dict], current_query: str) -> Dict:
        """Analyze conversation history to enhance current query"""
        if not conversation_context or len(conversation_context) < 2:
            return {'enhanced_query': current_query}
        
        # Get recent user messages to understand context
        recent_user_messages = [
            msg['message'] for msg in conversation_context 
            if msg.get('role') == 'user'
        ][-3:]  # Last 3 user messages
        
        # Get recent assistant responses to avoid repetition
        recent_responses = [
            msg['message'] for msg in conversation_context 
            if msg.get('role') == 'assistant'
        ][-2:]  # Last 2 responses
        
        # Check for follow-up patterns
        follow_up_patterns = {
            'more': ['more', 'additional', 'other', 'else', 'different'],
            'details': ['details', 'explain', 'how', 'process', 'apply', 'eligibility'],
            'similar': ['similar', 'like', 'related', 'same category'],
            'specific': ['specific', 'particular', 'exact', 'which one']
        }
        
        current_lower = current_query.lower()
        intent = 'general'
        
        for pattern_type, keywords in follow_up_patterns.items():
            if any(keyword in current_lower for keyword in keywords):
                intent = pattern_type
                break
        
        # Enhance query based on conversation context
        enhanced_query = current_query
        
        if intent == 'more' and recent_user_messages:
            # User wants more schemes similar to previous query
            previous_topic = recent_user_messages[-2] if len(recent_user_messages) > 1 else recent_user_messages[-1]
            enhanced_query = f"{previous_topic} additional schemes"
        
        elif intent == 'details' and 'scheme' in ' '.join(recent_responses).lower():
            # User wants details about previously mentioned schemes
            enhanced_query = f"eligibility application process {current_query}"
        
        return {
            'enhanced_query': enhanced_query,
            'intent': intent,
            'context_summary': {
                'recent_topics': recent_user_messages,
                'avoid_repetition': len(recent_responses) > 0
            }
        }
    
    def _fallback_response(self, user_profile: Dict, query: str) -> str:
        """Fallback response when there's an error"""
        name = user_profile.get('name', 'there')
        profession = user_profile.get('profession', 'citizen')
        
        return f"""
Hello {name}! 👋

I apologize, but I'm experiencing some technical difficulties right now. 

As a {profession}, you might want to try:
• Visiting your nearest government office
• Checking your state's official government portal
• Contacting your local District Collector's office
• Visiting Common Service Centers (CSCs) in your area

I'll be back to help you soon with personalized scheme recommendations!

{self.web_search.enhance_scheme_info(f"{profession} schemes")}
"""

# For backward compatibility, create an alias
SimplePersonalizedAgent = EnhancedPersonalizedAgent

if __name__ == "__main__":
    # Test the enhanced agent
    agent = EnhancedPersonalizedAgent()
    
    test_profile = {
        'name': 'Test User',
        'profession': 'student',
        'state': 'Delhi',
        'age': 22
    }
    
    response = agent.get_personalized_recommendations(test_profile, "education schemes")
    print("Test Response:")
    print(response)