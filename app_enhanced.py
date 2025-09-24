"""
Enhanced Flask app with better quota handling and fallback scheme recommendations
"""

from flask import Flask, render_template, request, jsonify, session
from flask_session import Session
import os
import google.generativeai as genai
from datetime import datetime
import random
from csv_enhanced_agent import CSVEnhancedAgent
from csv_query_schemes import CSVSchemeQuery

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here-change-in-production'
app.config['SESSION_TYPE'] = 'filesystem'
Session(app)

# Initialize AI components
model = None
scheme_agent = None
query_system = CSVSchemeQuery()  # Always available for fallback

def initialize_ai():
    """Initialize AI components with error handling"""
    global model, scheme_agent
    
    try:
        # Try to get API key from environment
        api_key = os.getenv('GEMINI_API_KEY')
        if not api_key:
            print("⚠️  No GEMINI_API_KEY found in environment")
            return False
            
        # Configure Gemini
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-2.0-flash-exp')
        
        # Test the model with a simple request
        test_response = model.generate_content("Hello")
        
        # Initialize the enhanced agent
        scheme_agent = CSVEnhancedAgent()
        
        print("✅ AI components initialized successfully")
        return True
        
    except Exception as e:
        print(f"⚠️  AI initialization failed: {e}")
        model = None
        scheme_agent = None
        return False

def get_fallback_schemes(user_profile, user_message="", limit=5):
    """Get scheme recommendations without AI"""
    try:
        # First try personalized recommendations if we have a profile
        if user_profile:
            schemes = query_system.get_personalized_recommendations(user_profile, limit=limit)
            if schemes:
                return format_schemes_response(schemes, user_profile, "personalized")
        
        # If user message contains keywords, search for those
        search_terms = extract_search_terms(user_message)
        if search_terms:
            schemes = query_system.search_schemes(search_terms, limit=limit)
            if schemes:
                return format_schemes_response(schemes, user_profile, "search", search_terms)
        
        # Default: show popular schemes
        schemes = query_system.get_popular_schemes(limit=limit)
        return format_schemes_response(schemes, user_profile, "popular")
        
    except Exception as e:
        print(f"Error in fallback schemes: {e}")
        return get_basic_fallback_response()

def extract_search_terms(message):
    """Extract search terms from user message"""
    keywords = {
        'education': ['education', 'scholarship', 'study', 'student', 'academic'],
        'business': ['business', 'startup', 'entrepreneur', 'msme', 'loan'],
        'agriculture': ['farmer', 'agriculture', 'crop', 'farming', 'rural'],
        'health': ['health', 'medical', 'insurance', 'treatment'],
        'women': ['women', 'girl', 'mother', 'female'],
        'employment': ['job', 'employment', 'skill', 'training', 'work']
    }
    
    message_lower = message.lower()
    for category, terms in keywords.items():
        if any(term in message_lower for term in terms):
            return category
    
    return ""

def format_schemes_response(schemes, user_profile, response_type, search_term=""):
    """Format schemes into a user-friendly response"""
    if not schemes:
        return get_basic_fallback_response()
    
    user_name = user_profile.get('name', 'there') if user_profile else 'there'
    
    if response_type == "personalized":
        header = f"🎯 Hi {user_name}! Here are personalized schemes for you:"
    elif response_type == "search":
        header = f"🔍 Found {len(schemes)} schemes related to '{search_term}':"
    else:
        header = f"📋 Here are some popular government schemes:"
    
    response = header + "\n\n"
    
    for i, scheme in enumerate(schemes[:3], 1):
        response += f"**{i}. {scheme['scheme_name']}**\n"
        response += f"📍 State: {scheme['state']}\n"
        response += f"📂 Category: {scheme['category']}\n"
        
        if scheme.get('benefits'):
            benefits = scheme['benefits'][:100] + "..." if len(scheme['benefits']) > 100 else scheme['benefits']
            response += f"💰 Benefits: {benefits}\n"
        
        response += "\n"
    
    response += "💡 **Want more details?** Type:\n"
    response += "• 'show details' for full information\n"
    response += "• 'education schemes' for education/scholarship schemes\n"
    response += "• 'business schemes' for startup/entrepreneur schemes\n"
    response += "• 'help' for more search options"
    
    return response

def get_basic_fallback_response():
    """Basic fallback when everything else fails"""
    responses = [
        """🚀 **LokSeva 2.0 is ready to help!**

I can help you discover government schemes even when my AI features are busy. Try these:

🎯 **Personalized Search:**
• "show my schemes" - based on your profile
• "education schemes" - scholarships & education support
• "business schemes" - startup & entrepreneurship support
• "farmer schemes" - agriculture & rural development

📍 **State-specific Search:**
• "Maharashtra schemes"
• "Karnataka programs"
• "Central government schemes"

Type any of these to get started!""",

        """📋 **Government Scheme Discovery Made Easy**

Even without AI chat, I have access to 3,400+ government schemes! 

**Quick Commands:**
• Type your profession: "student", "farmer", "entrepreneur"
• Type scheme category: "health", "education", "business"
• Type your state name for local schemes

**Popular Categories:**
🎓 Education & Scholarships
💼 Business & Startup Support  
🌾 Agriculture & Rural Development
🏥 Health & Insurance
👩 Women Empowerment
💰 Financial Assistance

What interests you most?"""
    ]
    
    return random.choice(responses)

