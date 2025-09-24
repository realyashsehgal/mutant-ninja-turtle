"""
API Quota Management and Testing Script for LokSeva 2.0
Helps monitor and manage Gemini API usage
"""

import os
import time
from dotenv import load_dotenv
import google.generativeai as genai

# Load environment variables
load_dotenv()

def test_gemini_api():
    """Test if Gemini API is working and check quota status"""
    
    api_key = os.getenv('GEMINI_API_KEY')
    if not api_key:
        print("❌ GEMINI_API_KEY not found in .env file")
        print("Please add your API key to the .env file:")
        print("GEMINI_API_KEY=your_new_api_key_here")
        return False
    
    try:
        # Configure Gemini
        genai.configure(api_key=api_key)
        
        # Test with Gemini 2.0 Flash Experimental
        model = genai.GenerativeModel('gemini-2.0-flash-exp')
        
        print("🧪 Testing Gemini 2.0 Flash Experimental...")
        test_prompt = "Hello, please respond with 'API working correctly' if you can read this."
        
        response = model.generate_content(test_prompt)
        
        if response.text:
            print("✅ Gemini 2.0 Flash Experimental API is working!")
            print(f"Response: {response.text}")
            return True
        else:
            print("⚠️ API responded but with no text")
            return False
            
    except Exception as e:
        error_msg = str(e)
        print(f"❌ API Error: {error_msg}")
        
        if "quota" in error_msg.lower() or "429" in error_msg:
            print("\n📊 QUOTA EXCEEDED DETECTED")
            print("Solutions:")
            print("1. Wait for quota reset (usually 24 hours)")
            print("2. Upgrade to paid plan at https://ai.google.dev/pricing")
            print("3. Get a new API key from https://makersuite.google.com/app/apikey")
            print("4. The app will use fallback responses until quota resets")
            
        elif "401" in error_msg or "authentication" in error_msg.lower():
            print("\n🔑 AUTHENTICATION ERROR")
            print("Your API key may be invalid or expired")
            print("Get a new API key from: https://makersuite.google.com/app/apikey")
            
        elif "rate" in error_msg.lower() or "limit" in error_msg.lower():
            print("\n⏱️ RATE LIMIT HIT")
            print("Too many requests too quickly - the app will automatically retry")
            
        return False

def show_api_info():
    """Show information about Gemini API models and limits"""
    print("\n📋 GEMINI API INFORMATION")
    print("=" * 50)
    print("Current Model: gemini-2.0-flash-exp")
    print("Benefits of 2.0 Flash:")
    print("• Faster response times")
    print("• Better reasoning capabilities") 
    print("• Higher rate limits")
    print("• Improved multilingual support")
    print("\nFree Tier Limits:")
    print("• 15 requests per minute")
    print("• 1,500 requests per day")
    print("• 1 million tokens per minute")
    print("\nUpgrade for higher limits:")
    print("• https://ai.google.dev/pricing")

def check_fallback_system():
    """Test the fallback system when API is unavailable"""
    print("\n🔄 TESTING FALLBACK SYSTEM")
    print("=" * 50)
    
    try:
        from csv_enhanced_agent import CSVEnhancedAgent
        
        # Create agent
        agent = CSVEnhancedAgent()
        
        # Test fallback response
        fallback = agent._get_fallback_response()
        print("✅ Fallback system working:")
        print(fallback[:100] + "...")
        
        # Test database search (works without API)
        from csv_query_schemes import CSVSchemeQuery
        query_system = CSVSchemeQuery()
        
        schemes = query_system.search_schemes("education", limit=3)
        print(f"\n✅ Database search working: Found {len(schemes)} schemes")
        
        print("\n🎯 SYSTEM STATUS: Even without API, users can:")
        print("• Search through 3,400+ schemes")
        print("• Get personalized recommendations")
        print("• Access web-enhanced information")
        print("• Receive structured fallback responses")
        
    except Exception as e:
        print(f"❌ Fallback system error: {e}")

def main():
    """Main function to run all tests"""
    print("🚀 LOKSEVA 2.0 - API QUOTA MANAGEMENT")
    print("=" * 50)
    
    # Test API
    api_working = test_gemini_api()
    
    # Show API info
    show_api_info()
    
    # Test fallback system
    check_fallback_system()
    
    print("\n" + "=" * 50)
    if api_working:
        print("✅ SYSTEM STATUS: Fully operational with AI features")
    else:
        print("⚠️ SYSTEM STATUS: Running with fallback responses")
        print("Users can still search schemes and get recommendations")
    
    print("\n💡 To update your API key:")
    print("1. Edit the .env file in this directory")
    print("2. Replace GEMINI_API_KEY=your_new_key_here")
    print("3. Restart the Flask app")

if __name__ == "__main__":
    main()