from rule_engine.rule_fetcher import RuleFetcher

fetcher = RuleFetcher()

files = fetcher.execute()

print("\nDownloaded Files\n")

for file in files:

    print(file)