from flask import Flask, render_template, request, jsonify, session
import subprocess
import sys
import os
import json
from datetime import datetime

# Try to import CSV Enhanced Agent
try:
    from csv_enhanced_agent import CSVEnhancedAgent as SimplePersonalizedAgent
    PERSONALIZATION_AVAILABLE = True
    print("✅ CSV Enhanced personalization agent loaded successfully")
except ImportError as e:
    print(f"⚠️ CSV Enhanced personalization agent not available: {e}")
    # Fallback to enhanced agent
    try:
        from enhanced_simple_agent import EnhancedPersonalizedAgent as SimplePersonalizedAgent
        PERSONALIZATION_AVAILABLE = True
        print("✅ Fallback to enhanced personalization agent")
    except ImportError:
        # Fallback to simple agent
        try:
            from simple_agent import SimplePersonalizedAgent
            PERSONALIZATION_AVAILABLE = True
            print("✅ Fallback to simple personalization agent")
        except ImportError:
            print(f"⚠️ No personalization agent available")
            PERSONALIZATION_AVAILABLE = False

# Try to import GeminiChat from Node.js module
try:
    # For now, we'll keep the original Python implementation
    # You can later create a Python version of the GeminiChat class
    from dotenv import load_dotenv
    import google.generativeai as genai
    
    # Load environment variables
    load_dotenv()
    
    # Configure Gemini
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    if GEMINI_API_KEY:
        genai.configure(api_key=GEMINI_API_KEY)
        model = genai.GenerativeModel('gemini-2.0-flash-exp')
    else:
        model = None
        print("Warning: GEMINI_API_KEY not found in environment variables")
        
except ImportError as e:
    print(f"Import error: {e}")
    model = None

app = Flask(__name__)
app.secret_key = os.getenv('FLASK_SECRET_KEY', 'dev-secret-key-change-in-production')  # For session management

# Initialize the Enhanced Personalized Agent
if PERSONALIZATION_AVAILABLE:
    try:
        # Try CSV database first, then fallback to enhanced, then original
        csv_db_path = os.path.join(os.path.dirname(__file__), 'csv_schemes.db')
        enhanced_db_path = os.path.join(os.path.dirname(__file__), 'enhanced_schemes.db')
        original_db_path = os.path.join(os.path.dirname(__file__), 'schemes_database.db')
        
        if os.path.exists(csv_db_path):
            scheme_agent = SimplePersonalizedAgent()
            print(f"✅ CSV scheme agent initialized with database: {csv_db_path}")
        elif os.path.exists(enhanced_db_path):
            scheme_agent = SimplePersonalizedAgent()
            print(f"✅ Enhanced scheme agent initialized with database: {enhanced_db_path}")
        elif os.path.exists(original_db_path):
            scheme_agent = SimplePersonalizedAgent()
            print(f"✅ Scheme agent initialized with fallback database: {original_db_path}")
        else:
            print(f"⚠️ No scheme database found")
            scheme_agent = None
    except Exception as e:
        print(f"⚠️ Failed to initialize scheme agent: {e}")
        scheme_agent = None
else:
    scheme_agent = None

@app.route('/')
def landing():
    return render_template('landingpage.html')

@app.route('/chat')
def chat_page():
    return render_template('index.html')

@app.route('/api/user-profile', methods=['GET'])
def get_user_profile():
    """Get current user profile from session"""
    user_profile = session.get('user_profile', {})
    is_registered = session.get('user_registered', False)
    
    if is_registered and user_profile:
        return jsonify({
            'registered': True,
            'profile': {
                'name': user_profile.get('name', ''),
                'profession': user_profile.get('profession', ''),
                'state': user_profile.get('state', ''),
                'age': user_profile.get('age', ''),
                'city': user_profile.get('city', ''),
                'income': user_profile.get('income', '')
            }
        })
    else:
        return jsonify({
            'registered': False,
            'message': 'Please register to get personalized recommendations'
        })

