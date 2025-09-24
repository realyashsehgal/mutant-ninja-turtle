from csv_query_schemes import CSVSchemeQuery

# Test gender filtering specifically
q = CSVSchemeQuery()

# Get one women-specific scheme to test
schemes = q.search_schemes(query='women', limit=5)
print(f"Found {len(schemes)} schemes with 'women' in them")

if schemes:
    test_scheme = schemes[0]
    print(f"\nTesting scheme: {test_scheme['scheme_name'][:50]}...")
    
    male_user = {'gender': 'male'}
    female_user = {'gender': 'female'}
    
    male_appropriate = q._is_gender_appropriate(test_scheme, male_user)
    female_appropriate = q._is_gender_appropriate(test_scheme, female_user)
    
    print(f"Appropriate for male user: {male_appropriate}")
    print(f"Appropriate for female user: {female_appropriate}")
    
    # Show scheme content
    content = (
        test_scheme.get('scheme_name', '') + ' ' +
        test_scheme.get('details', '') + ' ' + 
        test_scheme.get('benefits', '') + ' ' + 
        test_scheme.get('eligibility', '')
    ).lower()
    
    print(f"\nScheme content preview: {content[:200]}...")
    
    # Check for women keywords
    women_keywords = [
        'women', 'woman', 'female', 'girl', 'mother', 'maternity', 'maternal',
        'kanya', 'mahila', 'beti', 'daughter', 'widow', 'pregnant', 'pregnancy',
        'lady', 'ladies', 'feminine', 'she', 'her', 'wife', 'sister'
    ]
    
    found_keywords = [kw for kw in women_keywords if kw in content]
    print(f"Women-specific keywords found: {found_keywords}")