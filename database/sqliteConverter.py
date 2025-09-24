import sqlite3
import os
import sys
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import json

try:
    import pdfplumber
except ImportError:
    print("Installing pdfplumber...")
    os.system("pip install pdfplumber")
    import pdfplumber


class SchemeExtractor:
    """Extract structured data from government scheme PDFs"""
    
    def __init__(self):
        self.setup_patterns()
    
    def setup_patterns(self):
        """Define regex patterns for extracting scheme information"""
        self.patterns = {
            'title': [
                r'(?:scheme|yojana|program|programme)[\s\-:]*([^\n]{10,100})',
                r'^([A-Z][^.!?]*(?:scheme|yojana|program|programme)[^.!?]*)',
                r'title[\s\-:]*([^\n]{10,100})',
                r'^([^.!?\n]{20,100})',
            ],
            'ministry': [
                r'ministry[\s\-:]*(?:of\s+)?([^\n]{5,50})',
                r'department[\s\-:]*(?:of\s+)?([^\n]{5,50})',
                r'govt[\s\-:]*(?:of\s+)?([^\n]{5,30})',
                r'government[\s\-:]*(?:of\s+)?([^\n]{5,30})',
            ],
            'objective': [
                r'objective[s]?[\s\-:]*([^.]{20,300})',
                r'aim[s]?[\s\-:]*([^.]{20,300})',
                r'purpose[\s\-:]*([^.]{20,300})',
            ],
            'eligibility': [
                r'eligibility[\s\-:]*([^.]{20,500})',
                r'eligible[\s\-:]*([^.]{20,500})',
                r'criteria[\s\-:]*([^.]{20,500})',
                r'qualification[s]?[\s\-:]*([^.]{20,500})',
            ],
            'benefits': [
                r'benefit[s]?[\s\-:]*([^.]{20,500})',
                r'assistance[\s\-:]*([^.]{20,500})',
                r'amount[\s\-:]*([^.]{10,200})',
                r'financial[\s\-:]*([^.]{20,300})',
            ],
            'application': [
                r'application[\s\-:]*([^.]{20,500})',
                r'apply[\s\-:]*([^.]{20,500})',
                r'procedure[\s\-:]*([^.]{20,500})',
                r'process[\s\-:]*([^.]{20,500})',
            ],
            'state': [
                r'(?:state|pradesh|rajya)[\s\-:]*([a-zA-Z\s]{3,30})',
                r'uttar\s+pradesh|up(?:\s|$)',
                r'maharashtra',
                r'karnataka',
                r'gujarat',
                r'rajasthan',
                r'madhya\s+pradesh|mp(?:\s|$)',
                r'tamil\s+nadu',
                r'kerala',
                r'bihar',
                r'west\s+bengal',
                r'andhra\s+pradesh',
                r'telangana',
                r'odisha',
                r'haryana',
                r'punjab',
                r'himachal\s+pradesh',
                r'jharkhand',
                r'chhattisgarh',
                r'assam',
                r'goa',
                r'uttarakhand',
                r'jammu\s+and\s+kashmir',
                r'delhi',
            ]
        }
    
    def clean_text(self, text: str) -> str:
        """Clean extracted text"""
        if not text:
            return ""
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text.strip())
        # Remove special characters at start/end
        text = re.sub(r'^[^\w]+|[^\w]+$', '', text)
        return text[:500]  # Limit length
    
    def extract_field(self, text: str, field: str) -> str:
        """Extract a specific field from text using patterns"""
        text_lower = text.lower()
        patterns = self.patterns.get(field, [])
        
        for pattern in patterns:
            matches = re.finditer(pattern, text_lower, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                result = match.group(1) if match.groups() else match.group(0)
                result = self.clean_text(result)
                if len(result) > 5:  # Ensure meaningful content
                    return result
        return ""
    
    def detect_scheme_category(self, text: str) -> str:
        """Detect scheme category based on content"""
        text_lower = text.lower()
        categories = {
            'education': ['education', 'scholarship', 'student', 'school', 'college', 'university', 'study'],
            'health': ['health', 'medical', 'hospital', 'treatment', 'medicine', 'healthcare'],
            'agriculture': ['agriculture', 'farmer', 'crop', 'farming', 'agricultural', 'kisan'],
            'employment': ['employment', 'job', 'skill', 'training', 'rojgar', 'employment'],
            'housing': ['housing', 'house', 'home', 'shelter', 'awas', 'ghar'],
            'women': ['women', 'mahila', 'girl', 'female', 'mother'],
            'pension': ['pension', 'old age', 'senior citizen', 'elderly'],
            'disability': ['disability', 'disabled', 'handicapped', 'divyang'],
            'tribal': ['tribal', 'adivasi', 'st', 'scheduled tribe'],
            'sc': ['sc', 'scheduled caste', 'dalit'],
            'minority': ['minority', 'muslim', 'christian', 'sikh', 'buddhist'],
        }
        
        for category, keywords in categories.items():
            if any(keyword in text_lower for keyword in keywords):
                return category
        return 'general'
    
    def extract_scheme_data(self, pdf_path: Path) -> Dict:
        """Extract structured data from a single PDF"""
        try:
            with pdfplumber.open(pdf_path) as pdf:
                # Extract text from all pages
                full_text = ""
                for page in pdf.pages[:5]:  # Limit to first 5 pages for performance
                    text = page.extract_text()
                    if text:
                        full_text += text + "\n"
                
                if not full_text.strip():
                    return None
                
                # Extract structured fields
                scheme_data = {
                    'filename': pdf_path.name,
                    'file_path': str(pdf_path),
                    'title': self.extract_field(full_text, 'title') or pdf_path.stem.replace('-', ' ').replace('_', ' ').title(),
                    'ministry': self.extract_field(full_text, 'ministry'),
                    'objective': self.extract_field(full_text, 'objective'),
                    'eligibility': self.extract_field(full_text, 'eligibility'),
                    'benefits': self.extract_field(full_text, 'benefits'),
                    'application_process': self.extract_field(full_text, 'application'),
                    'state': self.extract_field(full_text, 'state'),
                    'category': self.detect_scheme_category(full_text),
                    'full_text': full_text[:2000],  # Store limited text for search
                    'created_at': datetime.now().isoformat(),
                    'file_size': pdf_path.stat().st_size,
                }
                
                return scheme_data
                
        except Exception as e:
            print(f"Error processing {pdf_path}: {str(e)}")
            return None


class SQLiteSchemeDB:
    """SQLite database for government schemes"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize database with proper schema"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Create schemes table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS schemes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT UNIQUE,
                file_path TEXT,
                title TEXT,
                ministry TEXT,
                objective TEXT,
                eligibility TEXT,
                benefits TEXT,
                application_process TEXT,
                state TEXT,
                category TEXT,
                full_text TEXT,
                created_at TEXT,
                file_size INTEGER,
                processed_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create search indexes
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_title ON schemes(title)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_category ON schemes(category)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_state ON schemes(state)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_ministry ON schemes(ministry)')
        
        # Create FTS virtual table for full-text search
        cursor.execute('''
            CREATE VIRTUAL TABLE IF NOT EXISTS schemes_fts USING fts5(
                title, ministry, objective, eligibility, benefits, 
                application_process, full_text, content='schemes', content_rowid='id'
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def insert_scheme(self, scheme_data: Dict) -> bool:
        """Insert scheme data into database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Insert into main table
            cursor.execute('''
                INSERT OR REPLACE INTO schemes 
                (filename, file_path, title, ministry, objective, eligibility, 
                 benefits, application_process, state, category, full_text, 
                 created_at, file_size)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                scheme_data['filename'],
                scheme_data['file_path'],
                scheme_data['title'],
                scheme_data['ministry'],
                scheme_data['objective'],
                scheme_data['eligibility'],
                scheme_data['benefits'],
                scheme_data['application_process'],
                scheme_data['state'],
                scheme_data['category'],
                scheme_data['full_text'],
                scheme_data['created_at'],
                scheme_data['file_size'],
            ))
            
            # Insert into FTS table
            cursor.execute('''
                INSERT OR REPLACE INTO schemes_fts 
                (rowid, title, ministry, objective, eligibility, benefits, 
                 application_process, full_text)
                VALUES (last_insert_rowid(), ?, ?, ?, ?, ?, ?, ?)
            ''', (
                scheme_data['title'],
                scheme_data['ministry'],
                scheme_data['objective'],
                scheme_data['eligibility'],
                scheme_data['benefits'],
                scheme_data['application_process'],
                scheme_data['full_text'],
            ))
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            print(f"Error inserting scheme: {str(e)}")
            return False
    
    def get_stats(self) -> Dict:
        """Get database statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) FROM schemes')
        total_schemes = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(DISTINCT category) FROM schemes WHERE category IS NOT NULL')
        categories = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(DISTINCT state) FROM schemes WHERE state IS NOT NULL AND state != ""')
        states = cursor.fetchone()[0]
        
        cursor.execute('SELECT category, COUNT(*) FROM schemes GROUP BY category ORDER BY COUNT(*) DESC LIMIT 10')
        top_categories = cursor.fetchall()
        
        conn.close()
        
        return {
            'total_schemes': total_schemes,
            'categories': categories,
            'states': states,
            'top_categories': top_categories,
        }


def process_all_pdfs(pdf_dir: str, db_path: str, max_files: int = 0):
    """Process all PDFs in directory and populate SQLite database"""
    
    print(f"Initializing scheme extraction...")
    extractor = SchemeExtractor()
    db = SQLiteSchemeDB(db_path)
    
    pdf_path = Path(pdf_dir)
    pdf_files = list(pdf_path.glob("*.pdf"))
    
    if max_files > 0:
        pdf_files = pdf_files[:max_files]
    
    total_files = len(pdf_files)
    print(f"Found {total_files} PDF files to process")
    
    processed = 0
    errors = 0
    
    for i, pdf_file in enumerate(pdf_files, 1):
        try:
            print(f"Processing {i}/{total_files}: {pdf_file.name}")
            
            scheme_data = extractor.extract_scheme_data(pdf_file)
            if scheme_data:
                if db.insert_scheme(scheme_data):
                    processed += 1
                else:
                    errors += 1
            else:
                errors += 1
                
            # Progress update every 100 files
            if i % 100 == 0:
                print(f"Progress: {i}/{total_files} ({(i/total_files)*100:.1f}%) - Processed: {processed}, Errors: {errors}")
                
        except KeyboardInterrupt:
            print(f"\nProcessing interrupted by user at file {i}")
            break
        except Exception as e:
            print(f"Unexpected error processing {pdf_file.name}: {str(e)}")
            errors += 1
    
    print(f"\nProcessing complete!")
    print(f"Total files: {total_files}")
    print(f"Successfully processed: {processed}")
    print(f"Errors: {errors}")
    
    # Show database stats
    stats = db.get_stats()
    print(f"\nDatabase Statistics:")
    print(f"Total schemes in DB: {stats['total_schemes']}")
    print(f"Categories: {stats['categories']}")
    print(f"States: {stats['states']}")
    print(f"Top categories: {stats['top_categories'][:5]}")


def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Convert PDF schemes to SQLite database")
    parser.add_argument("--pdf-dir", default="d:/CODING/LokSeva 2.0/database/pdfs", help="Directory containing PDF files")
    parser.add_argument("--db-path", default="d:/CODING/LokSeva 2.0/schemes_database.db", help="Output SQLite database path")
    parser.add_argument("--max-files", type=int, default=0, help="Maximum files to process (0 = all)")
    parser.add_argument("--test", action="store_true", help="Test mode - process only 10 files")
    
    args = parser.parse_args()
    
    if args.test:
        args.max_files = 10
        print("Running in test mode - processing only 10 files")
    
    if not os.path.exists(args.pdf_dir):
        print(f"Error: PDF directory not found: {args.pdf_dir}")
        return 1
    
    print(f"PDF Directory: {args.pdf_dir}")
    print(f"Database Path: {args.db_path}")
    
    process_all_pdfs(args.pdf_dir, args.db_path, args.max_files)
    return 0


if __name__ == "__main__":
    sys.exit(main())
