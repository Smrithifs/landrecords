import asyncio
import json
from scrapers.bhoomi_public_mutation_scraper import BhoomiPublicMutationScraper, ScraperException

async def test_public_mutation_scraper():
    scraper = BhoomiPublicMutationScraper()
    try:
        print("=== Testing Bhoomi Public Mutation Register Scraper ===")
        print("Input:")
        print("District: BENGALURU")
        print("Taluk: ANEKAL")
        print("Hobli: SARJAPURA1")
        print("Village: SARJAPURA")
        print("Survey Number: 410")
        print("Note: GIS Integration - Using Member 3 GIS resolved values")
        print()

        result = await scraper.fetch_mutation(
            district='BENGALURU',
            taluk='ANEKAL',
            hobli='SARJAPURA1',
            village='SARJAPURA',
            survey_no='410',
            max_mutations=2,  # Process 2 mutations
            headless=False,
            extract_details=True,  # Get detailed previews with click and extraction
            skip_indices=[1],  # Skip the second mutation row in the table
        )
        
        print("\n=== MUTATION DATA ===")
        print(json.dumps(result, indent=2, ensure_ascii=False))
        
    except ScraperException as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_public_mutation_scraper())