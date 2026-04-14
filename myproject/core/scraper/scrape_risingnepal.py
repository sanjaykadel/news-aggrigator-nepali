import feedparser
from datetime import datetime
import requests
from bs4 import BeautifulSoup

from core.models import NewsArticle

RSS_URL = "https://risingnepaldaily.com/feed"


def get_thumbnail(article_url):
    """
    Scrape thumbnail for Rising Nepal Daily articles.
    Looks for <div class="td-post-featured-image"><img src="..."></div>
    """
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(article_url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, "html.parser")

        div = soup.find("div", class_="td-post-featured-image")
        if div:
            img = div.find("img")
            if img:
                return img.get("data-src") or img.get("src")

        # fallback: first img in page
        img = soup.find("img")
        if img:
            return img.get("data-src") or img.get("src")

    except Exception as e:
        print(f"[Thumbnail error] {article_url} | {e}")

    return None


def scrape_risingnepal():
    """
    Parse Rising Nepal Daily RSS feed and save articles into NewsArticle model.
    """
    print("Scraping Rising Nepal Daily RSS...")
    feed = feedparser.parse(RSS_URL)

    for entry in feed.entries:
        title = entry.title
        url = entry.link
        summary = entry.get("summary", "")
        published = entry.get("published", None)

        # Convert published date
        try:
            published_date = datetime(*entry.published_parsed[:6])
        except:
            published_date = None

        # Save article if not exists
        article, created = NewsArticle.objects.get_or_create(
            article_url=url,
            defaults={
                "title": title,
                "summary": summary,
                "source_name": "Rising Nepal Daily",
                "published_at": published_date,
            }
        )

        # Scrape thumbnail for newly created article
        if created and not article.image_url:
            image_url = get_thumbnail(url)
            if image_url:
                article.image_url = image_url
                article.save()
            print("Saved:", title)
        else:
            print("Already exists:", title)


if __name__ == "__main__":
    scrape_risingnepal()