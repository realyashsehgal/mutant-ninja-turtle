"""
LangChain-based Personalized Scheme Recommendation System
Integrates user profile with government schemes database to provide tailored recommendations
"""

import os
import sqlite3
from typing import List, Dict, Optional
from pathlib import Path

from langchain.prompts import PromptTemplate
from langchain.schema import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from database.query_schemes import SchemeSearcher


class PersonalizedSchemeAgent:
    """AI agent that provides personalized government scheme recommendations"""
    
    def __init__(self, db_path: str, api_key: Optional[str] = None):
        self.db_path = db_path
        self.searcher = SchemeSearcher(db_path)
        
        # Initialize Gemini chat model
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if self.api_key:
            self.llm = ChatGoogleGenerativeAI(
                model="gemini-2.0-flash-exp",
                google_api_key=self.api_key,
                temperature=0.3
            )
        else:
            self.llm = None
            print("Warning: GEMINI_API_KEY not found. Using fallback mode.")
        
        # Create the persona analysis prompt
        self.persona_prompt = PromptTemplate(
            input_variables=["user_profile", "schemes_data", "user_query"],
            template="""
You are LokSeva AI, an expert government schemes advisor for Indian citizens. 

USER PROFILE:
- Name: {user_profile[name]}
- Age: {user_profile[age]}
- Gender: {user_profile[gender]}
- Profession: {user_profile[profession]}
- State: {user_profile[state]}
- City: {user_profile[city]}
- Annual Income: {user_profile[income]}

AVAILABLE SCHEMES DATA:
{schemes_data}

USER QUERY: {user_query}

Based on the user's profile and the available government schemes, provide personalized recommendations that are most relevant to their situation. 

Focus on:
1. Schemes that match their demographic (age, gender, profession)
2. Schemes available in their state/region
3. Schemes that align with their income level
4. Practical application steps and eligibility criteria

Provide a helpful, detailed response with specific scheme recommendations, explaining why each scheme is relevant to their profile.

If no specific schemes match perfectly, suggest similar schemes and explain how they might still be beneficial.

Format your response in a clear, user-friendly manner with actionable information.
"""
        )
    
    def create_user_persona(self, user_profile: Dict) -> str:
        """Create a detailed persona description from user profile"""
        persona_elements = []
        
        # Age-based categorization
        age = int(user_profile.get('age', 25))
        if age < 18:
            persona_elements.append("minor requiring guardian support")
        elif age <= 25:
            persona_elements.append("young adult")
        elif age <= 35:
            persona_elements.append("young professional")
        elif age <= 50:
            persona_elements.append("mid-career professional")
        elif age <= 65:
            persona_elements.append("senior professional")
        else:
            persona_elements.append("senior citizen")
        
        # Profession-based needs
        profession = user_profile.get('profession', '').lower()
        profession_mapping = {
            'student': ['education', 'scholarship', 'skill development'],
            'farmer': ['agriculture', 'subsidy', 'crop insurance', 'farming'],
            'unemployed': ['employment', 'skill development', 'job training'],
            'self_employed': ['business', 'entrepreneurship', 'msme', 'loan'],
            'daily_wage_worker': ['employment', 'labor', 'social security'],
            'business_owner': ['business', 'msme', 'entrepreneurship', 'loan'],
            'housewife': ['women empowerment', 'skill development', 'self employment'],
            'retired': ['senior citizen', 'pension', 'healthcare'],
        }
        
        # Income-based categorization
        income = user_profile.get('income', '').lower()
        if 'below_100000' in income:
            persona_elements.append("low-income household")
        elif any(x in income for x in ['100000_300000', '300000_500000']):
            persona_elements.append("middle-income household")
        else:
            persona_elements.append("higher-income household")
        
        return ", ".join(persona_elements)
    
    def get_relevant_schemes(self, user_profile: Dict, query: str = "", limit: int = 10) -> List[Dict]:
        """Get schemes relevant to user profile and query"""
        relevant_schemes = []
        
        # Get profession-based schemes
        profession = user_profile.get('profession', '').lower()
        profession_keywords = {
            'student': ['education', 'scholarship', 'student'],
            'farmer': ['agriculture', 'farmer', 'farming', 'crop'],
            'unemployed': ['employment', 'job', 'skill'],
            'self_employed': ['business', 'entrepreneur', 'msme'],
            'daily_wage_worker': ['labor', 'worker', 'employment'],
            'business_owner': ['business', 'msme', 'entrepreneur'],
            'housewife': ['women', 'self employment', 'skill'],
            'retired': ['senior', 'pension', 'elderly'],
        }
        
        # Search by profession keywords
        if profession in profession_keywords:
            for keyword in profession_keywords[profession]:
                schemes = self.searcher.search_schemes(keyword, limit=5)
                relevant_schemes.extend(schemes)
        
        # Search by state
        state = user_profile.get('state', '')
        if state:
            state_schemes = self.searcher.filter_by_state(state, limit=5)
            relevant_schemes.extend(state_schemes)
        
        # Search by user query if provided
        if query:
            query_schemes = self.searcher.search_schemes(query, limit=5)
            relevant_schemes.extend(query_schemes)
        
        # Remove duplicates while preserving order
        seen = set()
        unique_schemes = []
        for scheme in relevant_schemes:
            if scheme['id'] not in seen:
                seen.add(scheme['id'])
                unique_schemes.append(scheme)
        
        return unique_schemes[:limit]
    
    def format_schemes_for_prompt(self, schemes: List[Dict]) -> str:
        """Format schemes data for the LLM prompt"""
        if not schemes:
            return "No specific schemes found in database."
        
        formatted_schemes = []
        for i, scheme in enumerate(schemes, 1):
            scheme_text = f"""
Scheme {i}: {scheme.get('title', 'Unknown')}
Category: {scheme.get('category', 'N/A')}
State: {scheme.get('state', 'N/A')}
Ministry: {scheme.get('ministry', 'N/A')}
Objective: {scheme.get('objective', 'N/A')[:200]}...
Eligibility: {scheme.get('eligibility', 'N/A')[:200]}...
Benefits: {scheme.get('benefits', 'N/A')[:200]}...
"""
            formatted_schemes.append(scheme_text)
        
        return "\n".join(formatted_schemes)
    
    def get_personalized_recommendations(self, user_profile: Dict, user_query: str) -> str:
        """Get personalized scheme recommendations based on user profile and query"""
        
        # Get relevant schemes from database
        relevant_schemes = self.get_relevant_schemes(user_profile, user_query)
        
        if self.llm is None:
            # Fallback mode without AI
            return self._fallback_recommendations(user_profile, relevant_schemes, user_query)
        
        try:
            # Format schemes data for prompt
            schemes_data = self.format_schemes_for_prompt(relevant_schemes)
            
            # Create the prompt
            prompt = self.persona_prompt.format(
                user_profile=user_profile,
                schemes_data=schemes_data,
                user_query=user_query
            )
            
            # Get AI response
            messages = [
                SystemMessage(content="You are LokSeva AI, an expert in Indian government schemes and policies."),
                HumanMessage(content=prompt)
            ]
            
            response = self.llm.invoke(messages)
            return response.content
            
        except Exception as e:
            print(f"Error getting AI recommendations: {e}")
            return self._fallback_recommendations(user_profile, relevant_schemes, user_query)
    
    def _fallback_recommendations(self, user_profile: Dict, schemes: List[Dict], query: str) -> str:
        """Fallback recommendations when AI is not available"""
        if not schemes:
            return f"""
Hello {user_profile.get('name', 'there')}! 👋

Based on your profile as a {user_profile.get('profession', 'citizen')} from {user_profile.get('state', 'India')}, I'd be happy to help you find relevant government schemes.

However, I couldn't find specific schemes matching your exact query in our database right now. Here are some general recommendations:

🎯 **For {user_profile.get('profession', 'your profession')}:**
- Check your state government's official portal for profession-specific schemes
- Look for central government schemes related to your field
- Consider skill development and training programs

📍 **For residents of {user_profile.get('state', 'your state')}:**
- Visit your state's citizen services portal
- Check with local government offices
- Look for state-specific welfare schemes

💰 **Based on your income level:**
- Explore schemes for your income category
- Check eligibility for subsidized services
- Look for financial assistance programs

Please try asking about specific areas like "education schemes", "farmer subsidies", "business loans", etc. for more targeted results.
"""
        
        # Format basic scheme information
        recommendations = []
        recommendations.append(f"Hello {user_profile.get('name', 'there')}! 👋\n")
        recommendations.append(f"Based on your profile as a {user_profile.get('profession', 'citizen')} from {user_profile.get('state', 'India')}, here are some relevant schemes:\n")
        
        for i, scheme in enumerate(schemes[:5], 1):
            recommendations.append(f"""
**{i}. {scheme.get('title', 'Government Scheme')}**
- **Category:** {scheme.get('category', 'N/A')}
- **State:** {scheme.get('state', 'Pan-India')}
- **Objective:** {scheme.get('objective', 'Benefits for citizens')[:150]}...
- **Benefits:** {scheme.get('benefits', 'Various benefits available')[:150]}...
""")
        
        recommendations.append("\n💡 **Next Steps:**")
        recommendations.append("- Contact your local government office for application details")
        recommendations.append("- Visit the official government portal for your state")
        recommendations.append("- Prepare required documents like Aadhar card, income certificate, etc.")
        
        return "\n".join(recommendations)
    
    def get_scheme_categories_for_profile(self, user_profile: Dict) -> List[str]:
        """Get relevant scheme categories based on user profile"""
        profession = user_profile.get('profession', '').lower()
        age = int(user_profile.get('age', 25))
        gender = user_profile.get('gender', '').lower()
        
        categories = []
        
        # Profession-based categories
        if profession in ['student']:
            categories.extend(['education', 'scholarship'])
        elif profession in ['farmer']:
            categories.extend(['agriculture', 'farming'])
        elif profession in ['unemployed']:
            categories.extend(['employment', 'skill development'])
        elif profession in ['business_owner', 'self_employed']:
            categories.extend(['business', 'entrepreneurship'])
        elif profession in ['housewife'] and gender == 'female':
            categories.extend(['women empowerment'])
        
        # Age-based categories
        if age >= 60:
            categories.extend(['senior citizen', 'pension'])
        elif age <= 25:
            categories.extend(['youth', 'skill development'])
        
        # Gender-based categories
        if gender == 'female':
            categories.extend(['women', 'women empowerment'])
        
        return list(set(categories))  # Remove duplicates


# Example usage and testing
if __name__ == "__main__":
    # Test the personalized scheme agent
    db_path = "schemes_database.db"
    
    if not Path(db_path).exists():
        print(f"Database not found: {db_path}")
        print("Make sure the schemes database exists.")
        exit(1)
    
    # Initialize the agent
    agent = PersonalizedSchemeAgent(db_path)
    
    # Sample user profile
    sample_profile = {
        'name': 'Raj Kumar',
        'age': '28',
        'gender': 'male',
        'profession': 'farmer',
        'state': 'punjab',
        'city': 'ludhiana',
        'income': 'below_100000',
        'email': 'raj@example.com',
        'phone': '9999999999'
    }
    
    # Test queries
    test_queries = [
        "I want to know about farming subsidies",
        "What schemes are available for crop insurance?",
        "How can I get financial help for agriculture?"
    ]
    
    print("=== Testing Personalized Scheme Recommendations ===\n")
    
    for query in test_queries:
        print(f"Query: {query}")
        print("=" * 50)
        response = agent.get_personalized_recommendations(sample_profile, query)
        print(response)
        print("\n" + "="*80 + "\n")