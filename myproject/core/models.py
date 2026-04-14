from django.db import models

class NewsArticle(models.Model):

    # Basic Info
    title = models.CharField(max_length=500)
    summary = models.TextField(blank=True)
    content = models.TextField(blank=True)

    # Source Info
    source_name = models.CharField(max_length=200)
    source_url = models.URLField(blank=True)

    # Article URL
    article_url = models.URLField(unique=True)

    # Media
    image_url = models.URLField(blank=True, null=True)

    # Classification
    category = models.CharField(max_length=100, blank=True)
    tags = models.CharField(max_length=300, blank=True)

    # Author
    author = models.CharField(max_length=200, blank=True)

    # Metrics
    views = models.PositiveIntegerField(default=0)
    clicks = models.PositiveIntegerField(default=0)

    # Dates
    published_at = models.DateTimeField(null=True, blank=True)
    scraped_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title