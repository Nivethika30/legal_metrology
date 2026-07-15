from playwright.sync_api import sync_playwright


class BaseScraper:

    def get_page_source(self, url: str):

        with sync_playwright() as p:

            browser = p.chromium.launch(
                headless=True,
                args=[
                    "--disable-blink-features=AutomationControlled"
                ]
            )

            context = browser.new_context(
                viewport={"width": 1366, "height": 768},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
                locale="en-IN"
            )

            page = context.new_page()

            page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=90000
            )

            # Wait a few seconds for JavaScript to finish rendering
            page.wait_for_timeout(5000)

            # Scroll to trigger lazy loading
            page.mouse.wheel(0, 2000)

            page.wait_for_timeout(2000)

            html = page.content()

            browser.close()

            return html