"""
Simple Personalized Scheme Recommendation System
Integrates user profile with government schemes database without heavy dependencies
Includes data cleaning and quality control for better user experience
"""

import os
import sqlite3
from typing import List, Dict, Optional
from pathlib import Path
from database.query_schemes import SchemeSearcher
from data_cleaner import SchemeDataCleaner


class SimplePersonalizedAgent:
    """Simple AI agent that provides personalized government scheme recommendations"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.searcher = SchemeSearcher(db_path)
        self.cleaner = SchemeDataCleaner()  # Initialize data cleaner
    
    def get_relevant_schemes(self, user_profile: Dict, query: str = "", limit: int = 8) -> List[Dict]:
        """Get schemes relevant to user profile and query"""
        relevant_schemes = []
        
        # Get profession-based schemes
        profession = user_profile.get('profession', '').lower()
        profession_keywords = {
            'student': ['education', 'scholarship', 'student', 'merit'],
            'farmer': ['agriculture', 'farmer', 'farming', 'crop', 'subsidy'],
            'unemployed': ['employment', 'job', 'skill', 'training', 'unemployment'],
            'self_employed': ['business', 'entrepreneur', 'msme', 'startup'],
            'daily_wage_worker': ['labor', 'worker', 'employment', 'wage'],
            'business_owner': ['business', 'msme', 'entrepreneur', 'industry'],
            'housewife': ['women', 'self employment', 'skill', 'empowerment'],
            'retired': ['senior', 'pension', 'elderly', 'citizen'],
            'government_employee': ['employee', 'government', 'service'],
            'private_employee': ['employee', 'private', 'job'],
        }
        
        # Search by profession keywords first
        if profession in profession_keywords:
            for keyword in profession_keywords[profession][:3]:  # Top 3 keywords
                try:
                    schemes = self.searcher.search_schemes(keyword, limit=3)
                    relevant_schemes.extend(schemes)
                except Exception as e:
                    print(f"Error searching schemes for {keyword}: {e}")
        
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
                # Only search if query is meaningful (not just punctuation)
                clean_query = ''.join(c for c in query if c.isalnum() or c.isspace()).strip()
                if len(clean_query) >= 2:  # Only search if we have at least 2 characters
                    query_schemes = self.searcher.search_schemes(query, limit=3)
                    relevant_schemes.extend(query_schemes)
                else:
                    print(f"Query too short or invalid after cleaning: '{query}' -> '{clean_query}'")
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
        """Create a personalized response based on user profile and schemes"""
        name = user_profile.get('name', 'there')
        profession = user_profile.get('profession', 'citizen')
        state = user_profile.get('state', 'India')
        age = user_profile.get('age', 'N/A')
        income = user_profile.get('income', 'N/A')
        
        # Analyze conversation context for personalization
        is_follow_up = False
        avoid_repetition = False
        context_intent = 'general'
        
        if conversation_context and len(conversation_context) > 2:
            recent_queries = [msg['message'] for msg in conversation_context if msg.get('role') == 'user'][-3:]
            recent_responses = [msg['message'] for msg in conversation_context if msg.get('role') == 'assistant'][-2:]
            
            is_follow_up = len(recent_queries) > 1
            avoid_repetition = len(recent_responses) > 0
            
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
"""
            
            # Standard no-results response with conversation awareness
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
        
        # Add schemes with personalized context
        for i, scheme in enumerate(schemes[:5], 1):
            title = scheme.get('title', 'Government Scheme')
            category = scheme.get('category', 'General')
            scheme_state = scheme.get('state', 'Pan-India')
            objective = scheme.get('objective', 'Benefits for citizens')
            benefits = scheme.get('benefits', 'Various benefits available')
            eligibility = scheme.get('eligibility', 'Check eligibility criteria')
            
            # Clean up the text (remove HTML tags and truncate)
            objective_clean = self._clean_text(objective, 200)
            benefits_clean = self._clean_text(benefits, 200)
            eligibility_clean = self._clean_text(eligibility, 150)
            
            response_parts.append(f"""
**{i}. {title}**
📂 Category: {category}
📍 Applicable in: {scheme_state}
🎯 Objective: {objective_clean}
💰 Benefits: {benefits_clean}
✅ Eligibility: {eligibility_clean}
""")
        
        # Add next steps
        response_parts.append("\n💡 **Next Steps:**")
        response_parts.append("1. Visit your nearest government office for detailed information")
        response_parts.append("2. Prepare required documents (Aadhar card, income certificate, bank details)")
        response_parts.append("3. Check the official government portal for your state")
        response_parts.append("4. Contact the relevant ministry or department")
        
        if profession in ['farmer', 'student', 'unemployed']:
            response_parts.append(f"5. Look for additional {profession}-specific schemes in your area")
        
        response_parts.append(f"\n🌟 **Tip:** As a {profession}, you might also be eligible for profession-specific schemes. Try asking me about \"{profession} benefits\" or \"{profession} subsidies\"!")
        
        return "\n".join(response_parts)
    
    def _clean_text(self, text: str, max_length: int) -> str:
        """Clean and truncate text"""
        if not text:
            return "Information not available"
        
        # Remove common HTML-like artifacts
        text = text.replace('<b>', '').replace('</b>', '')
        text = text.replace('&amp;', '&')
        text = text.replace('â€¢', '•')
        text = text.replace('\n', ' ')
        text = ' '.join(text.split())  # Remove extra whitespace
        
        if len(text) > max_length:
            text = text[:max_length] + "..."
        
        return text
    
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
    
    def get_personalized_recommendations(self, user_profile: Dict, user_query: str, conversation_context: Optional[List[Dict]] = None) -> str:
        """Get personalized scheme recommendations based on user profile, query, and conversation context"""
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
    
    def _fallback_response(self, user_profile: Dict, query: str) -> str:
        """Fallback response when there's an error"""
        name = user_profile.get('name', 'there')
        profession = user_profile.get('profession', 'citizen')
        
        return f"""
Hello {name}! 👋

I'm having some technical difficulties accessing the schemes database right now, but I'm here to help!

As a {profession}, here are some general recommendations:

🎯 **Government Resources:**
- Visit your state government's official portal
- Check the MyGov.in website for central schemes
- Visit your nearest Common Service Center (CSC)
- Contact your local government office

💡 **Common Scheme Categories:**
- Education and Scholarships
- Employment and Skill Development  
- Agriculture and Farming Support
- Business and Entrepreneurship
- Women Empowerment
- Senior Citizen Welfare

Please try asking me again in a moment, or contact your local government office for immediate assistance with "{query}".
"""


# Test the simple agent
if __name__ == "__main__":
    db_path = "schemes_database.db"
    
    if not Path(db_path).exists():
        print(f"Database not found: {db_path}")
        exit(1)
    
    agent = SimplePersonalizedAgent(db_path)
    
    sample_profile = {
        'name': 'Priya Sharma',
        'age': '25',
        'gender': 'female',
        'profession': 'student',
        'state': 'delhi',
        'city': 'new_delhi',
        'income': 'below_100000'
    }
    
    test_query = "I need help with education scholarships"
    
    print("=== Testing Simple Personalized Agent ===")
    response = agent.get_personalized_recommendations(sample_profile, test_query)
    print(response)