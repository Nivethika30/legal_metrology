import requests
import urllib3
from bs4 import BeautifulSoup
from urllib.parse import urljoin

# Disable SSL warning (Development only)
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class WebsiteCrawler:

    def __init__(self):

        self.headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/138.0 Safari/537.36"
            )
        }

    def crawl(self, source):

        print(f"\nScanning : {source['name']}")

        try:

            response = requests.get(
                source["url"],
                headers=self.headers,
                timeout=30,
                verify=False
            )

            response.raise_for_status()

        except Exception as e:

            print("Failed :", e)
            return []

        soup = BeautifulSoup(response.text, "lxml")

        pdf_links = []

        for tag in soup.find_all("a", href=True):

            href = tag["href"]

            full_url = urljoin(source["url"], href)

            if not full_url.lower().endswith(".pdf"):
                continue

            title = tag.get_text(" ", strip=True)

            pdf_links.append({

                "source": source["name"],
                "title": title,
                "url": full_url

            })

        print(f"Found {len(pdf_links)} PDF(s)")

        return pdf_links