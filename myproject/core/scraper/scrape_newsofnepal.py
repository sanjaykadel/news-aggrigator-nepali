import feedparser
from datetime import datetime
import requests
from bs4 import BeautifulSoup
from lxml import html
from core.models import NewsArticle

RSS_URL = "https://newsofnepal.com/feed"


def get_description_from_xpath(article_url):
    """
    Extract description using XPath for News of Nepal:
    /html/body/div[3]/div/div/div[2]/article[3]/article/div[2]/p[2]
    """
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        response = requests.get(article_url, headers=headers, timeout=15)
        response.raise_for_status()
        
        # Parse HTML with lxml
        tree = html.fromstring(response.content)
        
        # Try the specific XPath first
        description_elements = tree.xpath('/html/body/div[3]/div/div/div[2]/article[3]/article/div[2]/p[2]/text()')
        
        if description_elements:
            description = ' '.join(description_elements).strip()
            if description:
                return description
        
        # Try relative XPath patterns (more flexible)
        relative_patterns = [
            '//div[contains(@class, "entry-content")]/p[2]/text()',
            '//article/div[contains(@class, "post-content")]/p[2]/text()',
            '//div[contains(@class, "article-content")]/p[2]/text()',
            '//div[@class="post-body"]/p[2]/text()',
            '//div[contains(@class, "content")]/p[2]/text()',
            '//article[3]/div[2]/p[2]/text()',
            '//div[@class="entry-content"]/p[1]/text()',
            '//article/div[@class="post-content"]/p[1]/text()',
        ]
        
        for pattern in relative_patterns:
            elements = tree.xpath(pattern)
            if elements and isinstance(elements, list) and len(elements) > 0:
                description = ' '.join(elements).strip()
                if description and len(description) > 20:
                    return description
        
        # Try to find any paragraph in the main content area
        content_patterns = [
            '//div[@class="entry-content"]//p[position() <= 3]/text()',
            '//article[@class="post"]//div[@class="entry-content"]//p[position() <= 3]/text()',
            '//div[@class="post-content"]//p[position() <= 3]/text()',
            '//div[@class="content"]//p[position() <= 3]/text()',
            '//article//div[contains(@class, "content")]//p[position() <= 3]/text()',
        ]
        
        for pattern in content_patterns:
            elements = tree.xpath(pattern)
            if elements:
                description = ' '.join(elements).strip()
                if description and len(description) > 30:
                    return description
        
        # Try with BeautifulSoup as fallback
        soup = BeautifulSoup(response.text, "html.parser")
        
        # Common content selectors for News of Nepal
        content_selectors = [
            'div.entry-content p:nth-of-type(2)',
            'article.post div.entry-content p:nth-of-type(2)',
            'div.post-content p:nth-of-type(2)',
            'div.article-content p:nth-of-type(2)',
            '.post-body p:nth-of-type(2)',
            '.content p:nth-of-type(2)',
            'div.entry-content p:first-child',
            'article.post div.entry-content p:first-child',
            'div.post-content p:first-child',
        ]
        
        for selector in content_selectors:
            element = soup.select_one(selector)
            if element:
                text = element.get_text(strip=True)
                if text and len(text) > 20:
                    return text
        
        # Try meta description
        meta_desc = soup.find('meta', {'name': 'description'})
        if meta_desc and meta_desc.get('content'):
            content = meta_desc['content'].strip()
            if content:
                return content
        
        # Try OpenGraph description
        og_desc = soup.find('meta', {'property': 'og:description'})
        if og_desc and og_desc.get('content'):
            content = og_desc['content'].strip()
            if content:
                return content
        
        # Try Twitter description
        twitter_desc = soup.find('meta', {'name': 'twitter:description'})
        if twitter_desc and twitter_desc.get('content'):
            content = twitter_desc['content'].strip()
            if content:
                return content
        
    except requests.RequestException as e:
        print(f"[Request error] {article_url} | {e}")
    except Exception as e:
        print(f"[Description extraction error] {article_url} | {e}")
    
    return None


