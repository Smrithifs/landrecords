#!/usr/bin/env python3
"""
Integration Script: Member 3 GIS + Land Records Scrapers
Dynamic coordinate-to-property-record pipeline for Bengaluru
"""
import asyncio
import json
import requests
import sys
import re
sys.path.insert(0, '/Users/smrithis/Desktop/landrecords')

# Test coordinates (can be modified for different Bengaluru locations)
TEST_COORDS = {
    "lat": 12.847859,
    "lng": 77.780424
}

# Member 3 API endpoints
MEMBER3_BASE_URL = "http://localhost:8000"

def normalize_location_name(name):
    """
    Normalize location names for Bhoomi compatibility
    Handles case, whitespace, hyphens, and Bengaluru/Bangalore variations
    """
    if not name:
        return None
    
    # Convert to uppercase
    name = str(name).upper().strip()
    
    # Handle Bengaluru/Bangalore variations
    name = name.replace("BANGALORE", "BENGALURU")
    
    # Normalize whitespace
    name = re.sub(r'\s+', ' ', name)
    
    # Normalize hyphens (replace hyphens with hyphens)
    name = name.replace('-', '-')
    
    # Remove trailing periods
    name = name.rstrip('.')
    
    return name

def resolve_bhoomi_taluk_name(gis_taluk):
    """
    Resolve GIS taluk name to Bhoomi-compatible taluk name
    GIS and Bhoomi may use different names for the same administrative area
    """
    if not gis_taluk:
        return None
    
    # Known GIS-to-Bhoomi taluk mappings for Bengaluru
    taluk_mappings = {
        # GIS variations that map to Bhoomi taluk names
        "SARJAPURA": "ANEKAL",           # Sarjapura area is under Anekal taluk in Bhoomi
        "YAMALUR": "BENGALURU EAST",      # Yamalur is under Bangalore East
        "BELLANDUR": "BENGALURU SOUTH",    # Bellandur is under Bangalore South
        "WHITEFIELD": "BENGALURU EAST",   # Whitefield is under Bangalore East
        "ELECTRONIC CITY": "BENGALURU EAST", # Electronic City is under Bangalore East
    }
    
    normalized = normalize_location_name(gis_taluk)
    
    # Check if there's a known mapping
    if normalized in taluk_mappings:
        print(f"   🔄 Mapping GIS taluk '{normalized}' → Bhoomi taluk '{taluk_mappings[normalized]}'")
        return taluk_mappings[normalized]
    
    # If no mapping found, return the normalized name
    return normalized

def validate_location_data(data):
    """
    Validate that critical location fields are present and non-None
    Hobli is optional - Bhoomi may be able to work without it in some cases
    Returns (is_valid, missing_fields)
    """
    # Critical fields that must be present
    critical_fields = ['district', 'village', 'survey_no']
    missing_critical = []
    
    for field in critical_fields:
        value = data.get(field)
        if value is None or (isinstance(value, str) and not value.strip()):
            missing_critical.append(field)
    
    # Optional fields
    optional_fields = ['taluk', 'hobli']
    missing_optional = []
    
    for field in optional_fields:
        value = data.get(field)
        if value is None or (isinstance(value, str) and not value.strip()):
            missing_optional.append(field)
    
    # Critical if we have no critical fields, but warning if missing optional
    is_valid = len(missing_critical) == 0
    all_missing = missing_critical + missing_optional
    
    return is_valid, all_missing

async def test_member3_connection():
    """Test if Member 3 GIS service is running"""
    try:
        response = requests.get(f"{MEMBER3_BASE_URL}/health", timeout=5)
        if response.status_code == 200:
            print("✅ Member 3 GIS Service is running")
            return True
        else:
            print(f"❌ Member 3 returned status {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ Member 3 GIS Service is not running")
        print("   Please start it with: cd /Users/smrithis/Downloads/RIBIL-Member-3 && python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000")
        return False
    except Exception as e:
        print(f"❌ Error connecting to Member 3: {e}")
        return False

