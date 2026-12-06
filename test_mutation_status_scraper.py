import asyncio
import json
from scrapers.bhoomi_mutation_status_scraper import BhoomiMutationStatusScraper, ScraperException

async def test_mutation_status_scraper():
    scraper = BhoomiMutationStatusScraper()
    try:
        print("=== Testing Bhoomi Mutation Status Scraper ===")
        print("Input:")
        print("District: BENGALURU")
        print("Taluk: ANEKAL")
        print("Hobli: SARJAPURA1")
        print("Village: SARJAPURA")
        print("Survey Number: 410")
        print("Note: GIS Integration - Using Member 3 GIS resolved values")
        print()

        result = await scraper.fetch_mutation_status(
            district='BENGALURU',
            taluk='ANEKAL',
            hobli='SARJAPURA1',
            village='SARJAPURA',
            survey_no='410'
        )
        
        print("\n=== MUTATION STATUS DATA ===")
        print(json.dumps(result, indent=2, ensure_ascii=False))
        
    except ScraperException as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(test_mutation_status_scraper())
