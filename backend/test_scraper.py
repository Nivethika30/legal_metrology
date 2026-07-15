# from app.scraper.universal_scraper import UniversalScraper

# scraper = UniversalScraper()

# url = input("Enter Product URL: ")

# result = scraper.scrape(url)

# print(result)


from app.scraper.universal_scraper import UniversalScraper
from pprint import pprint

scraper = UniversalScraper()

url = input("Enter Product URL: ")

result = scraper.scrape(url)

print("\n" + "=" * 60)
print("        PRODUCT DETAILS")
print("=" * 60)

pprint(result)

print("=" * 60)