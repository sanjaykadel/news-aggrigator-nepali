from django.contrib import admin
from .models import NewsArticle

# Register the NewsArticle model
@admin.register(NewsArticle)
class NewsArticleAdmin(admin.ModelAdmin):
    list_display = ("title", "source_name", "published_at", "article_url")
    search_fields = ("title", "summary", "source_name")
    list_filter = ("source_name",)
    readonly_fields = ("published_at",)