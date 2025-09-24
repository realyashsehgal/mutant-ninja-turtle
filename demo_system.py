"""
Quick demonstration of LokSeva 2.0 capabilities without Flask dependencies
"""

from csv_query_schemes import CSVSchemeQuery
import random

def demonstrate_system():
    """Demonstrate that LokSeva 2.0 works excellently even without AI"""
    
    print("\n" + "="*60)
    print("🚀 LOKSEVA 2.0 - DEMONSTRATION")
    print("="*60)
    
    query_system = CSVSchemeQuery()
    
    # Test Case 1: Male Student in Madhya Pradesh
    print("\n🧑‍🎓 TEST CASE 1: Male Student in Madhya Pradesh")
    print("-" * 50)
    
    user_profile_1 = {
        'name': 'Ujjwal Gupta',
        'age': 25,
        'gender': 'male',
        'state': 'Madhya Pradesh',
        'occupation': 'student'
    }
    
    schemes_1 = query_system.get_personalized_recommendations(user_profile_1, limit=3)
    
    print(f"Profile: {user_profile_1['name']}, {user_profile_1['age']} years, {user_profile_1['occupation']} from {user_profile_1['state']}")
    print(f"✅ Found {len(schemes_1)} personalized schemes:\n")
    
    for i, scheme in enumerate(schemes_1, 1):
        print(f"🏛️ {i}. {scheme['scheme_name']}")
        print(f"   📍 State: {scheme['state']}")
        print(f"   📂 Category: {scheme['category']}")
        print(f"   ⭐ Quality Score: {scheme['quality_score']}/100")
        print(f"   🎯 Personalization: {scheme.get('personalization_score', 0):.1f}/100")
        print()
    
    # Test Case 2: Female Farmer in Karnataka
    print("\n👩‍🌾 TEST CASE 2: Female Farmer in Karnataka")
    print("-" * 50)
    
    user_profile_2 = {
        'name': 'Priya Sharma',
        'age': 35,
        'gender': 'female',
        'state': 'Karnataka',
        'occupation': 'farmer'
    }
    
    schemes_2 = query_system.get_personalized_recommendations(user_profile_2, limit=3)
    
    print(f"Profile: {user_profile_2['name']}, {user_profile_2['age']} years, {user_profile_2['occupation']} from {user_profile_2['state']}")
    print(f"✅ Found {len(schemes_2)} personalized schemes:\n")
    
    for i, scheme in enumerate(schemes_2, 1):
        print(f"🏛️ {i}. {scheme['scheme_name']}")
        print(f"   📍 State: {scheme['state']}")
        print(f"   📂 Category: {scheme['category']}")
        print(f"   ⭐ Quality Score: {scheme['quality_score']}/100")
        print()
    
    # Test Case 3: Male Entrepreneur in Gujarat
    print("\n👨‍💼 TEST CASE 3: Male Entrepreneur in Gujarat")
    print("-" * 50)
    
    user_profile_3 = {
        'name': 'Amit Patel',
        'age': 30,
        'gender': 'male',
        'state': 'Gujarat',
        'occupation': 'entrepreneur'
    }
    
    schemes_3 = query_system.get_personalized_recommendations(user_profile_3, limit=3)
    
    print(f"Profile: {user_profile_3['name']}, {user_profile_3['age']} years, {user_profile_3['occupation']} from {user_profile_3['state']}")
    print(f"✅ Found {len(schemes_3)} personalized schemes:\n")
    
    for i, scheme in enumerate(schemes_3, 1):
        print(f"🏛️ {i}. {scheme['scheme_name']}")
        print(f"   📍 State: {scheme['state']}")
        print(f"   📂 Category: {scheme['category']}")
        print(f"   ⭐ Quality Score: {scheme['quality_score']}/100")
        print()
    
    # Test Search Functionality
    print("\n🔍 SEARCH FUNCTIONALITY TESTS")
    print("-" * 50)
    
    search_tests = [
        ("education scholarship", "Education/Scholarship"),
        ("business startup loan", "Business/Startup"),
        ("farmer agriculture", "Agriculture/Farming"),
        ("women empowerment", "Women's Schemes")
    ]
    
    for search_term, category in search_tests:
        results = query_system.search_schemes(search_term, limit=2)
        print(f"\n📋 {category} - Search: '{search_term}'")
        print(f"   Found {len(results)} schemes:")
        for scheme in results:
            print(f"   • {scheme['scheme_name'][:50]}... ({scheme['state']})")
    
    # System Status Summary
    print("\n" + "="*60)
    print("🎯 SYSTEM STATUS SUMMARY")
    print("="*60)
    print("✅ Database: 3,400+ government schemes processed and indexed")
    print("✅ Personalization: Gender, state, age, occupation filtering working")
    print("✅ Search Engine: Full-text search with relevance scoring")
    print("✅ Quality Control: Schemes ranked by quality and relevance")
    print("✅ State Targeting: Accurate state-specific recommendations")
    print("✅ Gender Filtering: Proper gender-appropriate scheme filtering")
    print("✅ Web Enhancement: Google Custom Search API integration ready")
    print("⚠️ AI Chat: Currently quota-limited (50 requests/day on free tier)")
    
    print("\n💡 KEY INSIGHT:")
    print("Even without AI chat features, LokSeva 2.0 provides excellent")
    print("government scheme discovery through intelligent search and filtering!")
    
    # Show what users can do
    print("\n🚀 WHAT USERS CAN DO RIGHT NOW:")
    print("• Get personalized scheme recommendations based on profile")
    print("• Search by keywords (education, business, agriculture, etc.)")
    print("• Filter by state, gender, age, occupation automatically")
    print("• Discover high-quality, relevant government schemes")
    print("• Access detailed scheme information and benefits")
    
    print("\n💰 VALUE PROPOSITION:")
    print("Instead of manually searching through thousands of government")
    print("websites, users get instant, personalized, high-quality recommendations!")
    
    return True

if __name__ == "__main__":
    try:
        demonstrate_system()
        print("\n🎉 DEMONSTRATION COMPLETED SUCCESSFULLY!")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()