import os
import re
import hashlib
import requests


class PDFDownloader:

    def __init__(self):

        self.download_folder = "rules/downloads"

        os.makedirs(
            self.download_folder,
            exist_ok=True
        )

    def sanitize_filename(self, filename):

        filename = re.sub(r'[<>:"/\\|?*]', "_", filename)

        return filename

    def file_hash(self, filepath):

        sha = hashlib.sha256()

        with open(filepath, "rb") as f:

            while True:

                chunk = f.read(4096)

                if not chunk:
                    break

                sha.update(chunk)

        return sha.hexdigest()

    def download(self, pdf):

        filename = pdf["url"].split("/")[-1]

        filename = self.sanitize_filename(filename)

        filepath = os.path.join(
            self.download_folder,
            filename
        )

        if os.path.exists(filepath):

            print(f"Already Exists : {filename}")

            return filepath

        try:

            response = requests.get(
                pdf["url"],
                timeout=60,
                verify=False,
                stream=True,
                headers={
                    "User-Agent": "Mozilla/5.0"
                }
            )

            response.raise_for_status()

            with open(filepath, "wb") as f:

                for chunk in response.iter_content(8192):

                    if chunk:
                        f.write(chunk)

            print(f"Downloaded : {filename}")

            return filepath

        except Exception as e:

            print(e)

            return None