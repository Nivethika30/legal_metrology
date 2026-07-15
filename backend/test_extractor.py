from app.scraper.universal_scraper import UniversalScraper
from app.extractor.entity_extractor import EntityExtractor

url = input("Enter Product URL: ")

scraper = UniversalScraper()

product = scraper.scrape(url)

print("\n----- Product -----")

print(product)

extractor = EntityExtractor()

entities = extractor.extract(product)

print("\n----- Extracted Entities -----")

print(entities)