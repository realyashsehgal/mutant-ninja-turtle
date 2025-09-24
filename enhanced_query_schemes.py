"""
Enhanced Query System for the new database structure
Supports both the enhanced schemes database and web search integration
"""

import sqlite3
import json
from typing import List, Dict, Optional
from pathlib import Path

class EnhancedSchemeSearcher:
    """Advanced search and query interface for the enhanced schemes database"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._ensure_fts_table()
    
    def _ensure_fts_table(self):
        """Create FTS table if it doesn't exist"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Create FTS5 table for full-text search
            cursor.execute('''
                CREATE VIRTUAL TABLE IF NOT EXISTS schemes_fts USING fts5(
                    scheme_name, objective, benefits, eligibility, application_process,
                    content='schemes', content_rowid='id'
                )
            ''')
            
            # Populate FTS table if empty
            cursor.execute("SELECT COUNT(*) FROM schemes_fts")
            if cursor.fetchone()[0] == 0:
                cursor.execute('''
                    INSERT INTO schemes_fts(rowid, scheme_name, objective, benefits, eligibility, application_process)
                    SELECT id, scheme_name, objective, benefits, eligibility, application_process FROM schemes
                ''')
            
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Warning: Could not create FTS table: {e}")
    
    def search_schemes(self, query: str, limit: int = 20) -> List[Dict]:
        """Full-text search across schemes with fallback"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Sanitize query for FTS5
        sanitized_query = self._sanitize_fts_query(query)
        
        if not sanitized_query:
            conn.close()
            return []
        
        try:
            # Try FTS5 search first
            cursor.execute('''
                SELECT s.*, 
                       CASE WHEN s.web_search_data IS NOT NULL AND s.web_search_data != '' 
                            THEN 1 ELSE 0 END as has_web_data
                FROM schemes s
                JOIN schemes_fts ON s.id = schemes_fts.rowid
                WHERE schemes_fts MATCH ?
                ORDER BY s.quality_score DESC, s.scheme_name
                LIMIT ?
            ''', (sanitized_query, limit))
            
            results = [dict(row) for row in cursor.fetchall()]
            
        except sqlite3.OperationalError as e:
            print(f"FTS search error: {e}, falling back to LIKE search")
            # Fallback to LIKE search
            cursor.execute('''
                SELECT *, 
                       CASE WHEN web_search_data IS NOT NULL AND web_search_data != '' 
                            THEN 1 ELSE 0 END as has_web_data
                FROM schemes 
                WHERE scheme_name LIKE ? OR objective LIKE ? OR benefits LIKE ?
                ORDER BY quality_score DESC, scheme_name
                LIMIT ?
            ''', (f'%{query}%', f'%{query}%', f'%{query}%', limit))
            results = [dict(row) for row in cursor.fetchall()]
        
        conn.close()
        
        # Parse web search data
        for result in results:
            if result.get('web_search_data'):
                try:
                    result['web_data'] = json.loads(result['web_search_data'])
                except:
                    result['web_data'] = {}
            else:
                result['web_data'] = {}
        
        return results
    
    def filter_by_category(self, category: str, limit: int = 20) -> List[Dict]:
        """Filter schemes by category"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT *, 
                   CASE WHEN web_search_data IS NOT NULL AND web_search_data != '' 
                        THEN 1 ELSE 0 END as has_web_data
            FROM schemes 
            WHERE category = ? 
            ORDER BY quality_score DESC, scheme_name
            LIMIT ?
        ''', (category, limit))
        
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        # Parse web search data
        for result in results:
            if result.get('web_search_data'):
                try:
                    result['web_data'] = json.loads(result['web_search_data'])
                except:
                    result['web_data'] = {}
            else:
                result['web_data'] = {}
        
        return results
    
    def filter_by_state(self, state: str, limit: int = 20) -> List[Dict]:
        """Filter schemes by state"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT *, 
                   CASE WHEN web_search_data IS NOT NULL AND web_search_data != '' 
                        THEN 1 ELSE 0 END as has_web_data
            FROM schemes 
            WHERE state LIKE ? OR state = 'Pan-India'
            ORDER BY 
                CASE WHEN state = ? THEN 1 ELSE 2 END,
                quality_score DESC, 
                scheme_name
            LIMIT ?
        ''', (f'%{state}%', state, limit))
        
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        # Parse web search data
        for result in results:
            if result.get('web_search_data'):
                try:
                    result['web_data'] = json.loads(result['web_search_data'])
                except:
                    result['web_data'] = {}
            else:
                result['web_data'] = {}
        
        return results
    
    def get_scheme_by_id(self, scheme_id: int) -> Optional[Dict]:
        """Get a specific scheme by ID with web search data"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT *, 
                   CASE WHEN web_search_data IS NOT NULL AND web_search_data != '' 
                        THEN 1 ELSE 0 END as has_web_data
            FROM schemes 
            WHERE id = ?
        ''', (scheme_id,))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            result_dict = dict(result)
            if result_dict.get('web_search_data'):
                try:
                    result_dict['web_data'] = json.loads(result_dict['web_search_data'])
                except:
                    result_dict['web_data'] = {}
            else:
                result_dict['web_data'] = {}
            return result_dict
        
        return None
    
    def get_categories(self) -> List[Dict]:
        """Get all categories with counts"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT category, COUNT(*) as count,
                   AVG(quality_score) as avg_quality
            FROM schemes 
            WHERE category IS NOT NULL AND category != ''
            GROUP BY category 
            ORDER BY count DESC
        ''')
        
        results = [
            {
                'category': row[0], 
                'count': row[1],
                'avg_quality': round(row[2], 1) if row[2] else 0
            } 
            for row in cursor.fetchall()
        ]
        conn.close()
        return results
    
    def get_states(self) -> List[Dict]:
        """Get all states with counts"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT state, COUNT(*) as count,
                   AVG(quality_score) as avg_quality
            FROM schemes 
            WHERE state IS NOT NULL AND state != ''
            GROUP BY state 
            ORDER BY count DESC
        ''')
        
        results = [
            {
                'state': row[0], 
                'count': row[1],
                'avg_quality': round(row[2], 1) if row[2] else 0
            } 
            for row in cursor.fetchall()
        ]
        conn.close()
        return results
    
    def get_database_stats(self) -> Dict:
        """Get database statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        stats = {}
        
        # Total schemes
        cursor.execute("SELECT COUNT(*) FROM schemes")
        stats['total_schemes'] = cursor.fetchone()[0]
        
        # Schemes with web data
        cursor.execute("SELECT COUNT(*) FROM schemes WHERE web_search_data IS NOT NULL AND web_search_data != ''")
        stats['schemes_with_web_data'] = cursor.fetchone()[0]
        
        # Quality distribution
        cursor.execute('''
            SELECT 
                SUM(CASE WHEN quality_score >= 75 THEN 1 ELSE 0 END) as high_quality,
                SUM(CASE WHEN quality_score >= 50 AND quality_score < 75 THEN 1 ELSE 0 END) as medium_quality,
                SUM(CASE WHEN quality_score < 50 THEN 1 ELSE 0 END) as low_quality
            FROM schemes
        ''')
        quality_row = cursor.fetchone()
        stats['quality_distribution'] = {
            'high_quality': quality_row[0],
            'medium_quality': quality_row[1],
            'low_quality': quality_row[2]
        }
        
        conn.close()
        return stats
    
    def _sanitize_fts_query(self, query: str) -> str:
        """Sanitize query string for FTS5 to avoid syntax errors"""
        if not query or not query.strip():
            return ""
        
        # Remove or escape FTS5 special characters
        special_chars = ['?', '*', '^', '$', '+', '[', ']', '{', '}', '|', '\\']
        
        sanitized = query.strip()
        
        # Remove problematic characters
        for char in special_chars:
            sanitized = sanitized.replace(char, ' ')
        
        # Handle quotes - remove unmatched quotes
        quote_count = sanitized.count('"')
        if quote_count % 2 != 0:
            sanitized = sanitized.replace('"', '')
        
        # Remove parentheses that might cause issues
        sanitized = sanitized.replace('(', ' ').replace(')', ' ')
        
        # Clean up multiple spaces and trim
        sanitized = ' '.join(sanitized.split())
        
        # If query is too short after cleaning, return empty
        if len(sanitized.strip()) < 2:
            return ""
        
        return sanitized

def main():
    """Test the enhanced search system"""
    db_path = "enhanced_schemes.db"
    searcher = EnhancedSchemeSearcher(db_path)
    
    # Test search
    print("Testing search functionality...")
    
    # Search for schemes
    results = searcher.search_schemes("education scholarship", limit=5)
    print(f"Found {len(results)} schemes for 'education scholarship'")
    
    for result in results[:2]:
        print(f"- {result['scheme_name']} ({result['state']}) - Quality: {result['quality_score']}")
        if result.get('web_data'):
            print(f"  Has web data: {result['web_data'].get('search_query', 'N/A')}")
    
    # Get statistics
    stats = searcher.get_database_stats()
    print(f"\nDatabase Statistics:")
    print(f"Total schemes: {stats['total_schemes']}")
    print(f"Schemes with web data: {stats['schemes_with_web_data']}")
    print(f"Quality distribution: {stats['quality_distribution']}")

if __name__ == "__main__":
    main()