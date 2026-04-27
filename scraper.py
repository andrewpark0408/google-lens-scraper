import asyncio
import random
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError

TEST_IMAGE_URL = "https://i.ebayimg.com/00/s/MTYwMFgxNjAw/z/BVcAAOSwS9m4zOb/$_57.JPG"

# Each attempt picks a random proxy from this list. On failure the proxy is
# removed from the candidate pool for that request so we never retry the same
# bad proxy twice. After MAX_RETRIES attempts we raise the last exception.
# Free proxies rotate frequently — replace these with fresh ones as they die.
PROXIES = [
    "http://8.219.97.248:80",
    "http://47.74.152.29:8888",
    "http://103.149.162.195:80",
    "http://185.162.231.106:80",
    "http://139.59.1.14:3128",
    "http://103.165.157.46:8080",
    "http://47.91.88.100:8888",
    "http://91.108.4.179:3128",
    "http://103.105.49.12:80",
    "http://167.71.5.83:3128",
    "http://165.225.208.94:10605",
    "http://179.49.113.230:999",
]

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_4) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 11.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
]

VIEWPORTS = [
    {"width": 1920, "height": 1080},
    {"width": 1440, "height": 900},
    {"width": 1366, "height": 768},
]

MAX_RETRIES = 3


async def random_delay(min_s: float = 1.0, max_s: float = 3.0) -> None:
    await asyncio.sleep(random.uniform(min_s, max_s))


async def _scrape_with_proxy(image_url: str, proxy: str | None, user_agent: str, viewport: dict) -> str:
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            proxy={"server": proxy} if proxy else None,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-dev-shm-usage",
            ],
        )

        context = await browser.new_context(
            user_agent=user_agent,
            viewport=viewport,
            locale="en-US",
            timezone_id="America/New_York",
            extra_http_headers={
                "Accept-Language": "en-US,en;q=0.9",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            },
        )

        await context.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        )

        page = await context.new_page()

        try:
            print("[Step 1] Navigating to google.com...")
            await page.goto("https://www.google.com", wait_until="domcontentloaded", timeout=30000)
            await random_delay()
        except PlaywrightTimeoutError:
            print("[ERROR] Step 1 failed: Timed out navigating to google.com")
            await browser.close()
            raise
        except Exception as e:
            print(f"[ERROR] Step 1 failed: Could not navigate to google.com — {e}")
            await browser.close()
            raise

        try:
            print("[Step 2] Clicking the Google Lens camera icon...")
            lens_button = page.locator("div[aria-label='Search by image']").first
            await lens_button.wait_for(state="visible", timeout=10000)
            await lens_button.click()
            await random_delay()
        except PlaywrightTimeoutError:
            print("[ERROR] Step 2 failed: Timed out waiting for the Lens camera icon")
            await browser.close()
            raise
        except Exception as e:
            print(f"[ERROR] Step 2 failed: Could not click the Lens camera icon — {e}")
            await browser.close()
            raise

        try:
            print("[Step 3] Entering image URL and submitting...")
            url_input = page.locator("input[placeholder='Paste image link']").first
            await url_input.wait_for(state="visible", timeout=10000)
            await url_input.fill(image_url)
            await random_delay(0.5, 1.5)
            await url_input.press("Enter")
            await random_delay()
        except PlaywrightTimeoutError:
            print("[ERROR] Step 3 failed: Timed out finding the image URL input field")
            await browser.close()
            raise
        except Exception as e:
            print(f"[ERROR] Step 3 failed: Could not enter or submit the image URL — {e}")
            await browser.close()
            raise

        try:
            print("[Step 4] Waiting for results page to load...")
            await page.wait_for_load_state("domcontentloaded", timeout=30000)
            await page.wait_for_url("**/search?**", timeout=30000)
            await random_delay()
        except PlaywrightTimeoutError:
            print("[ERROR] Step 4 failed: Timed out waiting for results page")
            await browser.close()
            raise
        except Exception as e:
            print(f"[ERROR] Step 4 failed: Results page did not load — {e}")
            await browser.close()
            raise

        try:
            print("[Step 5] Looking for Exact Match tab...")
            exact_match = page.get_by_role("link", name="Exact match")
            await exact_match.wait_for(state="visible", timeout=15000)
            await exact_match.click()
            await random_delay()
        except PlaywrightTimeoutError:
            print("[ERROR] Step 5 failed: Timed out waiting for the Exact Match tab")
            await browser.close()
            raise
        except Exception as e:
            print(f"[ERROR] Step 5 failed: Could not find or click the Exact Match tab — {e}")
            await browser.close()
            raise

        try:
            print("[Step 6] Waiting for Exact Match page to fully load...")
            await page.wait_for_load_state("networkidle", timeout=30000)
            await random_delay()
        except PlaywrightTimeoutError:
            print("[ERROR] Step 6 failed: Timed out waiting for Exact Match page to finish loading")
            await browser.close()
            raise
        except Exception as e:
            print(f"[ERROR] Step 6 failed: Exact Match page did not load fully — {e}")
            await browser.close()
            raise

        try:
            print("[Step 7] Capturing page HTML...")
            html = await page.content()
        except Exception as e:
            print(f"[ERROR] Step 7 failed: Could not capture page HTML — {e}")
            await browser.close()
            raise

        await browser.close()
        return html


async def scrape_exact_match(image_url: str) -> str:
    # Build attempt list: up to MAX_RETRIES random proxies, then one no-proxy fallback.
    # The no-proxy fallback ensures the scraper still works when the proxy pool is stale.
    pool = PROXIES.copy()
    attempts: list[tuple[int, str | None]] = []
    for i in range(min(MAX_RETRIES, len(pool))):
        proxy = random.choice(pool)
        pool.remove(proxy)
        attempts.append((i + 1, proxy))
    attempts.append((len(attempts) + 1, None))

    last_error: Exception = RuntimeError("All attempts failed")

    for attempt_num, proxy in attempts:
        user_agent = random.choice(USER_AGENTS)
        viewport = random.choice(VIEWPORTS)
        label = proxy if proxy else "no proxy (fallback)"
        print(f"\n[Attempt {attempt_num}] proxy={label} viewport={viewport['width']}x{viewport['height']}")
        try:
            return await _scrape_with_proxy(image_url, proxy, user_agent, viewport)
        except Exception as e:
            last_error = e
            print(f"[WARN] Attempt {attempt_num} failed ({label}): {e}")

    raise last_error


async def main() -> None:
    print(f"Testing scraper with image URL:\n  {TEST_IMAGE_URL}\n")
    html = await scrape_exact_match(TEST_IMAGE_URL)
    print("\n[SUCCESS] First 500 characters of returned HTML:")
    print(html[:500])


if __name__ == "__main__":
    asyncio.run(main())
