import feedparser
from datetime import datetime
import requests
from bs4 import BeautifulSoup

from core.models import NewsArticle

RSS_URL = "https://onlinetvnepal.com/feed"


def get_thumbnail(article_url):
    """
    Try to scrape a thumbnail image for Online TV Nepal:
    1) Try OpenGraph meta <meta property='og:image'>
    2) Fallback: first <img> found in the page
    """
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(article_url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, "html.parser")

        # Try OpenGraph <meta property="og:image">
        og_img = soup.find("meta", property="og:image")
        if og_img and og_img.get("content"):
            return og_img["content"]

        # Fallback: first image in the article page
        img_tag = soup.find("img")
        if img_tag:
            return img_tag.get("data-src") or img_tag.get("src")

    except Exception as e:
        print(f"[Thumbnail error for Online TV Nepal] {article_url} | {e}")

    return None


def scrape_onlinetvnepal():
    """
    Parse the Online TV Nepal RSS feed and save into NewsArticle model.
    """
    print("Scraping Online TV Nepal RSS...")
    feed = feedparser.parse(RSS_URL)

    for entry in feed.entries:
        title = entry.get("title", "")
        url = entry.get("link", "")
        summary = entry.get("summary", "")

        # Parse published date if available
        try:
            published_date = datetime(*entry.published_parsed[:6])
        except:
            published_date = datetime.now()

        # If no URL, skip
        if not url:
            continue

        # Save article if not already in DB
        article, created = NewsArticle.objects.get_or_create(
            article_url=url,
            defaults={
                "title": title,
                "summary": summary,
                "source_name": "Online TV Nepal",
                "published_at": published_date,
            }
        )

        # Scrape thumbnail only for new articles
        if created and not article.image_url:
            thumb = get_thumbnail(url)
            if thumb:
                article.image_url = thumb
                article.save()

        print("Saved:" if created else "Exists:", title)