#!/usr/bin/env python3
"""
Test Bhoomi Public Scraper with Gemini extraction (No captcha required)
This tests the public portal scraper with integrated Gemini extraction
"""
import asyncio
import json
from scrapers.bhoomi_public_scraper import BhoomiPublicScraper

async def test_bhoomi_public_gemini():
    scraper = BhoomiPublicScraper()
    try:
        print("=== Testing Bhoomi Public Scraper with Gemini Extraction ===")
        print("Input:")
        print("District: BENGALURU")
        print("Taluk: ANEKAL")
        print("Hobli: SARJAPURA1")
        print("Village: SARJAPURA")
        print("Survey Number: 410")
        print("Hissa Number: 1")
        print("Note: GIS Integration - Using Member 3 GIS resolved values")
        print()

        result = await scraper.fetch_rtc(
            district='BENGALURU',
            taluk='ANEKAL',
            hobli='SARJAPURA1',
            village='SARJAPURA',
            survey_no='410',
            hissa_no='1'
        )

        print("\n=== RTC DATA WITH GEMINI EXTRACTION ===")
        print(json.dumps(result, indent=2, ensure_ascii=False))

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_bhoomi_public_gemini())