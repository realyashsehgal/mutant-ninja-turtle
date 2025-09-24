"""
CSV-based Scheme Data Processor for LokSeva 2.0
Processes main_dataset.csv into a clean, searchable database with web enhancement
"""

import pandas as pd
import sqlite3
import os
import re
from typing import Dict, List, Tuple, Optional
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CSVSchemeProcessor:
    def __init__(self, csv_file="main_dataset.csv", db_file="csv_schemes.db"):
        self.csv_file = csv_file
        self.db_file = db_file
        
    def clean_text(self, text: str) -> str:
        """Clean and normalize text data"""
        if pd.isna(text) or text is None:
            return ""
        
        # Convert to string and strip quotes
        text = str(text).strip()
        if text.startswith('"') and text.endswith('"'):
            text = text[1:-1]
        
        # Remove extra whitespace and normalize
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text
    
    def extract_state_from_scheme(self, details: str, level: str) -> str:
        """Extract state information from scheme details"""
        details = details.lower()
        
        # Common state patterns
        state_patterns = {
            'andhra pradesh': ['andhra pradesh', 'andhra', 'ap'],
            'karnataka': ['karnataka'],
            'rajasthan': ['rajasthan'],
            'madhya pradesh': ['madhya pradesh', 'mp'],
            'west bengal': ['west bengal', 'bengal'],
            'chhattisgarh': ['chhattisgarh'],
            'uttar pradesh': ['uttar pradesh', 'up'],
            'tamil nadu': ['tamil nadu'],
            'gujarat': ['gujarat'],
            'maharashtra': ['maharashtra'],
            'kerala': ['kerala'],
            'punjab': ['punjab'],
            'haryana': ['haryana'],
            'bihar': ['bihar'],
            'odisha': ['odisha', 'orissa'],
            'jharkhand': ['jharkhand'],
            'assam': ['assam'],
            'himachal pradesh': ['himachal pradesh'],
            'uttarakhand': ['uttarakhand'],
            'goa': ['goa'],
            'puducherry': ['puducherry', 'pondicherry']
        }
        
        for state, patterns in state_patterns.items():
            for pattern in patterns:
                if pattern in details:
                    return state.title()
        
        # If level is 'State' but no specific state found
        if level.lower() == 'state':
            return 'Various States'
        
        return level if level else 'Central'
    
    def categorize_scheme(self, scheme_category: str, details: str, benefits: str) -> str:
        """Categorize the scheme based on existing category and content"""
        if pd.notna(scheme_category) and scheme_category.strip():
            return self.clean_text(scheme_category)
        
        # Fallback categorization based on content
        content = (details + " " + benefits).lower()
        
        if any(word in content for word in ['women', 'maternity', 'girl', 'mother']):
            return 'Women and Child'
        elif any(word in content for word in ['farmer', 'agriculture', 'crop', 'irrigation']):
            return 'Agriculture, Rural & Environment'
        elif any(word in content for word in ['education', 'student', 'scholarship', 'training']):
            return 'Education & Learning'
        elif any(word in content for word in ['health', 'medical', 'hospital', 'treatment']):
            return 'Health & Wellness'
        elif any(word in content for word in ['employment', 'job', 'skill', 'livelihood']):
            return 'Skills & Employment'
        elif any(word in content for word in ['business', 'entrepreneur', 'msme', 'startup']):
            return 'Business & Entrepreneurship'
        elif any(word in content for word in ['housing', 'shelter', 'construction']):
            return 'Housing & Infrastructure'
        else:
            return 'Social welfare & Empowerment'
    
    def calculate_quality_score(self, row: Dict) -> int:
        """Calculate quality score for the scheme (0-100)"""
        score = 50  # Base score
        
        # Check completeness of key fields
        if row['details'] and len(row['details']) > 100:
            score += 15
        if row['benefits'] and len(row['benefits']) > 50:
            score += 15
        if row['eligibility'] and len(row['eligibility']) > 50:
            score += 10
        if row['application'] and len(row['application']) > 100:
            score += 5
        if row['documents'] and len(row['documents']) > 50:
            score += 5
        
        return min(score, 100)
    
    def process_csv_to_database(self):
        """Process the CSV file and create a clean database"""
        logger.info(f"Processing {self.csv_file}...")
        
        # Read CSV
        try:
            df = pd.read_csv(self.csv_file)
            logger.info(f"Loaded {len(df)} schemes from CSV")
        except Exception as e:
            logger.error(f"Error reading CSV: {e}")
            return False
        
        # Create database connection
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        # Create table with FTS5 support
        cursor.execute('''DROP TABLE IF EXISTS schemes''')
        cursor.execute('''DROP TABLE IF EXISTS schemes_fts''')
        
        cursor.execute('''
        CREATE TABLE schemes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scheme_name TEXT NOT NULL,
            slug TEXT,
            details TEXT,
            benefits TEXT,
            eligibility TEXT,
            application_process TEXT,
            required_documents TEXT,
            level TEXT,
            category TEXT,
            state TEXT,
            tags TEXT,
            quality_score INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        
        # Create FTS5 virtual table for full-text search
        cursor.execute('''
        CREATE VIRTUAL TABLE schemes_fts USING fts5(
            scheme_name, details, benefits, eligibility, category, tags,
            content='schemes',
            content_rowid='id'
        )
        ''')
        
        processed_count = 0
        
        for index, row in df.iterrows():
            try:
                # Clean and process data
                scheme_name = self.clean_text(row['scheme_name'])
                details = self.clean_text(row['details'])
                benefits = self.clean_text(row['benefits'])
                eligibility = self.clean_text(row['eligibility'])
                application = self.clean_text(row['application'])
                documents = self.clean_text(row['documents'])
                level = self.clean_text(row['level'])
                tags = self.clean_text(row['tags'])
                
                # Extract state and categorize
                state = self.extract_state_from_scheme(details, level)
                category = self.categorize_scheme(row.get('schemeCategory', ''), details, benefits)
                
                # Calculate quality score
                quality_score = self.calculate_quality_score({
                    'details': details,
                    'benefits': benefits,
                    'eligibility': eligibility,
                    'application': application,
                    'documents': documents
                })
                
                # Insert into database
                cursor.execute('''
                INSERT INTO schemes (
                    scheme_name, slug, details, benefits, eligibility, 
                    application_process, required_documents, level, 
                    category, state, tags, quality_score
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    scheme_name, row.get('slug', ''), details, benefits, eligibility,
                    application, documents, level, category, state, tags, quality_score
                ))
                
                processed_count += 1
                
                if processed_count % 500 == 0:
                    logger.info(f"Processed {processed_count} schemes...")
                    
            except Exception as e:
                logger.error(f"Error processing row {index}: {e}")
                continue
        
        # Populate FTS5 table
        cursor.execute('INSERT INTO schemes_fts(schemes_fts) VALUES("rebuild")')
        
        # Create indexes
        cursor.execute('CREATE INDEX idx_schemes_category ON schemes(category)')
        cursor.execute('CREATE INDEX idx_schemes_state ON schemes(state)')
        cursor.execute('CREATE INDEX idx_schemes_level ON schemes(level)')
        cursor.execute('CREATE INDEX idx_schemes_quality ON schemes(quality_score)')
        
        conn.commit()
        conn.close()
        
        logger.info(f"✅ Successfully processed {processed_count} schemes into {self.db_file}")
        return True
    
    def get_database_stats(self):
        """Get statistics about the processed database"""
        if not os.path.exists(self.db_file):
            return "Database not found. Please run processing first."
        
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        stats = {}
        
        # Count total schemes
        cursor.execute('SELECT COUNT(*) FROM schemes')
        stats['total_schemes'] = cursor.fetchone()[0]
        
        # Count by category
        cursor.execute('SELECT category, COUNT(*) FROM schemes GROUP BY category ORDER BY COUNT(*) DESC')
        stats['by_category'] = cursor.fetchall()
        
        # Count by state
        cursor.execute('SELECT state, COUNT(*) FROM schemes GROUP BY state ORDER BY COUNT(*) DESC LIMIT 10')
        stats['by_state'] = cursor.fetchall()
        
        # Quality distribution
        cursor.execute('SELECT AVG(quality_score), MIN(quality_score), MAX(quality_score) FROM schemes')
        avg_q, min_q, max_q = cursor.fetchone()
        stats['quality'] = {'avg': avg_q, 'min': min_q, 'max': max_q}
        
        conn.close()
        return stats

def main():
    """Main function to process the CSV data"""
    processor = CSVSchemeProcessor()
    
    if processor.process_csv_to_database():
        print("\n📊 Database Statistics:")
        stats = processor.get_database_stats()
        
        print(f"Total schemes: {stats['total_schemes']}")
        print(f"Average quality score: {stats['quality']['avg']:.1f}")
        
        print("\nTop categories:")
        for category, count in stats['by_category'][:5]:
            print(f"  {category}: {count}")
        
        print("\nTop states:")
        for state, count in stats['by_state'][:5]:
            print(f"  {state}: {count}")

if __name__ == "__main__":
    main()