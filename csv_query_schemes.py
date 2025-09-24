"""
CSV-based Scheme Query System for LokSeva 2.0
Provides advanced search and filtering for schemes from main_dataset.csv
"""

import sqlite3
import re
from typing import List, Dict, Tuple, Optional
import logging

logger = logging.getLogger(__name__)

class CSVSchemeQuery:
    def __init__(self, db_file="csv_schemes.db"):
        self.db_file = db_file
    
    def _sanitize_fts_query(self, query: str) -> str:
        """Sanitize query for FTS5 compatibility"""
        if not query:
            return ""
        
        # Remove special FTS5 characters that could cause syntax errors
        query = re.sub(r'[^\w\s]', ' ', query)
        
        # Split into words and filter out empty ones
        words = [word.strip() for word in query.split() if word.strip()]
        
        # Join with OR for broader search
        return ' OR '.join(words[:10])  # Limit to 10 terms to avoid overly complex queries
    
    def search_schemes(self, 
                      query: str = "", 
                      state: str = "", 
                      category: str = "", 
                      level: str = "",
                      min_quality: int = 0,
                      limit: int = 20) -> List[Dict]:
        """
        Search schemes with various filters
        """
        try:
            conn = sqlite3.connect(self.db_file)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Build SQL query
            sql_parts = []
            params = []
            
            if query:
                # Use FTS5 for text search - sanitize query
                sanitized_query = self._sanitize_fts_query(query)
                if sanitized_query:
                    sql_parts.append("""
                        SELECT schemes.*, 
                               bm25(schemes_fts) as relevance_score
                        FROM schemes
                        JOIN schemes_fts ON schemes_fts.rowid = schemes.id
                        WHERE schemes_fts MATCH ?
                    """)
                    params.append(sanitized_query)
                else:
                    # Fallback to regular search if query can't be sanitized
                    sql_parts.append("SELECT *, 0 as relevance_score FROM schemes WHERE 1=1")
            else:
                sql_parts.append("SELECT *, 0 as relevance_score FROM schemes WHERE 1=1")
            
            # Add filters
            if state:
                sql_parts.append("AND LOWER(schemes.state) LIKE LOWER(?)")
                params.append(f"%{state}%")
            
            if category:
                sql_parts.append("AND LOWER(schemes.category) LIKE LOWER(?)")
                params.append(f"%{category}%")
            
            if level:
                sql_parts.append("AND LOWER(schemes.level) LIKE LOWER(?)")
                params.append(f"%{level}%")
            
            if min_quality > 0:
                sql_parts.append("AND schemes.quality_score >= ?")
                params.append(min_quality)
            
            # Order by relevance and quality
            if query:
                sql_parts.append("ORDER BY relevance_score DESC, schemes.quality_score DESC")
            else:
                sql_parts.append("ORDER BY quality_score DESC")
            
            sql_parts.append("LIMIT ?")
            params.append(limit)
            
            final_sql = " ".join(sql_parts)
            
            cursor.execute(final_sql, params)
            results = cursor.fetchall()
            
            # Convert to dictionaries
            schemes = []
            for row in results:
                scheme = dict(row)
                schemes.append(scheme)
            
            conn.close()
            return schemes
            
        except Exception as e:
            logger.error(f"Error searching schemes: {e}")
            return []
    
    def get_scheme_by_id(self, scheme_id: int) -> Optional[Dict]:
        """Get a specific scheme by ID"""
        try:
            conn = sqlite3.connect(self.db_file)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute("SELECT * FROM schemes WHERE id = ?", (scheme_id,))
            result = cursor.fetchone()
            
            conn.close()
            
            if result:
                return dict(result)
            return None
            
        except Exception as e:
            logger.error(f"Error getting scheme by ID: {e}")
            return None
    
    def get_categories(self) -> List[str]:
        """Get all available categories"""
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            cursor.execute("SELECT DISTINCT category FROM schemes ORDER BY category")
            categories = [row[0] for row in cursor.fetchall()]
            
            conn.close()
            return categories
            
        except Exception as e:
            logger.error(f"Error getting categories: {e}")
            return []
    
    def get_states(self) -> List[str]:
        """Get all available states"""
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            cursor.execute("SELECT DISTINCT state FROM schemes ORDER BY state")
            states = [row[0] for row in cursor.fetchall()]
            
            conn.close()
            return states
            
        except Exception as e:
            logger.error(f"Error getting states: {e}")
            return []
    
    def get_personalized_recommendations(self, user_profile: Dict, limit: int = 10) -> List[Dict]:
        """
        Get personalized scheme recommendations based on user profile
        """
        try:
            # Extract user information
            age = user_profile.get('age', 25)
            state = user_profile.get('state', '')
            category_interest = user_profile.get('category', '')
            income_level = user_profile.get('income_level', 'middle')
            occupation = user_profile.get('occupation', '')
            gender = user_profile.get('gender', '')
            
            # Build search query based on profile
            search_terms = []
            
            # Add occupation-based terms with expansions
            if occupation:
                search_terms.append(occupation)
                
                # Add related terms based on occupation
                if occupation.lower() in ['student', 'scholar']:
                    search_terms.extend(['education', 'academic', 'learning', 'study'])
                elif occupation.lower() in ['farmer', 'agriculture']:
                    search_terms.extend(['farming', 'crop', 'irrigation', 'rural'])
                elif occupation.lower() in ['entrepreneur', 'business']:
                    search_terms.extend(['startup', 'enterprise', 'msme', 'business'])
                elif occupation.lower() in ['teacher', 'educator']:
                    search_terms.extend(['teaching', 'education', 'academic'])
            
            # Add gender-neutral or gender-specific terms
            if gender == 'female':
                search_terms.extend(['women', 'girl', 'female', 'maternity', 'mother'])
            elif gender == 'male':
                # For male users, focus on general terms rather than gender-specific
                # This will find general schemes while the filtering will remove women-specific ones
                pass
            
            # Add age-based terms
            if age < 25:
                search_terms.extend(['youth', 'student', 'education', 'scholarship', 'fellowship', 'research'])
            elif age > 60:
                search_terms.extend(['senior', 'pension', 'elderly'])
            
            # Add income-based terms
            if income_level == 'low':
                search_terms.extend(['poor', 'financial', 'assistance'])
            
            # Create search query
            query = ' '.join(search_terms) if search_terms else ''
            
            # Search with personalization
            schemes = self.search_schemes(
                query=query,
                state=state,
                category=category_interest,
                min_quality=60,  # Higher quality threshold for recommendations
                limit=limit * 2  # Get more results for filtering
            )
            
            # Apply personalized scoring and gender filtering
            scored_schemes = []
            for scheme in schemes:
                # Filter out gender-specific schemes for opposite gender
                if self._is_gender_appropriate(scheme, user_profile):
                    score = self._calculate_personalization_score(scheme, user_profile)
                    scheme['personalization_score'] = score
                    scored_schemes.append(scheme)
            
            # Sort by personalization score and return top results
            scored_schemes.sort(key=lambda x: x['personalization_score'], reverse=True)
            return scored_schemes[:limit]
            
        except Exception as e:
            logger.error(f"Error getting personalized recommendations: {e}")
            return []
    
    def _calculate_personalization_score(self, scheme: Dict, user_profile: Dict) -> float:
        """Calculate personalization score for a scheme"""
        score = 0.0
        
        # Base quality score (0-40 points)
        score += (scheme.get('quality_score', 0) / 100) * 40
        
        # State match (0-20 points)
        user_state = user_profile.get('state', '').lower()
        scheme_state = scheme.get('state', '').lower()
        if user_state and (user_state in scheme_state or scheme_state == 'central'):
            score += 20
        
        # Category match (0-20 points)
        user_category = user_profile.get('category', '').lower()
        scheme_category = scheme.get('category', '').lower()
        if user_category and user_category in scheme_category:
            score += 20
        
        # Content relevance (0-20 points)
        content = (scheme.get('details', '') + ' ' + scheme.get('benefits', '')).lower()
        
        # Gender relevance
        gender = user_profile.get('gender', '')
        if gender == 'female' and any(word in content for word in ['women', 'female', 'girl', 'mother', 'maternity']):
            score += 10
        
        # Age relevance
        age = user_profile.get('age', 25)
        if age < 25 and any(word in content for word in ['youth', 'student', 'education']):
            score += 5
        elif age > 60 and any(word in content for word in ['senior', 'elderly', 'pension']):
            score += 5
        
        # Occupation relevance
        occupation = user_profile.get('occupation', '').lower()
        if occupation and occupation in content:
            score += 5
        
        return min(score, 100)
    
    def _is_gender_appropriate(self, scheme: Dict, user_profile: Dict) -> bool:
        """Check if a scheme is appropriate for the user's gender"""
        user_gender = user_profile.get('gender', '').lower()
        
        # If no gender specified, allow all schemes
        if not user_gender:
            return True
        
        # Get scheme content to check for gender-specific terms
        content = (
            scheme.get('scheme_name', '') + ' ' +
            scheme.get('details', '') + ' ' + 
            scheme.get('benefits', '') + ' ' + 
            scheme.get('eligibility', '') + ' ' +
            scheme.get('category', '')
        ).lower()
        
        # Define gender-specific keywords
        women_keywords = [
            'women', 'woman', 'female', 'girl', 'mother', 'maternity', 'maternal',
            'kanya', 'mahila', 'beti', 'daughter', 'widow', 'pregnant', 'pregnancy',
            'lady', 'ladies', 'feminine', 'she', 'her', 'wife', 'sister'
        ]
        
        men_keywords = [
            'men only', 'male only', 'fathers', 'husband', 'son', 'boy', 'brother',
            'masculine', 'he', 'his', 'him'
        ]
        
        # Check for women-specific schemes with stronger detection
        strong_women_keywords = [
            'women', 'woman', 'female', 'girl', 'mother', 'maternity', 'maternal',
            'kanya', 'mahila', 'beti', 'daughter', 'widow', 'pregnant', 'pregnancy',
            'lady', 'ladies', 'wife', 'sister', 'women candidates', 'female candidates'
        ]
        
        strong_men_keywords = [
            'men only', 'male only', 'fathers', 'husband', 'son', 'boy', 'brother'
        ]
        
        # More precise detection - check for explicit women/men targeting
        women_specific = any(keyword in content for keyword in strong_women_keywords)
        men_specific = any(keyword in content for keyword in strong_men_keywords)
        
        # Also check scheme name for gender-specific targeting
        scheme_name_lower = scheme.get('scheme_name', '').lower()
        if any(keyword in scheme_name_lower for keyword in ['women', 'woman', 'female', 'kanya', 'mahila', 'beti']):
            women_specific = True
        if any(keyword in scheme_name_lower for keyword in ['men only', 'male only']):
            men_specific = True
        
        # Filter logic - be more strict
        if user_gender == 'male':
            # Male users should not see women-specific schemes
            if women_specific:
                return False
        elif user_gender == 'female':
            # Female users should not see men-specific schemes  
            if men_specific:
                return False
        
        return True
    
    def get_similar_schemes(self, scheme_id: int, limit: int = 5) -> List[Dict]:
        """Get schemes similar to a given scheme"""
        try:
            # Get the reference scheme
            reference_scheme = self.get_scheme_by_id(scheme_id)
            if not reference_scheme:
                return []
            
            # Use category and key terms for similarity
            category = reference_scheme.get('category', '')
            state = reference_scheme.get('state', '')
            
            # Extract key terms from scheme name and details
            scheme_text = f"{reference_scheme.get('scheme_name', '')} {reference_scheme.get('details', '')}"
            key_terms = self._extract_key_terms(scheme_text)
            
            # Search for similar schemes
            query = ' OR '.join(key_terms[:5]) if key_terms else ''
            
            schemes = self.search_schemes(
                query=query,
                category=category,
                limit=limit + 1  # +1 to exclude the reference scheme itself
            )
            
            # Remove the reference scheme from results
            similar_schemes = [s for s in schemes if s['id'] != scheme_id]
            
            return similar_schemes[:limit]
            
        except Exception as e:
            logger.error(f"Error getting similar schemes: {e}")
            return []
    
    def _extract_key_terms(self, text: str) -> List[str]:
        """Extract key terms from text for similarity matching"""
        # Simple keyword extraction
        words = re.findall(r'\b[a-zA-Z]{4,}\b', text.lower())
        
        # Filter out common words
        stop_words = {'scheme', 'government', 'assistance', 'benefit', 'application', 'under', 'with', 'from', 'this', 'that', 'will', 'shall', 'would', 'should'}
        
        key_terms = [word for word in words if word not in stop_words]
        
        # Return unique terms, limited to most relevant
        return list(set(key_terms))[:10]
    
    def get_database_info(self) -> Dict:
        """Get database information and statistics"""
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            info = {}
            
            # Basic counts
            cursor.execute("SELECT COUNT(*) FROM schemes")
            info['total_schemes'] = cursor.fetchone()[0]
            
            # Category distribution
            cursor.execute("SELECT category, COUNT(*) FROM schemes GROUP BY category ORDER BY COUNT(*) DESC")
            info['categories'] = dict(cursor.fetchall())
            
            # State distribution
            cursor.execute("SELECT state, COUNT(*) FROM schemes GROUP BY state ORDER BY COUNT(*) DESC")
            info['states'] = dict(cursor.fetchall())
            
            # Quality distribution
            cursor.execute("SELECT AVG(quality_score), MIN(quality_score), MAX(quality_score) FROM schemes")
            avg_q, min_q, max_q = cursor.fetchone()
            info['quality_stats'] = {'average': avg_q, 'minimum': min_q, 'maximum': max_q}
            
            conn.close()
            return info
            
        except Exception as e:
            logger.error(f"Error getting database info: {e}")
            return {}

# Test functions
def test_search():
    """Test the search functionality"""
    query_system = CSVSchemeQuery()
    
    print("🔍 Testing search functionality...")
    
    # Test general search
    results = query_system.search_schemes("women empowerment", limit=3)
    print(f"Found {len(results)} schemes for 'women empowerment'")
    
    # Test filtered search
    results = query_system.search_schemes(state="karnataka", limit=3)
    print(f"Found {len(results)} schemes for Karnataka")
    
    # Test personalized recommendations
    user_profile = {
        'age': 28,
        'gender': 'female',
        'state': 'Karnataka',
        'occupation': 'farmer',
        'category': 'Agriculture'
    }
    
    recommendations = query_system.get_personalized_recommendations(user_profile, limit=3)
    print(f"Found {len(recommendations)} personalized recommendations")
    
    print("✅ Search tests completed successfully!")

if __name__ == "__main__":
    test_search()