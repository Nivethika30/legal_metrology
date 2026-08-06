from rule_engine.fetcher.rule_fetcher import RuleFetcher


fetcher = RuleFetcher()

documents = fetcher.fetch()

print("\nDownloaded Files\n")

for document in documents:

    print(document)