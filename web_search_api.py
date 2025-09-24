"""
Web Search API Integration for Government Schemes
This can be easily enhanced with Google Custom Search API or other search services
"""

import requests
import json
import os
from typing import Dict, List, Optional
import urllib.parse
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class GoogleCustomSearchAPI:
    """
    Integration with Google Custom Search API for enhanced scheme information
    To use this, you'll need to:
    1. Get a Google Custom Search API key from Google Cloud Console
    2. Create a Custom Search Engine ID
    3. Set environment variables: GOOGLE_SEARCH_API_KEY and GOOGLE_SEARCH_ENGINE_ID
    """
    
    def __init__(self, api_key: Optional[str] = None, search_engine_id: Optional[str] = None):
        self.api_key = api_key or os.environ.get('GOOGLE_SEARCH_API_KEY')
        self.search_engine_id = search_engine_id or os.environ.get('GOOGLE_SEARCH_ENGINE_ID')
        self.base_url = "https://www.googleapis.com/customsearch/v1"
    
    def search_scheme_info(self, scheme_name: str, state: Optional[str] = None) -> Dict:
        """Search for additional scheme information"""
        if not self.api_key or not self.search_engine_id:
            return self._mock_search_result(scheme_name, state)
        
        try:
            # Construct search query
            query = f"{scheme_name} government scheme India official website"
            if state and state != 'Pan-India':
                query += f" {state}"
            
            # Make API request
            params = {
                'key': self.api_key,
                'cx': self.search_engine_id,
                'q': query,
                'num': 3,  # Number of results
                'safe': 'active'
            }
            
            response = requests.get(self.base_url, params=params, timeout=5)
            response.raise_for_status()
            
            search_data = response.json()
            
            # Extract useful information
            results = []
            for item in search_data.get('items', []):
                results.append({
                    'title': item.get('title', ''),
                    'link': item.get('link', ''),
                    'snippet': item.get('snippet', ''),
                    'displayLink': item.get('displayLink', '')
                })
            
            return {
                'search_query': query,
                'results': results,
                'total_results': search_data.get('searchInformation', {}).get('totalResults', '0'),
                'search_time': search_data.get('searchInformation', {}).get('searchTime', '0'),
                'status': 'success'
            }
            
        except Exception as e:
            print(f"Error in Google Custom Search: {e}")
            return self._mock_search_result(scheme_name, state)
    
    def _mock_search_result(self, scheme_name: str, state: Optional[str] = None) -> Dict:
        """Provide mock search results when API is not available"""
        return {
            'search_query': f"{scheme_name} government scheme India",
            'results': [
                {
                    'title': f'{scheme_name} - Official Government Portal',
                    'link': 'https://www.myscheme.gov.in/',
                    'snippet': f'Official information about {scheme_name}. Check eligibility, benefits, and application process.',
                    'displayLink': 'myscheme.gov.in'
                },
                {
                    'title': f'{scheme_name} - {state if state else "India"} Government',
                    'link': 'https://www.india.gov.in/',
                    'snippet': f'Detailed guidelines and application procedures for {scheme_name}.',
                    'displayLink': 'india.gov.in'
                }
            ],
            'total_results': '2',
            'search_time': '0.1',
            'status': 'mock'
        }

class SchemeWebEnhancer:
    """Enhanced web search service for schemes"""
    
    def __init__(self, use_google_api: bool = False):
        self.use_google_api = use_google_api
        if use_google_api:
            self.search_api = GoogleCustomSearchAPI()
        else:
            self.search_api = None
    
    def enhance_scheme_info(self, scheme_name: str, state: Optional[str] = None) -> str:
        """Get enhanced information about a scheme"""
        try:
            if self.search_api:
                search_result = self.search_api.search_scheme_info(scheme_name, state)
                return self._format_search_results(search_result)
            else:
                return self._get_static_enhancement(scheme_name, state)
        except Exception as e:
            print(f"Error enhancing scheme info: {e}")
            return self._get_static_enhancement(scheme_name, state)
    
    def _format_search_results(self, search_result: Dict) -> str:
        """Format search results into readable text"""
        if not search_result.get('results'):
            return self._get_static_enhancement("", "")
        
        formatted = "\n🌐 **Additional Information from Web:**\n"
        
        for i, result in enumerate(search_result['results'][:2], 1):
            title = result.get('title', 'Government Resource')
            snippet = result.get('snippet', 'Official information available')
            link = result.get('displayLink', 'gov.in')
            
            formatted += f"{i}. **{title[:60]}{'...' if len(title) > 60 else ''}**\n"
            formatted += f"   📄 {snippet[:100]}{'...' if len(snippet) > 100 else ''}\n"
            formatted += f"   🔗 Source: {link}\n\n"
        
        formatted += "💡 **Tip:** Always verify information from official government sources before applying.\n"
        
        return formatted
    
    def _get_static_enhancement(self, scheme_name: str, state: Optional[str] = None) -> str:
        """Provide static enhancement when web search is not available"""
        return f"""
🌐 **Additional Resources:**
• Visit the official MyScheme portal (myscheme.gov.in) for verified information
• Check your state's official government website for latest updates
• Contact your nearest District Collector's office for personalized assistance
• Visit Common Service Centers (CSCs) for help with online applications
• Look for recent notifications on PIB (Press Information Bureau) website

🔍 **How to Verify Scheme Information:**
1. Always use official .gov.in websites
2. Cross-check information from multiple government sources
3. Contact local government offices for clarification
4. Be wary of unofficial websites asking for personal information

💡 **Pro Tip:** Government schemes are regularly updated. Always verify current eligibility criteria and application deadlines from official sources.
"""

# Example usage
if __name__ == "__main__":
    enhancer = SchemeWebEnhancer(use_google_api=False)  # Set to True when you have API keys
    
    result = enhancer.enhance_scheme_info("PM Kisan Samman Nidhi", "Uttar Pradesh")
    print("Enhanced Information:")
    print(result)