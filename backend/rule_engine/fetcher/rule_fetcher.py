from rule_engine.fetcher.source_loader import SourceLoader
from rule_engine.fetcher.website_crawler import WebsiteCrawler
from rule_engine.fetcher.document_classifier import DocumentClassifier
from rule_engine.fetcher.pdf_downloader import PDFDownloader


class RuleFetcher:

    def __init__(self):

        self.loader = SourceLoader()
        self.crawler = WebsiteCrawler()
        self.classifier = DocumentClassifier()
        self.downloader = PDFDownloader()

        # Download priority
        self.priority = {

            "BASE_RULE": 1,

            "ACT": 2,

            "AMENDMENT": 3,

            "GUIDELINE": 4,

            "UNKNOWN": 5

        }

    # ----------------------------------------------------
    # Fetch Documents
    # ----------------------------------------------------

    def fetch(self):

        all_documents = []

        sources = self.loader.load_sources()

        # Crawl every configured source
        for source in sources:

            pdfs = self.crawler.crawl(source)

            for pdf in pdfs:

                document_type = self.classifier.classify(pdf)

                # Ignore unwanted documents
                if document_type == "IGNORE":
                    continue

                pdf["document_type"] = document_type

                all_documents.append(pdf)

        # Download in priority order
        all_documents.sort(
            key=lambda x: self.priority.get(
                x["document_type"],
                99
            )
        )

        print("\n==============================")
        print("Documents to Download")
        print("==============================")

        for pdf in all_documents:

            print(f"[{pdf['document_type']}] {pdf['title']}")

        print()

        downloaded_files = []

        for pdf in all_documents:

            filepath = self.downloader.download(pdf)

            if filepath:

                downloaded_files.append({

                    "filepath": filepath,

                    "document_type": pdf["document_type"],

                    "title": pdf["title"]

                })

        return downloaded_files