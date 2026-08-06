import re

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright


class ScrapeBlockedError(Exception):
    """Raised when a CAPTCHA or bot-check page is detected."""


class BaseScraper:
    """Load a product page and expose the fully rendered listing content."""

    DISMISS_SELECTORS = (
        "#sp-cc-accept", "input[name='glowDismissButton']", ".a-button-close",
        "button[aria-label='Close']", "button[aria-label='close']",
        "[class*='cookie'] button", "[class*='Cookie'] button",
        "[class*='consent'] button", "[id*='consent'] button",
    )
    EXPAND_TEXT = re.compile(
        r"\b(?:see|show|read|view|load)\s+(?:more|all|full|details|description|specifications)\b|"
        r"\b(?:product details|product description|specifications|additional information|"
        r"important information|more details|know more)\b",
        re.IGNORECASE,
    )
    BLOCK_SIGNALS = (
        "enter the characters you see below", "robot check", "are you a human",
        "unusual traffic", "access denied", "automated access to amazon data",
    )

    @staticmethod
    def _visible_text(page):
        return page.evaluate(
            """() => {
                const clone = document.body.cloneNode(true);
                clone.querySelectorAll('script,style,noscript,svg,iframe,template').forEach(node => node.remove());
                return clone.innerText || '';
            }"""
        )

    def _dismiss_popups(self, page):
        for selector in self.DISMISS_SELECTORS:
            try:
                popup = page.locator(selector).first
                if popup.is_visible(timeout=400):
                    popup.click(timeout=1000)
                    page.wait_for_timeout(250)
            except Exception:
                continue

    def _expand_sections(self, page):
        """Open disclosure controls without touching purchase/navigation controls."""
        controls = page.locator("button:visible, summary:visible, [role='button']:visible, a:visible")
        try:
            count = min(controls.count(), 100)
            labels = controls.all_inner_texts()
        except Exception:
            return

        clicks = 0
        for index in range(count):
            try:
                if not self.EXPAND_TEXT.search(labels[index]):
                    continue
                control = controls.nth(index)
                control.scroll_into_view_if_needed(timeout=1000)
                control.click(timeout=1000)
                page.wait_for_timeout(350)
                clicks += 1
                # Product pages often have dozens of unrelated carousels. The
                # relevant detail disclosures are normally among the first few.
                if clicks >= 8:
                    break
            except Exception:
                # Pages commonly remove/re-render a control after it is clicked.
                continue

    def _auto_scroll(self, page, max_steps=6, pause_ms=150):
        """Visit the whole document, allowing lazy sections to render at each stop."""
        stagnant_steps = 0
        for step in range(max_steps):
            before = page.evaluate("() => ({top: window.scrollY, height: document.documentElement.scrollHeight, viewport: window.innerHeight})")
            page.evaluate("() => window.scrollBy(0, Math.max(window.innerHeight * 0.8, 700))")
            page.wait_for_timeout(pause_ms)
            self._dismiss_popups(page)
            # Do not enumerate controls on every pixel of the scroll journey.
            # Every fourth stop is enough to reveal sections loaded along the way.
            if step % 4 == 0:
                self._expand_sections(page)
            after = page.evaluate("() => ({top: window.scrollY, height: document.documentElement.scrollHeight, viewport: window.innerHeight})")

            at_bottom = after["top"] + after["viewport"] >= after["height"] - 4
            if at_bottom and after["height"] <= before["height"]:
                stagnant_steps += 1
            else:
                stagnant_steps = 0
            # Give an infinite-scroll page a couple of chances to append items.
            if stagnant_steps >= 2:
                break

        page.wait_for_timeout(800)

    def _check_blocked(self, visible_text):
        if any(signal in visible_text.lower() for signal in self.BLOCK_SIGNALS):
            raise ScrapeBlockedError("CAPTCHA or bot-check page detected.")

    def _extract_image(self, page):
        for selector in ("#landingImage", "img[data-old-hires]", "img#imgBlkFront", "img"):
            try:
                image = page.locator(selector).first
                if image.count() == 0:
                    continue
                for attribute in ("data-old-hires", "data-src", "src"):
                    source = image.get_attribute(attribute)
                    if source and not source.startswith("data:"):
                        return source
            except Exception:
                continue
        return ""

    def get_page_source(self, url: str):
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
            context = browser.new_context(
                viewport={"width": 1366, "height": 900}, locale="en-IN",
                user_agent=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"),
            )
            page = context.new_page()
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=20000)
                page.wait_for_timeout(1000)
                self._dismiss_popups(page)
                self._expand_sections(page)
                self._auto_scroll(page)
                # A final pass catches controls introduced by lazy-loaded sections.
                self._expand_sections(page)
                self._auto_scroll(page, max_steps=2, pause_ms=150)
                page.evaluate("() => window.scrollTo(0, 0)")
                page.wait_for_timeout(300)

                visible_text = self._visible_text(page)
                self._check_blocked(visible_text)
                return {"url": page.url, "html": page.content(), "visible_text": visible_text, "image": self._extract_image(page)}
            except PlaywrightTimeoutError as error:
                raise RuntimeError(f"Timed out while loading {url}") from error
            finally:
                context.close()
                browser.close()
