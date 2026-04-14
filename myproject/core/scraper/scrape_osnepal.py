import feedparser
from datetime import datetime
import requests
from bs4 import BeautifulSoup
from lxml import html
from core.models import NewsArticle

RSS_URL = "https://osnepal.com/feed"


def get_description_from_xpath(article_url):
    """
    Extract description using XPath:
    //*[@id="content-wrap"]/section[1]/div/div/div/div/div[3]/div[2]/p[1]
    """
    try:
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        response = requests.get(article_url, headers=headers, timeout=10)
        response.raise_for_status()
        
        # Parse HTML with lxml
        tree = html.fromstring(response.content)
        
        # Try the specific XPath first
        description_elements = tree.xpath('//*[@id="content-wrap"]/section[1]/div/div/div/div/div[3]/div[2]/p[1]/text()')
        
        if description_elements:
            description = ' '.join(description_elements).strip()
            if description:
                return description
        
        # Fallback XPath patterns
        fallback_patterns = [
            '//div[@class="post-content"]/p[1]/text()',
            '//article[@class="post"]/div[@class="entry-content"]/p[1]/text()',
            '//section[@class="article-content"]/p[1]/text()',
            '//div[@class="content"]/p[1]/text()',
            '//div[@class="description"]/text()',
            '//meta[@name="description"]/@content',
            '//meta[@property="og:description"]/@content',
        ]
        
        for pattern in fallback_patterns:
            elements = tree.xpath(pattern)
            if elements:
                if isinstance(elements, list) and len(elements) > 0:
                    description = ' '.join(elements).strip()
                    if description:
                        return description
                elif isinstance(elements, str) and elements.strip():
                    return elements.strip()
        
        # Try BeautifulSoup as last resort
        soup = BeautifulSoup(response.text, "html.parser")
        
        # Try to find the main content
        content_selectors = [
            'div.post-content p:first-child',
            'article.post div.entry-content p:first-child',
            'section.article-content p:first-child',
            'div.content p:first-child',
            'div.description',
            '.post-description',
            '.article-description'
        ]
        
        for selector in content_selectors:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        
        # Try meta description
        meta_desc = soup.find('meta', {'name': 'description'})
        if meta_desc and meta_desc.get('content'):
            return meta_desc['content']
        
        # Try OpenGraph description
        og_desc = soup.find('meta', {'property': 'og:description'})
        if og_desc and og_desc.get('content'):
            return og_desc['content']
        
    except Exception as e:
        print(f"[Description extraction error] {article_url} | {e}")
    
    return None


def get_thumbnail(article_url):
    """
    Try to get a thumbnail image:
    1) OpenGraph <meta property='og:image'>
    2) Twitter Card image
    3) First <img> tag in the article
    4) Featured image by class
    """
    try:
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        response = requests.get(article_url, headers=headers, timeout=10)
        response.raise_for_status()
        
        # Parse with lxml for XPath support
        tree = html.fromstring(response.content)
        
        # Try OpenGraph meta image
        og_image = tree.xpath('//meta[@property="og:image"]/@content')
        if og_image and og_image[0]:
            return og_image[0]
        
        # Try Twitter Card image
        twitter_image = tree.xpath('//meta[@name="twitter:image"]/@content')
        if twitter_image and twitter_image[0]:
            return twitter_image[0]
        
        # Try to find featured image by class
        featured_img = tree.xpath('//img[contains(@class, "featured") or contains(@class, "featured-image")]/@src')
        if featured_img and featured_img[0]:
            return featured_img[0]
        
        # Fallback: first <img> tag
        soup = BeautifulSoup(response.text, "html.parser")
        img_tag = soup.find("img")
        if img_tag:
            return img_tag.get("data-src") or img_tag.get("src")
        
    except Exception as e:
        print(f"[Thumbnail error] {article_url} | {e}")
    
    return None


def scrape_osnepal():
    """
    Parse OSNepal RSS and save articles into NewsArticle model.
    Uses XPath to extract better descriptions.
    """
    print("Scraping OSNepal RSS...")
    
    try:
        feed = feedparser.parse(RSS_URL)
        
        if feed.bozo:  # Check for parsing errors
            print(f"RSS Feed parsing warning: {feed.bozo_exception}")
    except Exception as e:
        print(f"Error parsing RSS feed: {e}")
        return
    
    for entry in feed.entries:
        title = entry.get("title", "")
        url = entry.get("link", "")
        rss_summary = entry.get("summary", "")
        
        # Parse published date if available
        try:
            if hasattr(entry, "published_parsed") and entry.published_parsed:
                published_date = datetime(*entry.published_parsed[:6])
            else:
                published_date = datetime.now()
        except Exception:
            published_date = datetime.now()
        
        # Skip if no link
        if not url:
            continue
        
        # Try to get better description from XPath
        enhanced_description = get_description_from_xpath(url)
        
        # Use enhanced description if available, otherwise use RSS summary
        final_summary = enhanced_description if enhanced_description else rss_summary
        
        # Clean up summary (remove HTML tags if any)
        if final_summary:
            soup = BeautifulSoup(final_summary, "html.parser")
            final_summary = soup.get_text(separator=' ', strip=True)
        
        # Truncate summary if too long (max 500 characters)
        if final_summary and len(final_summary) > 500:
            final_summary = final_summary[:497] + "..."
        
        # Create or update article
        article, created = NewsArticle.objects.get_or_create(
            article_url=url,
            defaults={
                "title": title,
                "summary": final_summary or rss_summary,
                "source_name": "OSNepal",
                "published_at": published_date,
            }
        )
        
        # If article exists but has no summary, update it
        if not created and (not article.summary or article.summary == rss_summary):
            if enhanced_description:
                article.summary = final_summary
                article.save()
                print(f"Updated summary for: {title}")
        
        # Scrape thumbnail only for new articles or if missing
        if (created or not article.image_url) and not article.image_url:
            thumb_url = get_thumbnail(url)
            if thumb_url:
                article.image_url = thumb_url
                article.save()
        
        status = "Created" if created else "Exists"
        print(f"{status}: {title[:50]}...")
        
        # Print description preview
        if final_summary:
            print(f"  Description: {final_summary[:100]}...")
        print("-" * 80)


def scrape_osnepal_batch(limit=10):
    """
    Scrape OSNepal with a limit on number of articles (for testing)
    """
    print(f"Scraping OSNepal RSS (limit: {limit} articles)...")
    
    try:
        feed = feedparser.parse(RSS_URL)
        
        for i, entry in enumerate(feed.entries[:limit]):
            title = entry.get("title", "")
            url = entry.get("link", "")
            rss_summary = entry.get("summary", "")
            
            print(f"\n[{i+1}] Processing: {title[:60]}...")
            
            # Try to get enhanced description
            enhanced_desc = get_description_from_xpath(url)
            
            if enhanced_desc:
                print(f"  ✓ Extracted custom description: {enhanced_desc[:100]}...")
            else:
                print(f"  ✗ Using RSS summary: {rss_summary[:100]}...")
            
            print(f"  URL: {url}")
            
    except Exception as e:
        print(f"Error in batch scrape: {e}")
