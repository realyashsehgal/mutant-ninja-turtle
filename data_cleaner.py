"""
Data Cleaning and Quality Control for Government Scheme Data
Filters out noise, artifacts, and unusable content from PDF-extracted scheme data
"""

import re
import string
from typing import Dict, List, Optional


class SchemeDataCleaner:
    """Cleans and validates scheme data before presenting to users"""
    
    def __init__(self):
        # Common noise patterns found in PDF extractions
        self.noise_patterns = [
            r'are you sure you want to sign out\?',
            r'cancelsign out',
            r'engenglish/[^\s]*',
            r'à¤[^\s]*',  # Devanagari artifacts
            r'â€[^\s]*',  # Unicode artifacts
            r'something went wrong[^.]*',
            r'please try again later[^.]*',
            r'okit seems you have already initiated',
            r'scancelsign[^.]*',
            r'sources and referencesfeedback[^.]*',
            r'frequently asked questionssources[^.]*',
            r'eligibilityapplication process[^.]*',
            r'documents requiredfrequently[^.]*',
            r'application processdocuments[^.]*',
        ]
        
        # Minimum quality thresholds
        self.min_title_length = 10
        self.min_objective_length = 20
        self.min_benefits_length = 15
        self.max_noise_ratio = 0.4  # Max 40% of text can be noise
        
        # Common valid keywords that indicate real scheme content
        self.valid_keywords = [
            'scheme', 'program', 'yojana', 'benefit', 'subsidy', 'grant',
            'loan', 'training', 'development', 'support', 'assistance',
            'welfare', 'insurance', 'pension', 'scholarship', 'employment',
            'agriculture', 'farmer', 'student', 'women', 'rural', 'urban'
        ]
        
        # Invalid titles/content indicators
        self.invalid_indicators = [
            'sign out', 'cancel', 'error', 'wrong', 'failed', 'try again',
            'loading', 'wait', 'processing', 'timeout', 'refresh', 'reload'
        ]
    
    def clean_text(self, text: str) -> str:
        """Clean a single text field of noise and artifacts"""
        if not text or not isinstance(text, str):
            return ""
        
        # Remove noise patterns
        cleaned = text
        for pattern in self.noise_patterns:
            cleaned = re.sub(pattern, '', cleaned, flags=re.IGNORECASE)
        
        # Remove extra whitespace and newlines
        cleaned = ' '.join(cleaned.split())
        
        # Remove leading/trailing punctuation and spaces
        cleaned = cleaned.strip(string.punctuation + string.whitespace)
        
        # Remove very short words that are likely artifacts
        words = cleaned.split()
        filtered_words = [word for word in words if len(word) >= 2 or word.isdigit()]
        cleaned = ' '.join(filtered_words)
        
        return cleaned
    
    def calculate_text_quality(self, text: str) -> float:
        """Calculate quality score for text (0-1, higher is better)"""
        if not text:
            return 0.0
        
        # Count valid keywords
        text_lower = text.lower()
        valid_keyword_count = sum(1 for keyword in self.valid_keywords if keyword in text_lower)
        
        # Count invalid indicators
        invalid_count = sum(1 for indicator in self.invalid_indicators if indicator in text_lower)
        
        # Calculate noise ratio
        total_chars = len(text)
        noise_chars = sum(len(re.findall(pattern, text, re.IGNORECASE)[0] if re.findall(pattern, text, re.IGNORECASE) else "") 
                         for pattern in self.noise_patterns)
        noise_ratio = noise_chars / total_chars if total_chars > 0 else 1.0
        
        # Calculate quality score
        quality_score = 0.0
        
        # Bonus for valid keywords (up to 0.4 points)
        quality_score += min(valid_keyword_count * 0.1, 0.4)
        
        # Penalty for invalid indicators
        quality_score -= invalid_count * 0.2
        
        # Penalty for high noise ratio
        quality_score -= noise_ratio * 0.5
        
        # Bonus for reasonable length
        if 20 <= len(text) <= 500:
            quality_score += 0.3
        elif 10 <= len(text) <= 1000:
            quality_score += 0.2
        
        # Ensure score is between 0 and 1
        return max(0.0, min(1.0, quality_score))
    
    def is_valid_title(self, title: str) -> bool:
        """Check if title appears to be valid scheme name"""
        if not title or len(title) < self.min_title_length:
            return False
        
        title_lower = title.lower()
        
        # Check for invalid indicators
        if any(indicator in title_lower for indicator in self.invalid_indicators):
            return False
        
        # Check for minimum quality
        quality = self.calculate_text_quality(title)
        return quality >= 0.3
    
    def clean_scheme_data(self, scheme: Dict) -> Optional[Dict]:
        """Clean and validate a single scheme record"""
        if not scheme:
            return None
        
        # Clean all text fields
        cleaned_scheme = {}
        
        # Clean basic fields
        cleaned_scheme['id'] = scheme.get('id')
        cleaned_scheme['filename'] = scheme.get('filename', '')
        
        # Clean and validate title
        raw_title = scheme.get('title', '')
        cleaned_title = self.clean_text(raw_title)
        
        if not self.is_valid_title(cleaned_title):
            # Try to extract a better title from objective or filename
            objective = self.clean_text(scheme.get('objective', ''))
            if len(objective) > 20:
                # Try to extract scheme name from objective
                sentences = objective.split('.')
                for sentence in sentences[:3]:  # Check first 3 sentences
                    if any(keyword in sentence.lower() for keyword in ['scheme', 'program', 'yojana']):
                        potential_title = sentence.strip()[:60]  # Limit length
                        if self.is_valid_title(potential_title):
                            cleaned_title = potential_title
                            break
            
            # If still no good title, generate from filename or use generic
            if not self.is_valid_title(cleaned_title):
                filename = scheme.get('filename', '').replace('.pdf', '').replace('-', ' ')
                if filename and len(filename) > 5:
                    cleaned_title = filename.title() + " Scheme"
                else:
                    cleaned_title = "Government Scheme"
        
        cleaned_scheme['title'] = cleaned_title
        
        # Clean other fields
        cleaned_scheme['ministry'] = self.clean_text(scheme.get('ministry', ''))
        cleaned_scheme['category'] = self.clean_text(scheme.get('category', 'General'))
        cleaned_scheme['state'] = self.clean_text(scheme.get('state', 'Pan-India'))
        
        # Clean and validate main content fields
        objective = self.clean_text(scheme.get('objective', ''))
        benefits = self.clean_text(scheme.get('benefits', ''))
        eligibility = self.clean_text(scheme.get('eligibility', ''))
        application_process = self.clean_text(scheme.get('application_process', ''))
        
        # Check content quality
        objective_quality = self.calculate_text_quality(objective)
        benefits_quality = self.calculate_text_quality(benefits)
        eligibility_quality = self.calculate_text_quality(eligibility)
        
        # Only include fields with sufficient quality
        if objective_quality >= 0.3 and len(objective) >= self.min_objective_length:
            cleaned_scheme['objective'] = objective[:300]  # Limit length
        else:
            cleaned_scheme['objective'] = "Scheme provides benefits to eligible citizens."
        
        if benefits_quality >= 0.3 and len(benefits) >= self.min_benefits_length:
            cleaned_scheme['benefits'] = benefits[:300]  # Limit length
        else:
            cleaned_scheme['benefits'] = "Financial and other support as per government guidelines."
        
        if eligibility_quality >= 0.3 and len(eligibility) >= 10:
            cleaned_scheme['eligibility'] = eligibility[:200]  # Limit length
        else:
            cleaned_scheme['eligibility'] = "Check with relevant government office for eligibility criteria."
        
        if len(application_process) > 20:
            cleaned_scheme['application_process'] = application_process[:200]
        else:
            cleaned_scheme['application_process'] = "Apply through relevant government office or online portal."
        
        # Calculate overall scheme quality
        overall_quality = (objective_quality + benefits_quality + eligibility_quality) / 3
        
        # Only return scheme if it meets minimum quality threshold
        if overall_quality >= 0.25:  # At least 25% quality
            cleaned_scheme['quality_score'] = overall_quality
            return cleaned_scheme
        else:
            return None  # Reject low-quality schemes
    
    def clean_schemes_list(self, schemes: List[Dict]) -> List[Dict]:
        """Clean and filter a list of schemes"""
        cleaned_schemes = []
        
        for scheme in schemes:
            cleaned_scheme = self.clean_scheme_data(scheme)
            if cleaned_scheme:  # Only add if cleaning was successful
                cleaned_schemes.append(cleaned_scheme)
        
        # Sort by quality score (higher quality first)
        cleaned_schemes.sort(key=lambda x: x.get('quality_score', 0), reverse=True)
        
        return cleaned_schemes


