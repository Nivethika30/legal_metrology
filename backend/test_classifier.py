# from app.scraper.universal_scraper import UniversalScraper
# from app.classifier.llm_classifier import LLMClassifier

# url = input("Enter Product URL: ")

# scraper = UniversalScraper()

# product = scraper.scrape(url)

# result = LLMClassifier.classify(product)

# print(result)

from app.scraper.universal_scraper import UniversalScraper
from app.classifier.llm_classifier import LLMClassifier

url = input("Enter Product URL: ")

scraper = UniversalScraper()

product = scraper.scrape(url)

result = LLMClassifier.classify(product)

print("\n" + "=" * 60)
print("          PRODUCT CLASSIFICATION RESULT")
print("=" * 60)

print(f"Category     : {result.get('category', 'N/A')}")
print(f"Subcategory  : {result.get('subcategory', 'N/A')}")
print(f"Confidence   : {result.get('confidence', 'N/A')}")
print(f"Reason       : {result.get('reason', 'N/A')}")

print("=" * 60)