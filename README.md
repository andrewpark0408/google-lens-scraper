# Google Lens Exact Match Scraper API

A REST API that accepts an image URL, runs a full Google Lens visual search via browser automation, navigates to the Exact Match tab, and returns the raw page HTML.

---

## What it does

1. Launches a headless Chromium browser with stealth settings
2. Navigates to google.com and clicks the Google Lens camera icon
3. Pastes the image URL and submits the search
4. Waits for the results page, then clicks the **Exact match** tab
5. Returns the full HTML of that page as the API response

---

## Setup and installation

**Requirements:** Python 3.11+

```bash
git clone <your-repo-url>
cd google-lens-scraper

python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

pip install fastapi uvicorn playwright
playwright install chromium
```

---

## Run locally

```bash
uvicorn main:app --port 8000
```

Verify it's running:

```bash
curl http://localhost:8000/health
# {"status":"ok"}
```

---

## Expose publicly with ngrok

```bash
ngrok http 8000
```

ngrok will print a forwarding URL like `https://abc123.ngrok-free.app`. Use that as your base URL for remote testing.

---

## Example API call

```bash
curl "http://localhost:8000/google-lens?imageUrl=https://i.ebayimg.com/00/s/MTYwMFgxNjAw/z/BVcAAOSwS9m4zOb/%24_57.JPG"
```

Returns: the raw HTML string of the Google Lens Exact Match results page.

---

## Scraping approach

The scraper uses **Playwright** (async Chromium) to replay the exact flow a human performs manually. There is no API reverse-engineering — the browser navigates Google's UI step by step, which makes it resilient to frontend changes but slower than a direct HTTP approach.

Each request goes through a helper `_scrape_with_proxy()` that accepts a proxy, user agent, and viewport, keeping rotation concerns separate from the scraping logic.

---

## Anti-bot evasion strategies

| Technique | Detail |
|---|---|
| Webdriver flag removal | JS injection hides `navigator.webdriver` so Chromium doesn't self-identify as automated |
| Stealth launch flags | `--disable-blink-features=AutomationControlled` suppresses Chromium's automation indicators |
| User agent rotation | Randomly selected from 6 realistic Chrome UA strings on every request |
| Viewport rotation | Randomly chosen from 1920×1080, 1440×900, and 1366×768 on every request |
| Random delays | 1–3 second async sleep between every major action to simulate human pacing |
| Realistic headers | `Accept`, `Accept-Language`, locale, and timezone set to match a real US browser session |

---

## Proxy rotation

The scraper maintains a pool of 12 proxies. On each request it:

1. Picks a random proxy from the pool
2. Removes it from the pool so it won't be retried on the same request
3. Retries up to 3 times with different proxies on failure
4. Falls back to a direct (no-proxy) connection if the entire pool is exhausted

**Free proxies die fast.** The proxies hardcoded in `scraper.py` will likely be dead within hours of being published. For the real 1,000-request test, use a reliable source:

- [MrScraper](https://mrscraper.com) — offers free proxy access on request, designed for scraping workloads
- Replace the `PROXIES` list in `scraper.py` with fresh proxies from your provider before the test run

---

## Known limitations

- **CAPTCHA risk at scale** — Google detects repeated automated traffic from the same IP and will serve CAPTCHAs instead of results. Proxy rotation reduces but does not eliminate this. Expect a higher failure rate as request volume grows.
- **Free proxy reliability** — public free proxies have short lifespans and low success rates. At 1,000 requests/hour, a paid rotating proxy service is effectively required to meet the ≥300 success threshold.
- **Latency** — each request runs a full browser session including page loads and artificial delays, typically 15–40 seconds per request. This meets the ≤60s requirement but leaves little headroom.
- **Concurrency** — each request spawns its own Playwright browser instance. Running many in parallel will consume significant memory and CPU. Tune `uvicorn` workers and add a request queue if running at high concurrency.
