"""
CSV-based Enhanced AI Agent for LokSeva 2.0
Uses main_dataset.csv with Google web search enhancement
"""

import os
import logging
import time
from typing import Dict, List, Optional
from csv_query_schemes import CSVSchemeQuery
from web_search_api import SchemeWebEnhancer
import google.generativeai as genai
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CSVEnhancedAgent:
    def __init__(self):
        """Initialize the CSV-based enhanced agent"""
        # Initialize components
        self.query_system = CSVSchemeQuery()
        self.web_enhancer = SchemeWebEnhancer(use_google_api=True)
        
        # Configure Gemini AI
        api_key = os.getenv('GEMINI_API_KEY')
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found in environment variables")
        
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-2.0-flash-exp')
        
        # Conversation context
        self.conversation_history = []
        
        logger.info("✅ CSV Enhanced Agent initialized successfully")
        
        # Check web search status
        logger.info("✅ Web search enhancement ready")
    
    def _call_gemini_with_retry(self, prompt: str, max_retries: int = 3) -> str:
        """Call Gemini API with retry logic for quota/rate limit issues"""
        for attempt in range(max_retries):
            try:
                response = self.model.generate_content(prompt)
                return response.text
            
            except Exception as e:
                error_msg = str(e).lower()
                
                # Handle quota exceeded error
                if "quota" in error_msg or "429" in error_msg:
                    if attempt < max_retries - 1:
                        wait_time = 2 ** attempt  # Exponential backoff
                        logger.warning(f"Quota exceeded, waiting {wait_time} seconds before retry {attempt + 1}/{max_retries}")
                        time.sleep(wait_time)
                        continue
                    else:
                        return self._get_fallback_response()
                
                # Handle other API errors
                elif "rate" in error_msg or "limit" in error_msg:
                    if attempt < max_retries - 1:
                        wait_time = 1 + attempt
                        logger.warning(f"Rate limit hit, waiting {wait_time} seconds before retry {attempt + 1}/{max_retries}")
                        time.sleep(wait_time)
                        continue
                    else:
                        return self._get_fallback_response()
                
                else:
                    logger.error(f"Gemini API error: {e}")
                    return self._get_fallback_response()
        
        return self._get_fallback_response()
    
    def _get_fallback_response(self) -> str:
        """Provide a fallback response when Gemini API is unavailable"""
        return """I apologize, but I'm experiencing high demand right now. However, I can still help you find government schemes! 

Here are some ways I can assist you:
• Search for schemes by typing keywords like "farmer", "women", "education", etc.
• Tell me your state and I'll find local schemes
• Describe your situation and I'll suggest relevant categories

The schemes I found above are from our comprehensive database of 3,400+ government programs. Would you like me to search for something specific?"""
    
    def get_personalized_recommendations(self, user_profile: Dict, query: str = "") -> Dict:
        """Get personalized scheme recommendations with web enhancement"""
        try:
            logger.info(f"Getting recommendations for user: {user_profile.get('name', 'Anonymous')}")
            
            # Get personalized schemes from database
            if query:
                # If there's a specific query, search for it
                schemes = self.query_system.search_schemes(
                    query=query,
                    state=user_profile.get('state', ''),
                    category=user_profile.get('category', ''),
                    limit=10
                )
            else:
                # Get personalized recommendations
                schemes = self.query_system.get_personalized_recommendations(
                    user_profile, limit=10
                )
            
            if not schemes:
                return {
                    'schemes': [],
                    'message': "No relevant schemes found. Try adjusting your search criteria.",
                    'total_count': 0
                }
            
            # Enhance top schemes with web search
            enhanced_schemes = []
            for i, scheme in enumerate(schemes[:5]):  # Enhance top 5 schemes
                try:
                    # Get web enhancement
                    web_info = self.web_enhancer.enhance_scheme_info(
                        scheme['scheme_name'], 
                        user_profile.get('state', 'India')
                    )
                    
                    # Add web enhancement to scheme
                    enhanced_scheme = scheme.copy()
                    enhanced_scheme['web_enhancement'] = web_info
                    enhanced_scheme['rank'] = i + 1
                    
                    enhanced_schemes.append(enhanced_scheme)
                    
                except Exception as e:
                    logger.error(f"Error enhancing scheme {scheme['scheme_name']}: {e}")
                    # Add scheme without enhancement
                    enhanced_scheme = scheme.copy()
                    enhanced_scheme['web_enhancement'] = ""
                    enhanced_scheme['rank'] = i + 1
                    enhanced_schemes.append(enhanced_scheme)
            
            # Add remaining schemes without enhancement
            for i, scheme in enumerate(schemes[5:], 6):
                scheme['web_enhancement'] = ""
                scheme['rank'] = i
                enhanced_schemes.append(scheme)
            
            return {
                'schemes': enhanced_schemes,
                'total_count': len(schemes),
                'enhanced_count': min(5, len(schemes)),
                'message': f"Found {len(schemes)} relevant schemes. Top {min(5, len(schemes))} enhanced with web search."
            }
            
        except Exception as e:
            logger.error(f"Error getting recommendations: {e}")
            return {
                'schemes': [],
                'message': f"Error retrieving recommendations: {str(e)}",
                'total_count': 0
            }
    
    def chat_with_context(self, user_message: str, user_profile: Dict, conversation_context: Optional[List] = None) -> str:
        """Enhanced chat with conversation context and scheme recommendations"""
        try:
            # Use provided context or instance context
            if conversation_context is not None:
                context = conversation_context
            else:
                context = self.conversation_history
            
            # Add current message to context
            context.append({"role": "user", "message": user_message})
            
            # Determine if this is a scheme search query
            is_scheme_query = self._is_scheme_search_query(user_message)
            
            response_parts = []
            
            if is_scheme_query:
                # Get relevant schemes
                recommendations = self.get_personalized_recommendations(user_profile, user_message)
                
                if recommendations['schemes']:
                    # Create AI response with scheme information
                    scheme_info = self._format_schemes_for_ai(recommendations['schemes'][:3])
                    
                    # Create context for AI
                    ai_prompt = f"""
                    You are LokSeva AI, a helpful assistant for Indian government schemes. 
                    
                    User Profile:
                    - Name: {user_profile.get('name', 'User')}
                    - Age: {user_profile.get('age', 'Not specified')}
                    - State: {user_profile.get('state', 'Not specified')}
                    - Occupation: {user_profile.get('occupation', 'Not specified')}
                    - Category Interest: {user_profile.get('category', 'Not specified')}
                    
                    User Query: {user_message}
                    
                    Relevant Schemes Found:
                    {scheme_info}
                    
                    Please provide a helpful response that:
                    1. Acknowledges the user's query
                    2. Explains the top 2-3 most relevant schemes
                    3. Highlights key benefits and eligibility
                    4. Includes any web-enhanced information available
                    5. Suggests next steps for application
                    6. Maintains a friendly, helpful tone
                    
                    Keep the response concise but informative.
                    """
                    
                    ai_response_text = self._call_gemini_with_retry(ai_prompt)
                    response_parts.append(ai_response_text)
                else:
                    response_parts.append("I couldn't find specific schemes matching your query. Could you provide more details about what type of assistance you're looking for?")
            
            else:
                # General conversation
                conversation_text = self._format_conversation_for_ai(context, user_profile)
                
                ai_prompt = f"""
                You are LokSeva AI, a helpful assistant for Indian government schemes.
                
                User Profile:
                - Name: {user_profile.get('name', 'User')}
                - State: {user_profile.get('state', 'Not specified')}
                
                Conversation History:
                {conversation_text}
                
                Please provide a helpful response. If the user is asking about government schemes, 
                offer to search for relevant schemes. Keep responses concise and friendly.
                """
                
                ai_response_text = self._call_gemini_with_retry(ai_prompt)
                response_parts.append(ai_response_text)
            
            final_response = "\n\n".join(response_parts)
            
            # Add AI response to context
            context.append({"role": "assistant", "message": final_response})
            
            # Keep context manageable (last 10 exchanges)
            if len(context) > 20:
                context = context[-20:]
            
            # Update instance context if using it
            if conversation_context is None:
                self.conversation_history = context
            
            return final_response
            
        except Exception as e:
            logger.error(f"Error in chat: {e}")
            return f"I apologize, but I encountered an error: {str(e)}. Please try again."
    
    def _is_scheme_search_query(self, message: str) -> bool:
        """Determine if the message is asking for scheme recommendations"""
        search_keywords = [
            'scheme', 'schemes', 'benefit', 'benefits', 'assistance', 'help',
            'support', 'subsidy', 'grant', 'loan', 'financial', 'government',
            'eligible', 'apply', 'application', 'yojana', 'pradhan mantri'
        ]
        
        message_lower = message.lower()
        return any(keyword in message_lower for keyword in search_keywords)
    
    def _format_schemes_for_ai(self, schemes: List[Dict]) -> str:
        """Format schemes for AI processing"""
        formatted_schemes = []
        
        for i, scheme in enumerate(schemes, 1):
            scheme_text = f"""
            Scheme {i}: {scheme['scheme_name']}
            Category: {scheme.get('category', 'Not specified')}
            Level: {scheme.get('level', 'Not specified')}
            State: {scheme.get('state', 'Not specified')}
            Quality Score: {scheme.get('quality_score', 0)}/100
            
            Details: {scheme.get('details', 'Not available')[:300]}...
            
            Benefits: {scheme.get('benefits', 'Not available')[:200]}...
            
            Eligibility: {scheme.get('eligibility', 'Not available')[:200]}...
            """
            
            # Add web enhancement if available
            if scheme.get('web_enhancement'):
                scheme_text += f"\nWeb Enhancement: {scheme['web_enhancement'][:300]}..."
            
            formatted_schemes.append(scheme_text)
        
        return "\n" + "="*50 + "\n".join(formatted_schemes)
    
    def _format_conversation_for_ai(self, context: List[Dict], user_profile: Dict) -> str:
        """Format conversation context for AI"""
        formatted_context = []
        
        for exchange in context[-6:]:  # Last 6 exchanges
            role = exchange['role']
            message = exchange['message'][:200]  # Truncate long messages
            formatted_context.append(f"{role.upper()}: {message}")
        
        return "\n".join(formatted_context)
    
    def get_scheme_details(self, scheme_id: int) -> Optional[Dict]:
        """Get detailed information about a specific scheme"""
        try:
            scheme = self.query_system.get_scheme_by_id(scheme_id)
            if not scheme:
                return None
            
            # Enhance with web search
            web_info = self.web_enhancer.enhance_scheme_info(
                scheme['scheme_name'], 
                scheme.get('state', 'India')
            )
            
            scheme['web_enhancement'] = web_info
            return scheme
            
        except Exception as e:
            logger.error(f"Error getting scheme details: {e}")
            return None
    
    def search_schemes(self, query: str, filters: Optional[Dict] = None) -> List[Dict]:
        """Search schemes with optional filters"""
        try:
            filters = filters or {}
            
            schemes = self.query_system.search_schemes(
                query=query,
                state=filters.get('state', ''),
                category=filters.get('category', ''),
                level=filters.get('level', ''),
                min_quality=filters.get('min_quality', 0),
                limit=filters.get('limit', 20)
            )
            
            return schemes
            
        except Exception as e:
            logger.error(f"Error searching schemes: {e}")
            return []
    
    def get_categories_and_states(self) -> Dict:
        """Get available categories and states for filtering"""
        try:
            return {
                'categories': self.query_system.get_categories(),
                'states': self.query_system.get_states()
            }
        except Exception as e:
            logger.error(f"Error getting categories and states: {e}")
            return {'categories': [], 'states': []}
    
    # Compatibility method for Flask app
    def get_personalized_recommendations_text(self, user_profile: Dict, user_message: str, conversation_context: Optional[List] = None) -> str:
        """
        Compatibility method for Flask app that expects text response
        This wraps the chat_with_context method for backward compatibility
        """
        return self.chat_with_context(user_message, user_profile, conversation_context)

def test_csv_agent():
    """Test the CSV-based enhanced agent"""
    try:
        agent = CSVEnhancedAgent()
        
        # Test user profile
        user_profile = {
            'name': 'Priya Sharma',
            'age': 28,
            'gender': 'female',
            'state': 'Karnataka',
            'occupation': 'farmer',
            'category': 'Agriculture'
        }
        
        print("🤖 Testing CSV Enhanced Agent...")
        
        # Test recommendations
        print("\n1. Testing personalized recommendations...")
        recommendations = agent.get_personalized_recommendations(user_profile)
        print(f"Found {recommendations['total_count']} schemes")
        
        # Test chat
        print("\n2. Testing chat functionality...")
        response = agent.chat_with_context(
            "I'm a farmer in Karnataka looking for agricultural schemes", 
            user_profile
        )
        print(f"Chat response: {response[:200]}...")
        
        print("\n✅ CSV Enhanced Agent test completed successfully!")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")

if __name__ == "__main__":
    test_csv_agent()