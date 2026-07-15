from rule_engine.fetcher.source_loader import SourceLoader
from rule_engine.fetcher.website_crawler import WebsiteCrawler
from rule_engine.fetcher.document_classifier import DocumentClassifier
from rule_engine.fetcher.pdf_downloader import PDFDownloader


loader = SourceLoader()

crawler = WebsiteCrawler()

classifier = DocumentClassifier()

downloader = PDFDownloader()

sources = loader.load_sources()

for source in sources:

    pdfs = crawler.crawl(source)

    relevant = []

    for pdf in pdfs:

        if classifier.is_relevant(pdf):

            relevant.append(pdf)

    print()

    print("=" * 80)

    print(source["name"])

    print("=" * 80)

    print(f"Relevant PDFs : {len(relevant)}")

    print()

    for pdf in relevant:

        downloader.download(pdf)