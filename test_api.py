#!/usr/bin/env python3
"""
Simple test script to verify the registration and login flow
"""
import requests
import json

BASE_URL = "http://127.0.0.1:5000"

def test_registration():
    """Test user registration"""
    print("🧪 Testing Registration...")
    
    registration_data = {
        "name": "Test User",
        "email": "test@example.com",
        "phone": "9999999999",
        "country": "INDIA",
        "age": "25",
        "gender": "male",
        "profession": "student",
        "state": "delhi",
        "city": "new_delhi",
        "income": "below_100000"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/api/register", 
                               json=registration_data,
                               headers={'Content-Type': 'application/json'})
        
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.json()}")
        
        if response.status_code == 200:
            print("✅ Registration successful!")
            return True
        else:
            print("❌ Registration failed!")
            return False
            
    except Exception as e:
        print(f"❌ Error during registration: {e}")
        return False

def test_login():
    """Test user login"""
    print("\n🧪 Testing Login...")
    
    login_data = {
        "email": "test@example.com"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/api/login",
                               json=login_data,
                               headers={'Content-Type': 'application/json'})
        
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.json()}")
        
        if response.status_code == 200:
            print("✅ Login successful!")
            return True
        else:
            print("❌ Login failed!")
            return False
            
    except Exception as e:
        print(f"❌ Error during login: {e}")
        return False

def test_landing_page():
    """Test if landing page loads"""
    print("\n🧪 Testing Landing Page...")
    
    try:
        response = requests.get(BASE_URL)
        
        if response.status_code == 200:
            print("✅ Landing page loads successfully!")
            return True
        else:
            print(f"❌ Landing page failed to load: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Error loading landing page: {e}")
        return False

def test_chat_page():
    """Test if chat page loads"""
    print("\n🧪 Testing Chat Page...")
    
    try:
        response = requests.get(f"{BASE_URL}/chat")
        
        if response.status_code == 200:
            print("✅ Chat page loads successfully!")
            return True
        else:
            print(f"❌ Chat page failed to load: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Error loading chat page: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Starting LokSeva API Tests...\n")
    
    # Test all endpoints
    tests = [
        test_landing_page,
        test_chat_page,
        test_registration,
        test_login
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
    
    print(f"\n📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! The registration flow should work correctly.")
    else:
        print("⚠️  Some tests failed. Check the issues above.")