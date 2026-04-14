import feedparser
from datetime import datetime
import requests
from bs4 import BeautifulSoup

from core.models import NewsArticle

RSS_URL = "https://onlinekhabar.com/feed"

def get_thumbnail(article_url):
    """
    Scrape the thumbnail from the article page.
    Looks for <div class="post-thumbnail"><img src="...">
    """
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(article_url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, "html.parser")
        thumb_div = soup.find("div", class_="post-thumbnail")
        if thumb_div:
            img = thumb_div.find("img")
            if img and img.get("src"):
                return img["src"]
    except Exception as e:
        print("Thumbnail error for URL:", article_url, "|", e)
    return None


def scrape_onlinekhabar():
    """
    Scrape OnlineKhabar RSS feed and save to NewsArticle model.
    """
    print("Scraping OnlineKhabar RSS feed...")
    feed = feedparser.parse(RSS_URL)

    for entry in feed.entries:
        title = entry.title
        url = entry.link
        summary = entry.get("summary", "")
        published = entry.get("published", None)

        # Convert published time
        try:
            published_date = datetime(*entry.published_parsed[:6])
        except:
            published_date = None

        # Check if article exists
        article, created = NewsArticle.objects.get_or_create(
            article_url=url,
            defaults={
                "title": title,
                "summary": summary,
                "source_name": "OnlineKhabar",
                "published_at": published_date,
            }
        )

        # If newly created and no image, scrape thumbnail
        if created and not article.image_url:
            image_url = get_thumbnail(url)
            if image_url:
                article.image_url = image_url
                article.save()
            print("Saved:", title)
        else:
            print("Already exists:", title)