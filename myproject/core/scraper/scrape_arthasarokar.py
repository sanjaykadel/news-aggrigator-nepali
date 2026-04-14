import feedparser
from datetime import datetime
import requests
from bs4 import BeautifulSoup

from core.models import NewsArticle

RSS_URL = "https://arthasarokar.com/feed"


def get_thumbnail(article_url):
    """
    Try to get a thumbnail image from the article page:
     1) Try OpenGraph meta image (`og:image`)
     2) Fallback to first <img> tag
    """
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(article_url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, "html.parser")

        # 1️⃣ OpenGraph image
        og_tag = soup.find("meta", property="og:image")
        if og_tag and og_tag.get("content"):
            return og_tag["content"]

        # 2️⃣ Fallback: first <img> in the page
        img_tag = soup.find("img")
        if img_tag:
            return img_tag.get("data-src") or img_tag.get("src")

    except Exception as e:
        print(f"[ArthaSarokar thumbnail error] {article_url} | {e}")

    return None


def scrape_arthasarokar():
    """
    Parse ArthaSarokar RSS and save articles in NewsArticle model.
    """
    print("Scraping ArthaSarokar RSS...")
    feed = feedparser.parse(RSS_URL)

    for entry in feed.entries:
        title = entry.get("title", "")
        url = entry.get("link", "")
        summary = entry.get("summary", "")

        # Parse published date
        try:
            if hasattr(entry, "published_parsed"):
                published_date = datetime(*entry.published_parsed[:6])
            else:
                published_date = datetime.now()
        except:
            published_date = datetime.now()

        if not url:
            continue  # skip articles without a link

        article, created = NewsArticle.objects.get_or_create(
            article_url=url,
            defaults={
                "title": title,
                "summary": summary,
                "source_name": "ArthaSarokar",
                "published_at": published_date,
            }
        )

        # Scrape thumbnail only for new articles
        if created and not article.image_url:
            thumb_url = get_thumbnail(url)
            if thumb_url:
                article.image_url = thumb_url
                article.save()

        print("Saved:" if created else "Exists:", title)