@app.route('/api/register', methods=['POST'])
def register():
    try:
        data = request.get_json()
        
        # Store user profile in session for personalized recommendations
        session['user_profile'] = data
        session['user_registered'] = True
        
        # Log the registration data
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
        
        # Initialize or get conversation history
        if 'conversation_history' not in session:
            session['conversation_history'] = []
        
        # Add user message to conversation history
        session['conversation_history'].append({
            'role': 'user',
            'message': user_message,
            'timestamp': str(datetime.now())
        })
        
        # Keep only last 10 messages to avoid session bloat
        if len(session['conversation_history']) > 20:  # 10 pairs of user/assistant messages
            session['conversation_history'] = session['conversation_history'][-20:]
        
        # Use personalized scheme agent if available and user is registered
        if scheme_agent and is_registered and user_profile:
            try:
                print(f"🎯 Getting personalized recommendations for {user_profile.get('name', 'user')}")
                
                # Get conversation context
                conversation_context = session.get('conversation_history', [])
                
                # Try the new CSV agent method first, fallback to old method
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
                
                # Add assistant response to conversation history
                session['conversation_history'].append({
                    'role': 'assistant',
                    'message': response_text,
                    'timestamp': str(datetime.now())
                })
                
                return jsonify({
                    'response': response_text,
                    'personalized': True,
                    'user_profile': {
                        'name': user_profile.get('name', ''),
                        'profession': user_profile.get('profession', ''),
                        'state': user_profile.get('state', '')
                    }
                })
            except Exception as e:
                print(f"Error with personalized recommendations: {e}")
                # Fall through to generic responses
        
        # Generic responses when personalization is not available
        if model is None:
            # Simple fallback responses when API key is not available
            fallback_responses = [
                "This scheme provides **financial support** to students and young professionals.",
                "You can apply *online* at the **official portal** for your state.",
                "This scheme is designed to help farmers increase **productivity** and income.",
                "Please visit your nearest government office for more details.",
                "The application deadline is typically at the end of each quarter.",
                "Documents required include Aadhar card, income certificate, and bank details."
            ]
            
            if not is_registered:
                fallback_responses.insert(0, "👋 Welcome to LokSeva AI! For personalized scheme recommendations, please register first by going back to the home page.")
            
            import random
            response_text = random.choice(fallback_responses)
        else:
            # Create a context-aware prompt for government schemes
            context_prompt = f"""You are LokSeva AI, an intelligent assistant that helps Indian citizens discover and understand government schemes, policies, and initiatives. 

User question: {user_message}

Please provide a helpful, accurate response about government schemes, policies, or benefits. If the question is not related to government schemes, gently redirect the conversation back to government-related topics while still being helpful."""

            try:
                response = model.generate_content(context_prompt)
                response_text = response.text
            except Exception as e:
                error_msg = str(e).lower()
                print(f"Gemini API error: {e}")
                
                if "quota" in error_msg or "429" in error_msg:
                    response_text = """I'm experiencing high demand right now due to API quota limits. 

🚀 **Here's how I can still help you:**
• Search for specific schemes by typing keywords like "farmer", "student", "women"
• Tell me your state and profession for targeted recommendations  
• Ask about eligibility criteria for any government program

Our database contains 3,400+ government schemes that I can search through even when my AI features are limited. What would you like to explore?"""
                else:
                    response_text = "I'm having trouble connecting to my knowledge base right now. Please try again in a moment, or visit your nearest government office for assistance."
        
        return jsonify({
            'response': response_text,
            'personalized': False
        })
    
    except Exception as e:
        print(f"Error in chat endpoint: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/clear-chat', methods=['POST'])
def clear_chat():
    """Clear conversation history"""
    try:
        session['conversation_history'] = []
        return jsonify({'success': True, 'message': 'Conversation history cleared'})
    except Exception as e:
        print(f"Error clearing chat: {e}")
        return jsonify({'error': 'Failed to clear chat'}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)