import sqlite3
import json
from typing import List, Dict, Optional
from pathlib import Path


class SchemeSearcher:
    """Search and query interface for the schemes database"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
    
    def _sanitize_fts_query(self, query: str) -> str:
        """Sanitize query string for FTS5 to avoid syntax errors"""
        if not query or not query.strip():
            return ""
        
        # Remove or escape FTS5 special characters that cause syntax errors
        # FTS5 special characters: " * ? . ^ $ + - ( ) [ ] { } | \ 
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
        
        # If query is too short after cleaning, return original for LIKE fallback
        if len(sanitized.strip()) < 2:
            return ""
        
        return sanitized
        
    def search_schemes(self, query: str, limit: int = 20) -> List[Dict]:
        """Full-text search across schemes"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Sanitize query for FTS5
        sanitized_query = self._sanitize_fts_query(query)
        
        if not sanitized_query:
            # If query becomes empty after sanitization, return empty results
            conn.close()
            return []
        
        try:
            # Use FTS for full-text search
            cursor.execute('''
                SELECT s.*, highlight(schemes_fts, 0, '<b>', '</b>') as title_highlight
                FROM schemes s
                JOIN schemes_fts ON s.id = schemes_fts.rowid
                WHERE schemes_fts MATCH ?
                ORDER BY rank
                LIMIT ?
            ''', (sanitized_query, limit))
            
            results = [dict(row) for row in cursor.fetchall()]
        except sqlite3.OperationalError as e:
            print(f"FTS search error with query '{sanitized_query}': {e}")
            # Fallback to LIKE search
            cursor.execute('''
                SELECT * FROM schemes 
                WHERE title LIKE ? OR objective LIKE ? OR benefits LIKE ?
                ORDER BY title
                LIMIT ?
            ''', (f'%{query}%', f'%{query}%', f'%{query}%', limit))
            results = [dict(row) for row in cursor.fetchall()]
        
        conn.close()
        return results
    
    def filter_by_category(self, category: str, limit: int = 20) -> List[Dict]:
        """Filter schemes by category"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM schemes 
            WHERE category = ? 
            ORDER BY title
            LIMIT ?
        ''', (category, limit))
        
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return results
    
    def filter_by_state(self, state: str, limit: int = 20) -> List[Dict]:
        """Filter schemes by state"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM schemes 
            WHERE state LIKE ? 
            ORDER BY title
            LIMIT ?
        ''', (f'%{state}%', limit))
        
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return results
    
    def get_scheme_by_id(self, scheme_id: int) -> Optional[Dict]:
        """Get a specific scheme by ID"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM schemes WHERE id = ?', (scheme_id,))
        result = cursor.fetchone()
        conn.close()
        
        return dict(result) if result else None
    
    def get_categories(self) -> List[Dict]:
        """Get all categories with counts"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT category, COUNT(*) as count 
            FROM schemes 
            WHERE category IS NOT NULL AND category != ''
            GROUP BY category 
            ORDER BY count DESC
        ''')
        
        results = [{'category': row[0], 'count': row[1]} for row in cursor.fetchall()]
        conn.close()
        return results
    
    def get_states(self) -> List[Dict]:
        """Get all states with counts"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT state, COUNT(*) as count 
            FROM schemes 
            WHERE state IS NOT NULL AND state != ''
            GROUP BY state 
            ORDER BY count DESC
        ''')
        
        results = [{'state': row[0], 'count': row[1]} for row in cursor.fetchall()]
        conn.close()
        return results
    
    def get_statistics(self) -> Dict:
        """Get database statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Total schemes
        cursor.execute('SELECT COUNT(*) FROM schemes')
        total = cursor.fetchone()[0]
        
        # By category
        cursor.execute('''
            SELECT category, COUNT(*) 
            FROM schemes 
            WHERE category IS NOT NULL 
            GROUP BY category 
            ORDER BY COUNT(*) DESC 
            LIMIT 10
        ''')
        top_categories = cursor.fetchall()
        
        # By state
        cursor.execute('''
            SELECT state, COUNT(*) 
            FROM schemes 
            WHERE state IS NOT NULL AND state != ''
            GROUP BY state 
            ORDER BY COUNT(*) DESC 
            LIMIT 10
        ''')
        top_states = cursor.fetchall()
        
        # Recent additions
        cursor.execute('''
            SELECT COUNT(*) 
            FROM schemes 
            WHERE processed_at >= datetime('now', '-1 day')
        ''')
        recent = cursor.fetchone()[0]
        
        conn.close()
        
        return {
            'total_schemes': total,
            'recent_additions': recent,
            'top_categories': top_categories,
            'top_states': top_states,
        }


def main():
    """Interactive CLI for querying schemes"""
    import sys
    
    db_path = "d:/CODING/LokSeva 2.0/schemes_database.db"
    
    if not Path(db_path).exists():
        print(f"Database not found: {db_path}")
        print("Run the converter first: python database/sqliteConverter.py")
        return 1
    
    searcher = SchemeSearcher(db_path)
    
    print("=== Government Schemes Database Query Interface ===")
    print("Commands:")
    print("  search <query>     - Full-text search")
    print("  category <name>    - Filter by category")
    print("  state <name>       - Filter by state")
    print("  categories         - List all categories")
    print("  states            - List all states")
    print("  stats             - Show database statistics")
    print("  quit              - Exit")
    print()
    
    while True:
        try:
            command = input("Query> ").strip()
            
            if not command or command.lower() == 'quit':
                break
            
            parts = command.split(' ', 1)
            cmd = parts[0].lower()
            arg = parts[1] if len(parts) > 1 else ""
            
            if cmd == 'search':
                if not arg:
                    print("Usage: search <query>")
                    continue
                results = searcher.search_schemes(arg)
                print(f"\nFound {len(results)} schemes:")
                for i, scheme in enumerate(results[:10], 1):
                    print(f"{i}. {scheme['title']} ({scheme['category']}) - {scheme['state']}")
            
            elif cmd == 'category':
                if not arg:
                    print("Usage: category <name>")
                    continue
                results = searcher.filter_by_category(arg)
                print(f"\nFound {len(results)} schemes in '{arg}' category:")
                for i, scheme in enumerate(results[:10], 1):
                    print(f"{i}. {scheme['title']} - {scheme['state']}")
            
            elif cmd == 'state':
                if not arg:
                    print("Usage: state <name>")
                    continue
                results = searcher.filter_by_state(arg)
                print(f"\nFound {len(results)} schemes for '{arg}':")
                for i, scheme in enumerate(results[:10], 1):
                    print(f"{i}. {scheme['title']} ({scheme['category']})")
            
            elif cmd == 'categories':
                categories = searcher.get_categories()
                print("\nAll Categories:")
                for cat in categories[:20]:
                    print(f"  {cat['category']}: {cat['count']} schemes")
            
            elif cmd == 'states':
                states = searcher.get_states()
                print("\nAll States:")
                for state in states[:20]:
                    print(f"  {state['state']}: {state['count']} schemes")
            
            elif cmd == 'stats':
                stats = searcher.get_statistics()
                print(f"\nDatabase Statistics:")
                print(f"Total schemes: {stats['total_schemes']}")
                print(f"Recent additions: {stats['recent_additions']}")
                print(f"\nTop Categories:")
                for cat, count in stats['top_categories']:
                    print(f"  {cat}: {count}")
                print(f"\nTop States:")
                for state, count in stats['top_states']:
                    print(f"  {state}: {count}")
            
            else:
                print(f"Unknown command: {cmd}")
            
            print()
            
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"Error: {str(e)}")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())