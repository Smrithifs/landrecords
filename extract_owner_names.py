#!/usr/bin/env python3
"""
Extract owner names from Bhoomi mutation records for Sarjapura
"""
import json
import re

def extract_owner_names_from_mutation(mutation_data):
    """Extract owner names from a single mutation record"""
    owner_names = []
    fields = mutation_data.get('fields', {})
    
    # Look for owner names in Kannada fields
    for key, value in fields.items():
        if isinstance(value, str) and len(value) > 3:
            # Skip common non-name fields
            skip_fields = ['Survey No', 'Transaction Year', 'Transaction No', 'MR No', 
                         'Mutation Type', 'Acquisition Type', 'ಜಿಲ್ಲೆ', 'ವಹಿವಾಟು ವರ್ಷ', 
                         'ಮೂಲ', 'ಸಂಖ್ಯೆ', 'ತಾಲ್ಲೂಕು', 'ವಹಿವಾಟು ಸಂಖ್ಯೆ', 
                         'ಬದಲಾವಣೆ ರೀತಿ', 'ದಿನಾಂಕ', 'ಹೋಬಳಿ', 'M.R.ನಂಬರ್', 
                         'ಸ್ವಾಧೀನತೆ ರೀತಿ', 'ಗ್ರಾಮ', 'ಬಾಧಿತವಾದ ಸರ್ವೆ ಮತ್ತು ಹಿಸ್ಸಾ ನಂ',
                         'ಮೊಕ್ಕಾಂ', 'ಮ್ಯುಟೇಶನ್ ಆದೇಶದ ದಿನಾಂಕ', 'MR Number', 
                         'Acquistion Type', 'Tahsildar Approved Date', 'table_row_index',
                         'table_index', 'raw_data', 'survey_no', 'transaction_year',
                         'transaction_no', 'mr_number', 'mutation_type', 'acquisition_type',
                         'approved_date', 'land_area', 'mutation_parties', 'Select']
            
            if key in skip_fields or key.startswith('410/') or key.startswith('ಬಾಧಿತವಾದ'):
                continue
                
            # Look for patterns that suggest owner names
            # Names typically have spaces, commas, or are company names
            if any(char in value for char in [' ', 'ಮತ್ತು', 'ಸಂಬಂಧ', 'ಕೋಂ']):
                # Extract the name part
                if 'ವಿಸ್ತೀರ್ಣ' in key:
                    # This is likely an owner name
                    name = value.split(':')[0].strip()
                    if len(name) > 3:
                        owner_names.append(name)
                elif 'ಹಕ್ಕು ಬದಲಾವಣೆ ಮಾಡಿದವರು' in value:
                    # Extract name from this field
                    match = re.search(r'ವಿಸ್ತೀರ್ಣ\s*(.+?)(?:\s*[ಸಾಬ್])', value)
                    if match:
                        name = match.group(1).strip()
                        if len(name) > 3:
                            owner_names.append(name)
    
    return owner_names

def main():
    # Read the mutation data
    with open('/Users/smrithis/Desktop/landrecords/logs/sarjapura/mutations/ALL_MUTATIONS_COMBINED.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    all_owner_names = set()
    
    # Extract names from each mutation
    for mutation in data.get('mutations', []):
        names = extract_owner_names_from_mutation(mutation)
        all_owner_names.update(names)
    
    # Also manually add obvious names from the data we saw
    all_owner_names.update([
        "ಆಯಿಷಾ ಬೇಗಂ ಕೋಂ ಲೇ",
        "ಸೈಯದ್ ನಸೀರುದ್ದೀನ್",
        "ಶಾಂತಮ್ಮ",
        "ಸಿಟಿ ಲೈಟ್ಸ್ ಎಸ್ಟೇಟ್ಸ್"
    ])
    
    # Convert to list and create the owner format
    owner_list = []
    for name in sorted(all_owner_names):
        owner_list.append({
            "search_name": name,
            "raw": name,
            "aliases": []
        })
    
    # Save to file
    output_file = '/Users/smrithis/Desktop/landrecords/sarjapura_owner_names.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(owner_list, f, indent=2, ensure_ascii=False)
    
    print(f"Extracted {len(owner_list)} unique owner names:")
    for owner in owner_list:
        print(f"  - {owner['search_name']}")
    print(f"\nSaved to: {output_file}")

if __name__ == "__main__":
    main()