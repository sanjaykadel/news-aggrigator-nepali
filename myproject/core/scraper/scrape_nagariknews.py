import feedparser
from datetime import datetime
import requests
from bs4 import BeautifulSoup

from core.models import NewsArticle

RSS_URL = "https://nagariknews.nagariknetwork.com/rss"


def get_thumbnail_from_html(article_url):
    """
    Try to extract a thumbnail from the article page:
      1) OpenGraph meta image
      2) First <img> tag on page
    """
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(article_url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, "html.parser")

        # Try OG meta image
        og = soup.find("meta", property="og:image")
        if og and og.get("content"):
            return og["content"]

        # Fallback: first image
        img = soup.find("img")
        if img:
            return img.get("data-src") or img.get("src")

    except Exception as e:
        print(f"[Thumbnail error for Nagarik News] {article_url} | {e}")
    return None


def scrape_nagariknews():
    """
    Scrape Nagarik News RSS and save to NewsArticle model.
    """
    print("Scraping Nagarik News RSS...")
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
            continue

        # Save article if not exists
        article, created = NewsArticle.objects.get_or_create(
            article_url=url,
            defaults={
                "title": title,
                "summary": summary,
                "source_name": "Nagarik News",
                "published_at": published_date,
            }
        )

        # Scrape thumbnail if newly created
        if created and not article.image_url:
            # Try image inside feed description
            thumb_url = None

            # Try to extract thumbnail from description HTML
            try:
                soup_desc = BeautifulSoup(summary, "html.parser")
                img_tag = soup_desc.find("img")
                if img_tag:
                    thumb_url = img_tag.get("data-src") or img_tag.get("src")
            except:
                thumb_url = None

            # Fallback to OG or page image
            if not thumb_url:
                thumb_url = get_thumbnail_from_html(url)

            if thumb_url:
                article.image_url = thumb_url
                article.save()

        print("Saved:" if created else "Exists:", title)