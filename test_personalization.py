#!/usr/bin/env python3
"""
Test the personalized scheme recommendation system
"""
import requests
import json

BASE_URL = "http://127.0.0.1:5000"

def test_personalized_flow():
    """Test the complete flow from registration to personalized chat"""
    
    # Sample registration data
    registration_data = {
        "name": "Rajesh Kumar",
        "email": "rajesh@example.com", 
        "phone": "9876543210",
        "country": "INDIA",
        "age": "32",
        "gender": "male", 
        "profession": "farmer",
        "state": "punjab",
        "city": "ludhiana",
        "income": "300000_500000"
    }
    
    print("🧪 Testing Personalized Scheme Recommendations Flow")
    print("=" * 60)
    
    # Step 1: Register user
    print("1️⃣  Registering user...")
    try:
        response = requests.post(f"{BASE_URL}/api/register", 
                               json=registration_data,
                               headers={'Content-Type': 'application/json'})
        
        if response.status_code == 200:
            print("✅ Registration successful!")
            result = response.json()
            print(f"   Message: {result.get('message', '')}")
        else:
            print(f"❌ Registration failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Registration error: {e}")
        return False
    
    # Step 2: Get user profile
    print("\n2️⃣  Checking user profile...")
    try:
        response = requests.get(f"{BASE_URL}/api/user-profile")
        if response.status_code == 200:
            profile_info = response.json()
            print("✅ User profile retrieved:")
            if profile_info.get('registered'):
                profile = profile_info.get('profile', {})
                print(f"   Name: {profile.get('name', '')}")
                print(f"   Profession: {profile.get('profession', '')}")
                print(f"   State: {profile.get('state', '')}")
            else:
                print("❌ User not registered according to API")
                return False
        else:
            print(f"❌ Profile check failed: {response.status_code}")
    except Exception as e:
        print(f"❌ Profile check error: {e}")
    
    # Step 3: Test personalized chat queries
    test_queries = [
        "I need help with farming subsidies",
        "What schemes are available for agriculture?",
        "How can I get financial support for crops?",
        "Tell me about business loans for farmers"
    ]
    
    print(f"\n3️⃣  Testing personalized chat responses...")
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n--- Query {i}: {query} ---")
        
        try:
            response = requests.post(f"{BASE_URL}/api/chat",
                                   json={'message': query},
                                   headers={'Content-Type': 'application/json'})
            
            if response.status_code == 200:
                result = response.json()
                print(f"✅ Response received (Personalized: {result.get('personalized', False)})")
                
                # Print first few lines of response
                response_text = result.get('response', '')
                lines = response_text.split('\n')[:8]  # First 8 lines
                for line in lines:
                    if line.strip():
                        print(f"   {line.strip()}")
                
                if len(lines) < len(response_text.split('\n')):
                    print("   ... [response continues]")
                    
            else:
                print(f"❌ Chat failed: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Chat error: {e}")
    
    print("\n" + "=" * 60)
    print("🎉 Test completed! Check the responses above to see personalized recommendations.")
    return True

if __name__ == "__main__":
    test_personalized_flow()