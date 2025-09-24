"""
Enhanced Scheme System with Web Search Integration
Processes pdf_data.db and adds web search capabilities for more comprehensive scheme information
"""

import sqlite3
import re
import requests
import json
from typing import List, Dict, Optional
from pathlib import Path
import time

class EnhancedSchemeProcessor:
    """Process PDF data and enhance with web search"""
    
    def __init__(self, pdf_db_path: str, schemes_db_path: str):
        self.pdf_db_path = pdf_db_path
        self.schemes_db_path = schemes_db_path
        
    def extract_scheme_name(self, content: str) -> str:
        """Extract scheme name from the beginning of content"""
        if not content:
            return "Unknown Scheme"
        
        # Look for scheme name patterns at the beginning
        lines = content.split('\n')
        first_line = lines[0].strip() if lines else ""
        
        # Remove common prefixes that are artifacts
        prefixes_to_remove = [
            "Are you sure you want to sign out?CancelSign OutEngEnglish",
            "Sign InBackDetailsBenefitsEligibility",
            "Something went wrong. Please try again later."
        ]
        
        for prefix in prefixes_to_remove:
            if first_line.startswith(prefix):
                # Look for the actual scheme name after artifacts
                remaining = first_line[len(prefix):].strip()
                if remaining:
                    first_line = remaining
                    break
        
        # Extract scheme name (usually ends with "Scheme")
        scheme_match = re.search(r'([^\.]+?Scheme)', first_line, re.IGNORECASE)
        if scheme_match:
            scheme_name = scheme_match.group(1).strip()
            # Clean up common artifacts
            scheme_name = re.sub(r'^[^A-Za-z0-9]*', '', scheme_name)  # Remove leading symbols
            return scheme_name
        
        # Fallback: take first meaningful words
        words = first_line.split()[:8]  # Take first 8 words
        scheme_name = ' '.join(words)
        
        # Clean up
        scheme_name = re.sub(r'[^\w\s%-]', ' ', scheme_name)  # Keep only alphanumeric, spaces, -, %
        scheme_name = ' '.join(scheme_name.split())  # Clean whitespace
        
        return scheme_name[:100] if scheme_name else "Unknown Scheme"
    
    def clean_content(self, content: str) -> Dict[str, str]:
        """Clean and structure the PDF content"""
        if not content:
            return {}
        
        # Remove common PDF artifacts
        artifacts = [
            r'Are you sure you want to sign out\?CancelSign Out.*?',
            r'Something went wrong\. Please try again later\.Ok',
            r'You need to sign in before applying for schemes.*?',
            r'©2024Powered byDigital India Corporation.*',
            r'Last Updated On.*?v-[\d\.]+',
            r'Quick Links.*?Useful Links.*?',
            r'Get in touch.*?24303714'
        ]
        
        cleaned_content = content
        for artifact in artifacts:
            cleaned_content = re.sub(artifact, '', cleaned_content, flags=re.DOTALL | re.IGNORECASE)
        
        # Extract structured information
        sections = {}
        
        # Extract objective/introduction
        intro_match = re.search(r'(Introduction:|Objective.*?:)(.*?)(?=Benefits|Eligibility|Application)', 
                               cleaned_content, re.DOTALL | re.IGNORECASE)
        if intro_match:
            sections['objective'] = self._clean_text(intro_match.group(2))
        
        # Extract benefits
        benefits_match = re.search(r'Benefits(.*?)(?=Eligibility|Application|Documents)', 
                                 cleaned_content, re.DOTALL | re.IGNORECASE)
        if benefits_match:
            sections['benefits'] = self._clean_text(benefits_match.group(1))
        
        # Extract eligibility
        eligibility_match = re.search(r'Eligibility(.*?)(?=Exclusions|Application|Documents)', 
                                    cleaned_content, re.DOTALL | re.IGNORECASE)
        if eligibility_match:
            sections['eligibility'] = self._clean_text(eligibility_match.group(1))
        
        # Extract application process
        application_match = re.search(r'Application Process(.*?)(?=Documents|Frequently|Sources)', 
                                    cleaned_content, re.DOTALL | re.IGNORECASE)
        if application_match:
            sections['application_process'] = self._clean_text(application_match.group(1))
        
        return sections
    
    def _clean_text(self, text: str) -> str:
        """Clean individual text sections"""
        if not text:
            return ""
        
        # Remove Unicode artifacts
        text = re.sub(r'[^\x00-\x7F]+', ' ', text)
        
        # Remove excessive whitespace
        text = ' '.join(text.split())
        
        # Limit length
        return text[:500] if len(text) > 500 else text
    
    def process_pdf_data_to_schemes(self):
        """Process PDF data and create structured schemes table"""
        # Connect to PDF database
        pdf_conn = sqlite3.connect(self.pdf_db_path)
        pdf_cursor = pdf_conn.cursor()
        
        # Create or connect to schemes database
        schemes_conn = sqlite3.connect(self.schemes_db_path)
        schemes_cursor = schemes_conn.cursor()
        
        # Create enhanced schemes table
        schemes_cursor.execute('''
            CREATE TABLE IF NOT EXISTS schemes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scheme_name TEXT NOT NULL,
                pdf_source TEXT,
                state TEXT,
                category TEXT,
                objective TEXT,
                benefits TEXT,
                eligibility TEXT,
                application_process TEXT,
                web_search_data TEXT,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                quality_score INTEGER DEFAULT 0
            )
        ''')
        
        # Get all PDF data
        pdf_cursor.execute("SELECT id, pdf_name, content FROM pdfs")
        pdf_data = pdf_cursor.fetchall()
        
        print(f"Processing {len(pdf_data)} PDF records...")
        
        processed_count = 0
        for pdf_id, pdf_name, content in pdf_data:
            try:
                # Extract scheme name
                scheme_name = self.extract_scheme_name(content)
                
                # Clean and structure content
                structured_data = self.clean_content(content)
                
                # Determine state from content or PDF name
                state = self._extract_state(content, pdf_name)
                
                # Determine category
                category = self._determine_category(scheme_name, content)
                
                # Calculate quality score
                quality_score = self._calculate_quality_score(structured_data)
                
                # Insert into schemes table
                schemes_cursor.execute('''
                    INSERT INTO schemes (
                        scheme_name, pdf_source, state, category, 
                        objective, benefits, eligibility, application_process, quality_score
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    scheme_name,
                    pdf_name,
                    state,
                    category,
                    structured_data.get('objective', ''),
                    structured_data.get('benefits', ''),
                    structured_data.get('eligibility', ''),
                    structured_data.get('application_process', ''),
                    quality_score
                ))
                
                processed_count += 1
                if processed_count % 100 == 0:
                    print(f"Processed {processed_count} schemes...")
                    
            except Exception as e:
                print(f"Error processing PDF {pdf_id}: {e}")
                continue
        
        schemes_conn.commit()
        pdf_conn.close()
        schemes_conn.close()
        
        print(f"✅ Successfully processed {processed_count} schemes into database")
        return processed_count
    
    def _extract_state(self, content: str, pdf_name: str) -> str:
        """Extract state information from content or filename"""
        # Common state names to look for
        states = [
            'Andhra Pradesh', 'Arunachal Pradesh', 'Assam', 'Bihar', 'Chhattisgarh',
            'Goa', 'Gujarat', 'Haryana', 'Himachal Pradesh', 'Jharkhand', 'Karnataka',
            'Kerala', 'Madhya Pradesh', 'Maharashtra', 'Manipur', 'Meghalaya', 'Mizoram',
            'Nagaland', 'Odisha', 'Punjab', 'Rajasthan', 'Sikkim', 'Tamil Nadu',
            'Telangana', 'Tripura', 'Uttar Pradesh', 'Uttarakhand', 'West Bengal',
            'Delhi', 'Jammu and Kashmir', 'Ladakh', 'Lakshadweep', 'Puducherry'
        ]
        
        # Check content first
        content_lower = content.lower()
        for state in states:
            if state.lower() in content_lower:
                return state
        
        # Check PDF name
        pdf_name_lower = pdf_name.lower()
        for state in states:
            if any(word in pdf_name_lower for word in state.lower().split()):
                return state
        
        return 'Pan-India'
    
    def _determine_category(self, scheme_name: str, content: str) -> str:
        """Determine scheme category based on name and content"""
        categories = {
            'Education': ['education', 'student', 'scholarship', 'school', 'college', 'university', 'study'],
            'Employment': ['employment', 'job', 'skill', 'training', 'career', 'unemployment', 'placement'],
            'Agriculture': ['agriculture', 'farmer', 'crop', 'farming', 'irrigation', 'seeds', 'fertilizer'],
            'Business': ['business', 'entrepreneur', 'startup', 'loan', 'investment', 'capital', 'enterprise'],
            'Health': ['health', 'medical', 'hospital', 'treatment', 'medicine', 'insurance'],
            'Housing': ['housing', 'house', 'home', 'shelter', 'construction', 'building'],
            'Women': ['women', 'girl', 'female', 'mother', 'maternity'],
            'Social Welfare': ['welfare', 'pension', 'disability', 'elderly', 'senior citizen'],
            'Industry': ['industry', 'manufacturing', 'production', 'factory', 'industrial']
        }
        
        combined_text = (scheme_name + ' ' + content).lower()
        
        for category, keywords in categories.items():
            if any(keyword in combined_text for keyword in keywords):
                return category
        
        return 'General'
    
    def _calculate_quality_score(self, structured_data: Dict) -> int:
        """Calculate quality score based on available information"""
        score = 0
        
        # Check if key sections are present and meaningful
        if structured_data.get('objective') and len(structured_data['objective']) > 50:
            score += 25
        if structured_data.get('benefits') and len(structured_data['benefits']) > 30:
            score += 25
        if structured_data.get('eligibility') and len(structured_data['eligibility']) > 30:
            score += 25
        if structured_data.get('application_process') and len(structured_data['application_process']) > 30:
            score += 25
        
        return score

class WebSearchEnhancer:
    """Enhance schemes with web search data"""
    
    def __init__(self, schemes_db_path: str):
        self.schemes_db_path = schemes_db_path
    
    def search_scheme_info(self, scheme_name: str, state: str = None) -> Dict:
        """Search for additional scheme information using web search"""
        try:
            # Construct search query
            query = f"{scheme_name} government scheme India"
            if state and state != 'Pan-India':
                query += f" {state}"
            
            # Use a simple search approach (you can integrate with Google Custom Search API)
            # For now, return a placeholder structure
            web_info = {
                'search_query': query,
                'additional_details': f"For more information about {scheme_name}, please visit the official government portal or contact your local government office.",
                'official_links': [],
                'last_searched': time.strftime('%Y-%m-%d %H:%M:%S')
            }
            
            return web_info
            
        except Exception as e:
            print(f"Error searching for {scheme_name}: {e}")
            return {}
    
    def enhance_schemes_with_web_data(self, limit: int = None):
        """Enhance schemes with additional web search data"""
        conn = sqlite3.connect(self.schemes_db_path)
        cursor = conn.cursor()
        
        # Get schemes that haven't been enhanced yet
        query = "SELECT id, scheme_name, state FROM schemes WHERE web_search_data IS NULL OR web_search_data = ''"
        if limit:
            query += f" LIMIT {limit}"
        
        cursor.execute(query)
        schemes = cursor.fetchall()
        
        print(f"Enhancing {len(schemes)} schemes with web search data...")
        
        enhanced_count = 0
        for scheme_id, scheme_name, state in schemes:
            try:
                # Get web search data
                web_data = self.search_scheme_info(scheme_name, state)
                
                # Update scheme with web data
                cursor.execute('''
                    UPDATE schemes 
                    SET web_search_data = ?
                    WHERE id = ?
                ''', (json.dumps(web_data), scheme_id))
                
                enhanced_count += 1
                if enhanced_count % 10 == 0:
                    print(f"Enhanced {enhanced_count} schemes...")
                    conn.commit()
                
                # Add small delay to be respectful to search services
                time.sleep(0.1)
                
            except Exception as e:
                print(f"Error enhancing scheme {scheme_id}: {e}")
                continue
        
        conn.commit()
        conn.close()
        
        print(f"✅ Enhanced {enhanced_count} schemes with web search data")
        return enhanced_count

def main():
    """Main function to process PDF data and enhance with web search"""
    pdf_db_path = "pdf_data.db"
    schemes_db_path = "enhanced_schemes.db"
    
    # Process PDF data
    processor = EnhancedSchemeProcessor(pdf_db_path, schemes_db_path)
    processed_count = processor.process_pdf_data_to_schemes()
    
    # Enhance with web search (limit to first 100 for testing)
    enhancer = WebSearchEnhancer(schemes_db_path)
    enhanced_count = enhancer.enhance_schemes_with_web_data(limit=100)
    
    print(f"\n🎉 Complete! Processed {processed_count} schemes and enhanced {enhanced_count} with web data")
    print(f"Enhanced database saved as: {schemes_db_path}")

if __name__ == "__main__":
    main()