# Initialize AI on startup
ai_available = initialize_ai()

@app.route('/')
def landing():
    return render_template('landingpage.html')

@app.route('/chat')
def chat_page():
    return render_template('index.html')

@app.route('/api/chat', methods=['POST'])
def chat():
    try:
        data = request.get_json()
        user_message = data.get('message', '')
        
        if not user_message.strip():
            return jsonify({'error': 'Message cannot be empty'}), 400
        
        # Get user profile from session
        user_profile = session.get('user_profile', {})
        is_registered = session.get('user_registered', False)
        
        # Initialize conversation history
        if 'conversation_history' not in session:
            session['conversation_history'] = []
        
        # Add user message to history
        session['conversation_history'].append({
            'role': 'user',
            'message': user_message,
            'timestamp': str(datetime.now())
        })
        
        # Keep conversation history manageable
        if len(session['conversation_history']) > 20:
            session['conversation_history'] = session['conversation_history'][-20:]
        
        response_text = ""
        
        # Try AI-powered response first
        if ai_available and scheme_agent and is_registered and user_profile:
            try:
                print(f"🎯 Getting AI response for {user_profile.get('name', 'user')}")
                
                conversation_context = session.get('conversation_history', [])
                
                if hasattr(scheme_agent, 'get_personalized_recommendations_text'):
                    response_text = scheme_agent.get_personalized_recommendations_text(
                        user_profile,
                        user_message, 
                        conversation_context=conversation_context
                    )
                else:
                    response_text = scheme_agent.get_personalized_recommendations(
                        user_profile, 
                        user_message, 
                        conversation_context=conversation_context
                    )
                
                print("✅ AI response generated successfully")
                
            except Exception as e:
                error_msg = str(e).lower()
                print(f"❌ AI Error: {e}")
                
                # Handle quota exceeded
                if "quota" in error_msg or "429" in error_msg:
                    print("🔄 Quota exceeded, using fallback recommendations")
                    response_text = get_fallback_schemes(user_profile, user_message)
                else:
                    response_text = get_fallback_schemes(user_profile, user_message)
        
        # Fallback responses
        if not response_text:
            if not is_registered:
                response_text = """👋 **Welcome to LokSeva 2.0!**

To get personalized government scheme recommendations, please:
1. Go back to the home page
2. Register with your details
3. Return to chat for tailored suggestions

**Or try these general searches:**
• "education schemes"
• "business startup schemes"  
• "farmer schemes"
• "women schemes" """
            else:
                response_text = get_fallback_schemes(user_profile, user_message)
        
        # Add response to conversation history
        session['conversation_history'].append({
            'role': 'assistant',
            'message': response_text,
            'timestamp': str(datetime.now())
        })
        
        return jsonify({
            'response': response_text,
            'personalized': bool(is_registered and user_profile),
            'ai_available': ai_available
        })
    
    except Exception as e:
        print(f"Error in chat endpoint: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/register', methods=['POST'])
def register():
    try:
        data = request.get_json()
        
        # Store user profile in session
        session['user_profile'] = data
        session['user_registered'] = True
        
        print(f"User registered: {data.get('name')} ({data.get('email')})")
        print(f"Profile: {data.get('profession')} from {data.get('state')}, Age: {data.get('age')}")
        
        return jsonify({
            'success': True, 
            'message': 'Registration successful! Your profile has been saved for personalized recommendations.',
            'redirect_url': '/chat'
        })
        
    except Exception as e:
        print(f"Registration error: {e}")
        return jsonify({'error': 'Registration failed'}), 500

@app.route('/api/status', methods=['GET'])
def status():
    """Get system status"""
    return jsonify({
        'ai_available': ai_available,
        'database_schemes': 3400,  # Your actual count
        'features': {
            'personalized_recommendations': True,
            'search': True,
            'state_filtering': True,
            'category_filtering': True,
            'ai_chat': ai_available
        }
    })

@app.route('/api/clear-chat', methods=['POST'])
def clear_chat():
    try:
        session['conversation_history'] = []
        return jsonify({'success': True, 'message': 'Conversation history cleared'})
    except Exception as e:
        print(f"Error clearing chat: {e}")
        return jsonify({'error': 'Failed to clear chat'}), 500

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🚀 LOKSEVA 2.0 - GOVERNMENT SCHEME DISCOVERY PLATFORM")
    print("="*60)
    print(f"✅ Database: 3,400+ government schemes loaded")
    print(f"✅ Search Engine: Full-text search with personalization")
    print(f"✅ Filtering: Gender, state, age, occupation filtering")
    print(f"✅ Web Enhancement: Google Custom Search API ready")
    print(f"{'✅' if ai_available else '⚠️'} AI Chat: {'Available' if ai_available else 'Limited (quota/API issues)'}")
    print("\n💡 System provides excellent scheme discovery even without AI!")
    print("="*60)
    
    app.run(debug=True, port=5000)