async def get_location_details(coords):
    """Get location details from Member 3"""
    try:
        print(f"\n📍 Getting location details for coordinates ({coords['lat']}, {coords['lng']})...")
        
        response = requests.post(
            f"{MEMBER3_BASE_URL}/api/location/resolve",
            json=coords,
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Location details retrieved:")
            print(f"   Raw response: {json.dumps(data, indent=2)}")
            print(f"   District: {data.get('district')}")
            print(f"   Taluk: {data.get('taluk')}")
            print(f"   Hobli: {data.get('hobli')}")
            print(f"   Village: {data.get('village')}")
            print(f"   District Code: {data.get('districtCode')}")
            print(f"   Source: {data.get('source')}")
            return data
        else:
            print(f"❌ Failed to get location details: {response.status_code}")
            return None
            
    except Exception as e:
        print(f"❌ Error getting location details: {e}")
        return None

async def get_survey_number(coords, location_data):
    """Get survey number from Member 3 using the same pattern as successful E2E test"""
    try:
        print(f"\n🗺️  Getting survey number for coordinates ({coords['lat']}, {coords['lng']})...")
        
        # First try without codes (let Member 3 auto-resolve)
        print("   Attempt 1: Auto-resolution (no district codes)...")
        response = requests.get(
            f"{MEMBER3_BASE_URL}/api/gis/survey-number",
            params={
                "latitude": coords['lat'],
                "longitude": coords['lng']
            },
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"   Raw auto-resolution response: {json.dumps(data, indent=2)}")
            
            # Check if auto-resolution succeeded
            if data.get('success') and data.get('survey_no'):
                print("✅ Survey number retrieved (auto-resolution worked):")
                print(f"   Survey No: {data.get('survey_no')}")
                print(f"   Village: {data.get('village')}")
                print(f"   Village Verified: {data.get('village_verified')}")
                print(f"   Source: {data.get('message')}")
                return data
            else:
                print("⚠️  Auto-resolution failed, checking if district codes available from location resolve...")
                
                # Try to get district code from location data
                district_code = location_data.get('districtCode') if location_data else None
                if district_code:
                    print(f"   District code available: {district_code}")
                    print("   Note: Full auto-resolution would require district/taluk/hobli/village codes")
                    print("   This indicates the GIS system may not have complete Bhoomi code mapping for this location")
                    return None
                else:
                    print("❌ No district code available from location resolve")
                    return None
        else:
            print(f"❌ Failed to get survey number: {response.status_code}")
            return None
            
    except Exception as e:
        print(f"❌ Error getting survey number: {e}")
        return None

async def get_zone_compliance(coords):
    """Get zone compliance from Member 3"""
    try:
        print(f"\n🚧 Getting zone compliance for coordinates ({coords['lat']}, {coords['lng']})...")
        
        response = requests.get(
            f"{MEMBER3_BASE_URL}/api/gis/zone-check",
            params=coords,
            timeout=15
        )
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Zone compliance retrieved:")
            if data.get('cdp_zone'):
                print(f"   CDP Zone: {data['cdp_zone'].get('zone_type')}")
            if data.get('lake_buffer'):
                print(f"   Lake Buffer: {data['lake_buffer'].get('is_blocked')} (distance: {data['lake_buffer'].get('distance_meters')}m)")
            if data.get('aai_zone'):
                print(f"   Airport Zone: {data['aai_zone'].get('in_restriction_zone')}")
            if data.get('ngt_orders'):
                print(f"   NGT Orders: {data['ngt_orders'].get('has_violations')}")
            return data
        else:
            print(f"❌ Failed to get zone compliance: {response.status_code}")
            return None
            
    except Exception as e:
        print(f"❌ Error getting zone compliance: {e}")
        return None

async def run_bhoomi_scraper(survey_data, location_data):
    """Run Bhoomi scrapers with validated data from Member 3"""
    try:
        print(f"\n🏛️  Preparing to run Bhoomi scrapers with Member 3 data...")
        
        # Import your scrapers
        from scrapers.bhoomi_public_mutation_scraper import BhoomiPublicMutationScraper
        
        scraper = BhoomiPublicMutationScraper()
        
        # Extract and normalize location data
        district = normalize_location_name(location_data.get('district')) if location_data else None
        gis_taluk = location_data.get('taluk') if location_data else None
        taluk = resolve_bhoomi_taluk_name(gis_taluk)  # Apply GIS-to-Bhoomi mapping
        hobli = normalize_location_name(location_data.get('hobli')) if location_data else None
        village = normalize_location_name(survey_data.get('village')) if survey_data else None
        survey_no = survey_data.get('survey_no') if survey_data else None
        
        # Validate critical fields
        location_dict = {
            'district': district,
            'taluk': taluk,
            'hobli': hobli,
            'village': village,
            'survey_no': survey_no
        }
        
        is_valid, missing_fields = validate_location_data(location_dict)
        
        if not is_valid:
            print(f"❌ Cannot run Bhoomi scraper - missing critical fields: {missing_fields}")
            print(f"   This indicates Member 3 GIS could not resolve complete location data for these coordinates")
            print(f"   GIS District: {district}")
            print(f"   GIS Taluk: {taluk}")
            print(f"   GIS Hobli: {hobli}")
            print(f"   GIS Village: {village}")
            print(f"   GIS Survey No: {survey_no}")
            return None
        
        print(f"   ✅ Critical fields validated:")
        print(f"      District: {district}")
        print(f"      Village: {village}")
        print(f"      Survey No: {survey_no}")
        
        if taluk:
            print(f"      Taluk: {taluk}")
        else:
            print(f"      Taluk: ⚠️  Not provided by GIS")
            
        if hobli:
            print(f"      Hobli: {hobli}")
        else:
            print(f"      Hobli: ⚠️  Not provided by GIS (may affect dropdown selection)")
        
        # Note: If hobli is missing, the Bhoomi scraper may fail on dropdown selection
        # We'll attempt to run it, but handle the failure gracefully
        try:
            # Run the scraper with limited mutations for demo
            result = await scraper.fetch_mutation(
                district=district,
                taluk=taluk,
                hobli=hobli,
                village=village,
                survey_no=survey_no,
                max_mutations=3,  # Limit to 3 for demo
                headless=False,
                extract_details=True
            )
            
            print("✅ Bhoomi scraper completed:")
            print(f"   Total found: {result.get('total_found')}")
            print(f"   Successful: {result.get('successful_extractions')}")
            print(f"   Failed: {result.get('failures')}")
            
            return result
        except Exception as scraper_error:
            print(f"⚠️  Bhoomi scraper failed (possibly due to missing hobli): {scraper_error}")
            print(f"   This may be due to incomplete location data from GIS for these coordinates")
            print(f"   GIS provided: district={district}, taluk={taluk}, hobli={hobli}, village={village}")
            return None
        
    except Exception as e:
        print(f"❌ Error running Bhoomi scraper: {e}")
        import traceback
        traceback.print_exc()
        return None

async def main():
    print("=" * 70)
    print("  DYNAMIC GIS-TO-PROPERTY INTEGRATION (BENGALURU-WIDE)")
    print("=" * 70)
    print(f"  Testing with coordinates: {TEST_COORDS['lat']}, {TEST_COORDS['lng']}")
    print("=" * 70)
    
    # Step 1: Check if Member 3 is running
    member3_available = await test_member3_connection()
    
    if not member3_available:
        print("\n❌ Cannot proceed - Member 3 GIS service not available")
        return
    
    # Step 2: Get location details
    location_data = await get_location_details(TEST_COORDS)
    
    # Step 3: Get survey number (with auto-resolution)
    survey_data = await get_survey_number(TEST_COORDS, location_data)
    
    # Step 4: Get zone compliance
    zone_data = await get_zone_compliance(TEST_COORDS)
    
    # Step 5: Run Bhoomi scrapers (only if survey data is valid)
    scraper_result = None
    if survey_data and survey_data.get('success') and survey_data.get('survey_no'):
        scraper_result = await run_bhoomi_scraper(survey_data, location_data)
    else:
        print("\n⚠️  Skipping Bhoomi scraper - survey data not available or invalid")
        print("   This indicates the GIS system does not have survey parcel data for these coordinates")
    
    # Summary
    print("\n" + "=" * 70)
    print("  INTEGRATION SUMMARY")
    print("=" * 70)
    
    print(f"Input Coordinates: {TEST_COORDS['lat']}, {TEST_COORDS['lng']}")
    
    if location_data:
        print(f"GIS District: {location_data.get('district')}")
        print(f"GIS Taluk: {location_data.get('taluk')}")
        print(f"GIS Hobli: {location_data.get('hobli') or '(empty)'}")
        print(f"GIS Village: {location_data.get('village')}")
        print(f"District Code: {location_data.get('districtCode')}")
    else:
        print("GIS Location: ❌ Failed")
        
    if survey_data:
        print(f"Survey Number: {survey_data.get('survey_no')}")
        print(f"Bhoomi Village: {survey_data.get('village')}")
        print(f"Village Verified: {survey_data.get('village_verified')}")
        print(f"Survey Source: {survey_data.get('message')}")
        print(f"Survey Status: {'✅ Success' if survey_data.get('success') else '❌ Failed'}")
    else:
        print("Survey Number: ❌ Not available")
    
    if zone_data:
        print(f"Zone Check: ✅ Success")
    else:
        print("Zone Check: ❌ Failed")
        
    if scraper_result:
        print(f"Bhoomi Scraper: ✅ Executed successfully")
    elif survey_data and survey_data.get('success'):
        print(f"Bhoomi Scraper: ⚠️  Failed (possible dropdown mismatch)")
    else:
        print(f"Bhoomi Scraper: ⚠️  Skipped (invalid survey data)")
    
    print("=" * 70)
    print("\n📝 Dynamic Workflow Summary:")
    print("   1. Coordinates → Member 3 GIS → Administrative location")
    print("   2. Coordinates → Member 3 GIS → Survey number (auto-resolution)")
    print("   3. Coordinates → Member 3 GIS → Zone compliance")
    print("   4. Valid survey data → Bhoomi scrapers → Property records")
    print("\n   This pipeline supports any Bengaluru coordinates where Member 3 GIS")
    print("   has sufficient administrative and survey parcel data coverage.")
    print("\n   ⚠️  Note: Some locations may have incomplete GIS data (missing hobli, etc.)")
    print("   due to varying data coverage across different areas of Bengaluru.")

if __name__ == "__main__":
    asyncio.run(main())