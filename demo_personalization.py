"""
Manual demonstration of the personalized scheme recommendation system
"""
import sys
import os
sys.path.append('.')

from simple_agent import SimplePersonalizedAgent

def demo_personalization():
    """Demonstrate how the personalized system works"""
    
    print("🎯 LokSeva AI - Personalized Government Scheme Recommendations")
    print("=" * 70)
    
    # Initialize agent
    db_path = "schemes_database.db"
    agent = SimplePersonalizedAgent(db_path)
    
    # Sample user profiles
    user_profiles = [
        {
            'name': 'Rajesh Kumar',
            'age': '32',
            'gender': 'male',
            'profession': 'farmer',
            'state': 'punjab',
            'city': 'ludhiana',
            'income': 'below_100000'
        },
        {
            'name': 'Priya Sharma',
            'age': '24',
            'gender': 'female', 
            'profession': 'student',
            'state': 'delhi',
            'city': 'new_delhi',
            'income': 'below_100000'
        },
        {
            'name': 'Amit Singh',
            'age': '28',
            'gender': 'male',
            'profession': 'unemployed',
            'state': 'maharashtra',
            'city': 'mumbai',
            'income': '100000_300000'
        }
    ]
    
    # Test queries for each profile
    test_cases = [
        {
            'profile': user_profiles[0],
            'queries': ['I need farming subsidies', 'How can I get crop insurance?']
        },
        {
            'profile': user_profiles[1], 
            'queries': ['I need education scholarships', 'What schemes are for students?']
        },
        {
            'profile': user_profiles[2],
            'queries': ['I need job training programs', 'What employment schemes are available?']
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        profile = test_case['profile']
        queries = test_case['queries']
        
        print(f"\n{'='*20} USER {i}: {profile['name']} {'='*20}")
        print(f"Profile: {profile['profession'].title()}, Age {profile['age']}, from {profile['state'].title()}")
        
        for query in queries:
            print(f"\n📝 Query: '{query}'")
            print("-" * 50)
            
            try:
                response = agent.get_personalized_recommendations(profile, query)
                
                # Print first part of response
                lines = response.split('\n')
                for j, line in enumerate(lines[:15]):  # First 15 lines
                    if line.strip():
                        print(line)
                
                if len(lines) > 15:
                    print(f"\n... [Response continues for {len(lines)-15} more lines] ...")
                    
            except Exception as e:
                print(f"❌ Error: {e}")
            
            print("\n" + "="*70)
    
    print("\n🎉 Demo completed!")
    print("\n💡 Key Features Demonstrated:")
    print("✅ User profile-based scheme filtering")
    print("✅ Profession-specific recommendations") 
    print("✅ State-based scheme suggestions")
    print("✅ Personalized response formatting")
    print("✅ Relevant scheme database search")

if __name__ == "__main__":
    demo_personalization()