def get_thumbnail(article_url):
    """
    Try to get thumbnail from article page:
    1) OpenGraph meta image
    2) Twitter Card image
    3) Featured image by class
    4) First <img> tag in article content
    5) First <img> tag on page
    """
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        response = requests.get(article_url, headers=headers, timeout=15)
        response.raise_for_status()
        
        # Parse with lxml for XPath
        tree = html.fromstring(response.content)
        
        # Try OpenGraph meta image
        og_image = tree.xpath('//meta[@property="og:image"]/@content')
        if og_image and og_image[0]:
            return og_image[0]
        
        # Try Twitter Card image
        twitter_image = tree.xpath('//meta[@name="twitter:image"]/@content')
        if twitter_image and twitter_image[0]:
            return twitter_image[0]
        
        # Try featured image by common classes
        featured_patterns = [
            '//img[contains(@class, "featured")]/@src',
            '//img[contains(@class, "featured-image")]/@src',
            '//img[contains(@class, "post-image")]/@src',
            '//img[contains(@class, "attachment-large")]/@src',
            '//div[contains(@class, "featured-image")]//img/@src',
            '//figure[contains(@class, "featured")]//img/@src',
            '//div[@class="entry-content"]//img[1]/@src',
        ]
        
        for pattern in featured_patterns:
            img_src = tree.xpath(pattern)
            if img_src and img_src[0]:
                return img_src[0]
        
        # Fallback: BeautifulSoup for first image
        soup = BeautifulSoup(response.text, "html.parser")
        
        # Try to find image in article content
        article_content = soup.find('div', class_='entry-content') or soup.find('article') or soup.find('div', class_='content')
        if article_content:
            img = article_content.find('img')
            if img:
                return img.get('data-src') or img.get('src')
        
        # Last resort: first image on page
        img = soup.find('img')
        if img:
            return img.get('data-src') or img.get('src')
        
    except Exception as e:
        print(f"[Thumbnail error] {article_url} | {e}")
    
    return None


def scrape_newsofnepal():
    """
    Parse News of Nepal RSS and save articles in NewsArticle model.
    Uses XPath to extract better descriptions.
    """
    print("Scraping News of Nepal RSS...")
    print("=" * 80)
    
    try:
        feed = feedparser.parse(RSS_URL)
        
        if feed.bozo:  # Check for parsing errors
            print(f"Warning: RSS Feed parsing issue - {feed.bozo_exception}")
    except Exception as e:
        print(f"Error parsing RSS feed: {e}")
        return
    
    articles_created = 0
    articles_updated = 0
    
    for entry in feed.entries:
        title = entry.get("title", "")
        url = entry.get("link", "")
        rss_summary = entry.get("summary", "")
        
        # Clean RSS summary from HTML
        if rss_summary:
            soup = BeautifulSoup(rss_summary, "html.parser")
            rss_summary = soup.get_text(separator=' ', strip=True)
        
        # Parse published date
        published_date = None
        try:
            if hasattr(entry, "published_parsed") and entry.published_parsed:
                published_date = datetime(*entry.published_parsed[:6])
            elif hasattr(entry, "updated_parsed") and entry.updated_parsed:
                published_date = datetime(*entry.updated_parsed[:6])
            else:
                published_date = datetime.now()
        except Exception as e:
            print(f"Date parsing error for {title[:50]}: {e}")
            published_date = datetime.now()
        
        # Skip if no URL
        if not url:
            print(f"Skipping article without URL: {title[:50]}")
            continue
        
        print(f"\nProcessing: {title[:60]}...")
        print(f"URL: {url}")
        
        # Try to get enhanced description from XPath
        enhanced_description = get_description_from_xpath(url)
        
        # Use enhanced description if available, otherwise use RSS summary
        if enhanced_description:
            final_summary = enhanced_description
            print(f"✓ Custom description extracted (length: {len(final_summary)} chars)")
        else:
            final_summary = rss_summary
            print(f"✗ Using RSS summary (length: {len(final_summary)} chars)")
        
        # Clean and truncate summary
        if final_summary:
            # Remove any remaining HTML
            soup = BeautifulSoup(final_summary, "html.parser")
            final_summary = soup.get_text(separator=' ', strip=True)
            
            # Truncate to reasonable length (max 500 chars)
            if len(final_summary) > 500:
                final_summary = final_summary[:497] + "..."
        
        # Create or update article
        article, created = NewsArticle.objects.get_or_create(
            article_url=url,
            defaults={
                "title": title,
                "summary": final_summary or "No description available",
                "source_name": "News of Nepal",
                "published_at": published_date,
            }
        )
        
        # If article exists but has poor summary, update it
        if not created and (not article.summary or article.summary == rss_summary or len(article.summary) < 50):
            if enhanced_description and enhanced_description != article.summary:
                article.summary = final_summary
                article.save()
                articles_updated += 1
                print(f"✓ Updated existing article summary")
        
        # Get thumbnail for new articles or if missing
        if (created or not article.image_url) and not article.image_url:
            print(f"  Fetching thumbnail...")
            image_url = get_thumbnail(url)
            if image_url:
                article.image_url = image_url
                article.save()
                print(f"✓ Thumbnail saved")
            else:
                print(f"✗ No thumbnail found")
        
        if created:
            articles_created += 1
            print(f"✓ Article created")
        else:
            print(f"○ Article already exists")
        
        # Print summary preview
        if final_summary:
            preview = final_summary[:150] + "..." if len(final_summary) > 150 else final_summary
            print(f"  Summary: {preview}")
        
        print("-" * 40)
    
    print("\n" + "=" * 80)
    print(f"Scraping completed!")
    print(f"  ✓ Articles created: {articles_created}")
    print(f"  ✓ Articles updated: {articles_updated}")
    print(f"  ✓ Total processed: {articles_created + articles_updated}")
    print("=" * 80)


