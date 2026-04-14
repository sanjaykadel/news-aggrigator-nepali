import feedparser
from datetime import datetime
import requests
from bs4 import BeautifulSoup

from core.models import NewsArticle

RSS_URL = "https://nepalsamaya.com/feed"


def get_thumbnail(article_url):
    """
    Extract thumbnail from the Nepal Samaya article page.
    1) Try OpenGraph image (og:image)
    2) Fallback to first <img> in the content
    """
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(article_url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, "html.parser")

        # Try OpenGraph meta image
        og_image = soup.find("meta", property="og:image")
        if og_image and og_image.get("content"):
            return og_image["content"]

        # Fallback: first <img> in page
        img_tag = soup.find("img")
        if img_tag:
            return img_tag.get("data-src") or img_tag.get("src")
    
    except Exception as e:
        print(f"[Nepal Samaya thumbnail error] {article_url} | {e}")

    return None


def scrape_nepalsamaya():
    """
    Parse Nepal Samaya RSS feed and save to NewsArticle model.
    """
    print("Scraping Nepal Samaya RSS...")
    feed = feedparser.parse(RSS_URL)

    for entry in feed.entries:
        title = entry.get("title", "")
        url = entry.get("link", "")
        summary = entry.get("summary", "")

        # Published date
        try:
            if hasattr(entry, "published_parsed"):
                published_date = datetime(*entry.published_parsed[:6])
            else:
                published_date = datetime.now()
        except:
            published_date = datetime.now()

        if not url:
            continue  # skip if no URL

        article, created = NewsArticle.objects.get_or_create(
            article_url=url,
            defaults={
                "title": title,
                "summary": summary,
                "source_name": "Nepal Samaya",
                "published_at": published_date,
            }
        )

        # Scrape thumbnail only for newly created article
        if created and not article.image_url:
            thumb_url = get_thumbnail(url)
            if thumb_url:
                article.image_url = thumb_url
                article.save()

        print("Saved:" if created else "Exists:", title)