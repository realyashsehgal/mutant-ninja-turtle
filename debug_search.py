from csv_query_schemes import CSVSchemeQuery

# Debug the search
q = CSVSchemeQuery()

# Test what the personalized search is actually doing
user = {'name': 'Ujjwal', 'age': 25, 'gender': 'male', 'state': 'Madhya Pradesh', 'occupation': 'student'}

print("=== DEBUGGING PERSONALIZED SEARCH ===")
print(f"User profile: {user}")

# Get search terms
age = user.get('age', 25)
state = user.get('state', '')
category_interest = user.get('category', '')
income_level = user.get('income_level', 'middle')
occupation = user.get('occupation', '')
gender = user.get('gender', '')

search_terms = []

# Add occupation-based terms
if occupation:
    search_terms.append(occupation)

# Add gender-specific terms
if gender == 'female':
    search_terms.extend(['women', 'girl', 'female', 'maternity', 'mother'])

# Add age-based terms
if age < 25:
    search_terms.extend(['youth', 'student', 'education', 'scholarship'])
elif age > 60:
    search_terms.extend(['senior', 'pension', 'elderly'])

# Add income-based terms
if income_level == 'low':
    search_terms.extend(['poor', 'financial', 'assistance'])

query = ' '.join(search_terms) if search_terms else ''

print(f"Generated search terms: {search_terms}")
print(f"Query: '{query}'")
print(f"State filter: '{state}'")
print(f"Category filter: '{category_interest}'")

# Use the personalized recommendations method instead
schemes = q.get_personalized_recommendations(user, limit=10)

print(f"\nFound {len(schemes)} schemes:")
for i, scheme in enumerate(schemes[:5]):
    print(f"\n{i+1}. {scheme['scheme_name'][:60]}...")
    print(f"   State: {scheme['state']}")
    print(f"   Category: {scheme['category']}")
    print(f"   Quality: {scheme['quality_score']}")
    
    # Check if it's women-specific
    content = (scheme.get('details', '') + ' ' + scheme.get('benefits', '') + ' ' + scheme.get('eligibility', '')).lower()
    if any(word in content for word in ['women', 'female', 'girl', 'mother', 'maternity', 'kanya']):
        print(f"   ⚠️ WOMEN-SPECIFIC DETECTED")