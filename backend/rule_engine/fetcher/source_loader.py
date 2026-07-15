import json
from pathlib import Path


class SourceLoader:

    def __init__(self):
        self.config_path = (
            Path(__file__).parent.parent /
            "config" /
            "sources.json"
        )

    def load_sources(self):
        """
        Load all enabled sources.
        """

        if not self.config_path.exists():
            raise FileNotFoundError(
                "sources.json not found."
            )

        with open(
            self.config_path,
            "r",
            encoding="utf-8"
        ) as file:

            data = json.load(file)

        sources = []

        for source in data["sources"]:

            if source.get("enabled", False):

                sources.append(source)

        sources.sort(
            key=lambda x: x["priority"]
        )

        return sources