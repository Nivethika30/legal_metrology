from rule_engine.fetcher.source_loader import SourceLoader

loader = SourceLoader()

sources = loader.load_sources()

print("\nAvailable Sources\n")

for source in sources:

    print("-" * 50)

    print("Name :", source["name"])

    print("URL  :", source["url"])

    print("Type :", source["type"])

    print("Priority :", source["priority"])