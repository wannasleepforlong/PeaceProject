import pandas as pd
import requests
import io
import zipfile
import re
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
from bs4 import BeautifulSoup

class GDELTHistoricalMonitor:
    """
    Fetches historical GDELT GKG data for a full month,
    finds the top N most relevant/popular tension articles.
    """

    GKG_BASE = "http://data.gdeltproject.org/gdeltv2/{timestamp}.gkg.csv.zip"
    MASTER_URL = "http://data.gdeltproject.org/gdeltv2/masterfilelist.txt"

    COL_DATE      = 1
    COL_THEMES    = 7
    COL_LOCATIONS = 9
    COL_PERSONS   = 11
    COL_TONE      = 15
    COL_SOURCEURL = 26

    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }

    # ------------------------------------------------------------------ #
    #  URL / Title helpers (same as live version)                         #
    # ------------------------------------------------------------------ #

    def extract_url(self, raw: str) -> str:
        if pd.isna(raw):
            return ""
        raw = str(raw)
        match = re.search(r'<PAGE_LINKS>(https?://[^<]+)</PAGE_LINKS>', raw)
        raw_url = match.group(1) if match else ""
        if not raw_url:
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

    # ------------------------------------------------------------------ #
    #  Generate all 15-min timestamps for a month                        #
    # ------------------------------------------------------------------ #

    def _month_timestamps(self, year: int, month: int):
        """Yield all 15-minute interval timestamps for the given month."""
        start = datetime(year, month, 1, 0, 0)
        # First day of next month
        if month == 12:
            end = datetime(year + 1, 1, 1)
        else:
            end = datetime(year, month + 1, 1)

        current = start
        while current < end:
            yield current.strftime("%Y%m%d%H%M%S")
            current += timedelta(minutes=15)

    # ------------------------------------------------------------------ #
    #  Download + filter a single GKG file                               #
    # ------------------------------------------------------------------ #

    def _fetch_single_gkg(self, timestamp: str, country1: str, country2: str, theme: str) -> pd.DataFrame:
        url = self.GKG_BASE.format(timestamp=timestamp)
        try:
            resp = requests.get(url, timeout=30)
            if resp.status_code == 404:
                return pd.DataFrame()
            resp.raise_for_status()

            with zipfile.ZipFile(io.BytesIO(resp.content)) as z:
                with z.open(z.namelist()[0]) as f:
                    df = pd.read_csv(f, sep='\t', encoding='latin-1',
                                     header=None, low_memory=False,
                                     usecols=[self.COL_DATE, self.COL_THEMES, self.COL_LOCATIONS,
                                              self.COL_PERSONS, self.COL_TONE, self.COL_SOURCEURL])

            df.columns = ['Date', 'Themes', 'Locations', 'Persons', 'Tone', 'RawURL']

            # Filter theme
            df = df[df['Themes'].str.contains(theme, na=False)]
            if df.empty:
                return pd.DataFrame()

            # Filter both countries present
            def has_both(loc):
                if pd.isna(loc):
                    return False
                return country1 in str(loc) and country2 in str(loc)

            df = df[df['Locations'].apply(has_both)]
            return df

        except Exception:
            return pd.DataFrame()

    # ------------------------------------------------------------------ #
    #  Main: fetch whole month, rank, return top N                       #
    # ------------------------------------------------------------------ #

    def fetch_month_tension(
        self,
        year: int,
        month: int,
        country1: str = "IR",
        country2: str = "US",
        theme: str = "MILITARY",
        top_n: int = 15,
        max_workers: int = 8,
    ) -> pd.DataFrame:
        """
        Download all GKG files for the given month, filter by country pair
        and theme, then return the top_n most relevant articles ranked by
        a composite score (mention frequency × |tone|).
        """
        timestamps = list(self._month_timestamps(year, month))
        total = len(timestamps)
        print(f"Processing {total} GKG files for {year}-{month:02d} "
              f"({country1} vs {country2}, theme={theme})...")

        all_frames = []
        completed = 0

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {
                executor.submit(self._fetch_single_gkg, ts, country1, country2, theme): ts
                for ts in timestamps
            }
            for future in as_completed(futures):
                completed += 1
                if completed % 50 == 0:
                    print(f"  Progress: {completed}/{total} files processed, "
                          f"{sum(len(f) for f in all_frames)} rows so far...")
                result = future.result()
                if not result.empty:
                    all_frames.append(result)

        if not all_frames:
            print("No matching articles found.")
            return pd.DataFrame()

        df = pd.concat(all_frames, ignore_index=True)
        print(f"\nTotal raw matches: {len(df)} rows across {len(all_frames)} files")

        # Parse URL and title
        df['URL']   = df['RawURL'].apply(self.extract_url)
        df['Title'] = df['RawURL'].apply(self.extract_title)
        df = df[df['URL'] != ""]

        # Parse tone score (first field = overall tone)
        df['Tone_Score'] = pd.to_numeric(
            df['Tone'].str.split(',').str[0], errors='coerce'
        )
        df = df.dropna(subset=['Tone_Score'])

        # ---- Ranking ------------------------------------------------- #
        # Count how many times each URL appeared (proxy for importance)
        url_counts = df['URL'].value_counts().rename('Mention_Count')
        df = df.merge(url_counts, left_on='URL', right_index=True)

        # Deduplicate — keep the row with worst (most negative) tone per URL
        df = df.sort_values('Tone_Score').drop_duplicates(subset='URL', keep='first')

        # Composite score: high mention count + strongly negative tone = most relevant
        df['Relevance'] = df['Mention_Count'] * df['Tone_Score'].abs()
        df = df.sort_values('Relevance', ascending=False)

        top = df.head(top_n)[['Date', 'Title', 'URL', 'Tone_Score', 'Mention_Count', 'Relevance', 'Persons']]
        return top.reset_index(drop=True)

    # ------------------------------------------------------------------ #
    #  Optional: scrape article text for the top results                 #
    # ------------------------------------------------------------------ #

    def scrape_article(self, url: str, timeout: int = 10) -> dict:
        result = {"url": url, "title": "", "text": "", "error": None}
        try:
            resp = requests.get(url, headers=self.HEADERS, timeout=timeout)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
            for tag in soup(["script", "style", "nav", "footer", "header",
                             "aside", "form", "iframe", "noscript"]):
                tag.decompose()
            title_tag = soup.find("h1") or soup.find("title")
            result["title"] = title_tag.get_text(strip=True) if title_tag else ""
            text = ""
            for selector in ["article", '[class*="article-body"]', '[class*="story-body"]',
                             '[class*="post-content"]', '[class*="entry-content"]', "main"]:
                container = soup.select_one(selector)
                if container:
                    text = " ".join(p.get_text(strip=True) for p in container.find_all("p"))
                    if len(text) > 200:
                        break
            if len(text) < 200:
                text = " ".join(p.get_text(strip=True) for p in soup.find_all("p"))
            result["text"] = text.strip()
        except requests.HTTPError as e:
            result["error"] = f"HTTP {e.response.status_code}"
        except Exception as e:
            result["error"] = f"{e}"
        return result