# Test the cleaner with sample data
if __name__ == "__main__":
    cleaner = SchemeDataCleaner()
    
    # Sample noisy data similar to what you showed
    sample_scheme = {
        'id': 1,
        'title': 'are you sure you want to sign out?cancelsign outengenglish/à¤¹à¤¿à¤‚à¤¦à¥€sign',
        'category': 'agriculture',
        'state': 'mentfrequently asked questions',
        'objective': 'of the scheme?the \'integrated agriculture training centre (iatc) scheme\' intends to provide training for enhancing the skills of farmers besides imparting updated agricultural technologies to departme...',
        'benefits': 'eligibilityapplication processdocuments requiredfrequently asked questionssources and referencesfeedbacksomething went wrong',
        'eligibility': 'application processdocuments requiredfrequently asked questionssources and referencesfeedbacksomething went wrong'
    }
    
    print("Original scheme:")
    print(f"Title: {sample_scheme['title']}")
    print(f"Objective: {sample_scheme['objective']}")
    print(f"Benefits: {sample_scheme['benefits']}")
    
    print("\nCleaned scheme:")
    cleaned = cleaner.clean_scheme_data(sample_scheme)
    if cleaned:
        print(f"Title: {cleaned['title']}")
        print(f"Objective: {cleaned['objective']}")
        print(f"Benefits: {cleaned['benefits']}")
        print(f"Quality Score: {cleaned.get('quality_score', 0):.2f}")
    else:
        print("Scheme rejected due to low quality")