def scrape_newsofnepal_batch(limit=5):
    """
    Scrape News of Nepal with a limit (for testing)
    """
    print(f"Scraping News of Nepal RSS (testing mode - limit: {limit} articles)...")
    print("=" * 80)
    
    try:
        feed = feedparser.parse(RSS_URL)
        
        for i, entry in enumerate(feed.entries[:limit]):
            title = entry.get("title", "")
            url = entry.get("link", "")
            
            print(f"\n[{i+1}] Testing: {title[:60]}...")
            print(f"URL: {url}")
            
            # Test description extraction
            description = get_description_from_xpath(url)
            
            if description:
                print(f"✓ SUCCESS: Extracted description")
                print(f"  Length: {len(description)} characters")
                print(f"  Preview: {description[:200]}...")
            else:
                print(f"✗ FAILED: Could not extract description")
                print(f"  RSS summary: {entry.get('summary', 'N/A')[:100]}...")
            
            # Test thumbnail extraction
            thumbnail = get_thumbnail(url)
            if thumbnail:
                print(f"✓ Thumbnail found: {thumbnail[:80]}...")
            else:
                print(f"✗ No thumbnail found")
            
            print("-" * 40)
                
    except Exception as e:
        print(f"Error in batch test: {e}")


def test_specific_article():
    """
    Test XPath extraction on a specific article URL
    """
    import sys
    
    if len(sys.argv) > 2 and sys.argv[1] == "test":
        test_url = sys.argv[2]
        print(f"Testing XPath extraction on: {test_url}")
        print("=" * 80)
        
        description = get_description_from_xpath(test_url)
        if description:
            print("✓ SUCCESSFULLY EXTRACTED DESCRIPTION:")
            print("-" * 40)
            print(description)
            print("-" * 40)
            print(f"Length: {len(description)} characters")
        else:
            print("✗ FAILED TO EXTRACT DESCRIPTION")
        
        print("\n" + "=" * 80)
        print("Testing thumbnail extraction...")
        thumbnail = get_thumbnail(test_url)
        if thumbnail:
            print(f"✓ Thumbnail URL: {thumbnail}")
        else:
            print("✗ No thumbnail found")
    else:
        print("Usage: python -m core.scraper test <article_url>")


# For testing XPath extraction on a specific article
if __name__ == "__main__":
    import sys
    
    # Test mode with specific URL
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        if len(sys.argv) > 2:
            test_specific_article()
        else:
            print("Please provide an article URL")
            print("Usage: python -m core.scraper test https://newsofnepal.com/article-url")
    
    # Batch test mode
    elif len(sys.argv) > 1 and sys.argv[1] == "batch":
        limit = int(sys.argv[2]) if len(sys.argv) > 2 else 5
        scrape_newsofnepal_batch(limit)
    
    # Normal scraping mode
    else:
        scrape_newsofnepal()