# ------------------------------------------------------------------ #
#  EXECUTION                                                          #
# ------------------------------------------------------------------ #

if __name__ == "__main__":
    monitor = GDELTHistoricalMonitor()

    # Fetch top 15 Iran-US military tension articles from February 2026
    top_articles = monitor.fetch_month_tension(
        year=2026, month=2,
        country1="IR", country2="US",
        theme="MILITARY",
        top_n=15,
        max_workers=8,
    )

    print(f"\n{'='*60}")
    print(f"TOP {len(top_articles)} ARTICLES")
    print(f"{'='*60}")

    for i, row in top_articles.iterrows():
        print(f"\n[{i+1}] {row['Title']}")
        print(f"     Tone      : {row['Tone_Score']:.2f}")
        print(f"     Mentions  : {row['Mention_Count']}")
        print(f"     Relevance : {row['Relevance']:.1f}")
        print(f"     URL       : {row['URL']}")

    # Optionally scrape text for top 5
    print(f"\n{'='*60}")
    print("SCRAPING TEXT FOR TOP 5...")
    print(f"{'='*60}")
    for i, row in top_articles.head(5).iterrows():
        art = monitor.scrape_article(row['URL'])
        print(f"\n[{i+1}] {art['title'] or row['Title']}")
        if art['error']:
            print(f"     ERROR: {art['error']}")
        else:
            print(f"     {art['text'][:400]}...")