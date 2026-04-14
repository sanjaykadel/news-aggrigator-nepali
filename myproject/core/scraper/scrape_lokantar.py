import feedparser
from datetime import datetime
import requests
from bs4 import BeautifulSoup

from core.models import NewsArticle

RSS_URL = "https://lokaantar.com/feed"


def get_thumbnail(article_url):
    """
    Try to extract a thumbnail from the Lokantar article page:
    1) OpenGraph meta image
    2) First <img> inside article content
    """
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(article_url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, "html.parser")

        # 1️⃣ Try OpenGraph <meta property="og:image">
        og_img = soup.find("meta", property="og:image")
        if og_img and og_img.get("content"):
            return og_img["content"]

        # 2️⃣ Fallback: first <img> on the page
        img = soup.find("img")
        if img:
            return img.get("data-src") or img.get("src")

    except Exception as e:
        print(f"[Lokantar thumbnail error] {article_url} | {e}")

    return None


def scrape_lokantar():
    """
    Parse the Lokantar RSS feed and save articles into NewsArticle model.
    """
    print("Scraping Lokantar RSS...")
    feed = feedparser.parse(RSS_URL)

    for entry in feed.entries:
        title = entry.get("title", "")
        url = entry.get("link", "")
        summary = entry.get("summary", "")

        # Parse published date if available
        published_date = None
        try:
            if hasattr(entry, "published_parsed"):
                published_date = datetime(*entry.published_parsed[:6])
            else:
                published_date = datetime.now()
        except:
            published_date = datetime.now()

        if not url:
            continue  # skip if no link

        article, created = NewsArticle.objects.get_or_create(
            article_url=url,
            defaults={
                "title": title,
                "summary": summary,
                "source_name": "Lokantar",
                "published_at": published_date,
            }
        )

        # Only scrape thumbnail for newly created article
        if created and not article.image_url:
            thumb_url = get_thumbnail(url)
            if thumb_url:
                article.image_url = thumb_url
                article.save()

        print("Saved:" if created else "Exists:", title)