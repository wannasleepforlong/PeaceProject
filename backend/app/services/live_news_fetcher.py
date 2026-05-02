import pandas as pd
import requests
import io
import zipfile
import re
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, as_completed


class LiveDataFetcher:
    """Thin NewsAPI wrapper used by graph building."""

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://newsapi.org/v2/everything"

    def fetch_recent_news(self, query: str, hours: int = 168, page_size: int = 5) -> dict:
        params = {
            "q": query,
            "language": "en",
            "sortBy": "publishedAt",
            "pageSize": page_size,
            "apiKey": self.api_key
        }
        response = requests.get(self.base_url, params=params, timeout=20)
        response.raise_for_status()
        return response.json()


class GDELTGraphMonitor:
    def __init__(self):
        self.last_update_url = "http://data.gdeltproject.org/gdeltv2/lastupdate.txt"
        self.COL_DATE = 1
        self.COL_THEMES = 7
        self.COL_LOCATIONS = 9
        self.COL_PERSONS = 11
        self.COL_TONE = 15
        self.COL_SOURCEURL = 26
        self.HEADERS = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
        }

    def extract_url(self, raw: str) -> str:
        if pd.isna(raw):
            return ""
        raw = str(raw)
        match = re.search(r'<PAGE_LINKS>(https?://[^<]+)</PAGE_LINKS>', raw)
        if match:
            raw_url = match.group(1)
        else:
            match = re.search(r'https?://[^\s<>"]+', raw)
            if not match:
                return ""
            raw_url = match.group(0)
        first_url = raw_url.split(';')[0].strip()
        first_url = re.sub(r'/amp/?$', '', first_url, flags=re.IGNORECASE)
        first_url = first_url.replace('?amp=1', '').replace('&amp=1', '')
        return first_url

    def extract_title(self, raw: str) -> str:
        if pd.isna(raw):
            return ""
        match = re.search(r'<PAGE_TITLE>([^<]+)</PAGE_TITLE>', str(raw))
        return match.group(1).strip() if match else ""

    def scrape_article(self, url: str, timeout: int = 10) -> dict:
        """Scrape article text from a URL."""
        result = {"url": url, "title": "", "text": "", "error": None}
        try:
            resp = requests.get(url, headers=self.HEADERS, timeout=timeout)
            resp.raise_for_status()

            soup = BeautifulSoup(resp.text, "html.parser")

            # Strip noise
            for tag in soup(["script", "style", "nav", "footer", "header",
                             "aside", "form", "iframe", "noscript", "figure"]):
                tag.decompose()

            # Title
            title_tag = soup.find("h1") or soup.find("title")
            result["title"] = title_tag.get_text(strip=True) if title_tag else ""

            # Try semantic article containers in priority order
            text = ""
            for selector in [
                "article",
                '[class*="article-body"]', '[class*="article_body"]',
                '[class*="story-body"]',   '[class*="story_body"]',
                '[class*="post-content"]', '[class*="post_content"]',
                '[class*="entry-content"]',
                "main",
                '[role="main"]',
            ]:
                container = soup.select_one(selector)
                if container:
                    paras = container.find_all("p")
                    text = " ".join(p.get_text(strip=True) for p in paras)
                    if len(text) > 200:
                        break

            # Hard fallback: every <p> on the page
            if len(text) < 200:
                text = " ".join(p.get_text(strip=True) for p in soup.find_all("p"))

            result["text"] = text.strip()

        except requests.HTTPError as e:
            result["error"] = f"HTTP {e.response.status_code}"
        except requests.RequestException as e:
            result["error"] = f"Request failed: {e}"
        except Exception as e:
            result["error"] = f"Parse error: {e}"

        return result

    def scrape_articles_parallel(self, urls: list, max_workers: int = 4) -> list:
        """Scrape multiple URLs in parallel, preserving order."""
        results = [None] * len(urls)
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_idx = {executor.submit(self.scrape_article, url): i
                             for i, url in enumerate(urls)}
            for future in as_completed(future_to_idx):
                idx = future_to_idx[future]
                results[idx] = future.result()
        return results

    def fetch_country_tension(self, country1="IN", country2="CN", theme="MILITARY"):
        print("Fetching geopolitical tension data...")

        r = requests.get(self.last_update_url)
        gkg_link = r.text.split('\n')[2].split(' ')[2].strip()

        file_res = requests.get(gkg_link)
        with zipfile.ZipFile(io.BytesIO(file_res.content)) as z:
            with z.open(z.namelist()[0]) as f:
                df = pd.read_csv(f, sep='\t', encoding='latin-1', header=None, low_memory=False)

        df = df[[self.COL_DATE, self.COL_THEMES, self.COL_LOCATIONS,
                 self.COL_PERSONS, self.COL_TONE, self.COL_SOURCEURL]]
        df.columns = ['Date', 'Themes', 'Locations', 'Persons', 'Tone', 'RawURL']
        df = df[df['Themes'].str.contains(theme, na=False)]

        def has_both_countries(locations):
            if pd.isna(locations):
                return False
            return (country1 in locations) and (country2 in locations)

        tension_df = df[df['Locations'].apply(has_both_countries)].copy()
        tension_df['Tone_Score'] = tension_df['Tone'].str.split(',').str[0].astype(float)
        tension_df['URL']   = tension_df['RawURL'].apply(self.extract_url)
        tension_df['Title'] = tension_df['RawURL'].apply(self.extract_title)
        tension_df = tension_df[tension_df['URL'] != ""]

        return tension_df


if __name__ == "__main__":
    monitor = GDELTGraphMonitor()

    tension_data = monitor.fetch_country_tension("IR", "US", theme="MILITARY")
    print(f"Found {len(tension_data)} tension events.")

    top_events = tension_data.sort_values(by='Tone_Score').head(5)
    urls = top_events['URL'].tolist()

    print(f"Scraping {len(urls)} articles in parallel...\n")
    articles = monitor.scrape_articles_parallel(urls, max_workers=4)

    for i, art in enumerate(articles, 1):
        print("=" * 60)
        if art["error"]:
            print(f"[{i}] FAILED — {art['error']}")
            print(f"     URL: {art['url']}")
        else:
            print(f"[{i}] {art['title']}")
            print(f"     URL  : {art['url']}")
            print(f"     Chars: {len(art['text'])}")
            print(f"     Text : {art['text'][:400]}...")
