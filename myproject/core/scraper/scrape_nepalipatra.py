import feedparser
from datetime import datetime
import requests
from bs4 import BeautifulSoup
from core.models import NewsArticle

RSS_URL = "https://nepalipatra.com/feed"

def get_thumbnail(article_url):
    """Return a valid image URL using OpenGraph fallback"""
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(article_url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, "html.parser")
        og = soup.find("meta", property="og:image")
        if og and og.get("content"):
            return og["content"]
        img = soup.find("img")
        if img:
            return img.get("data-src") or img.get("src")
    except:
        return None
    return None

def scrape_nepalipatra():
    feed = feedparser.parse(RSS_URL)
    for entry in feed.entries:
        title = entry.get("title", "No Title")
        url = entry.get("link")
        summary = entry.get("summary", "")
        published_date = None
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
                "source_name": "NepaliPatra",
                "published_at": published_date,
            }
        )

        if created and not article.image_url:
            image_url = get_thumbnail(url)
            if image_url:
                article.image_url = image_url
                article.save()
        print("Saved:", title if created else "Already exists:", title)