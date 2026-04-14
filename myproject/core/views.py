from django.shortcuts import render
from core.models import NewsArticle

def home(request):
    news = NewsArticle.objects.all().order_by("-published_at")

    sources = NewsArticle.objects.values_list("source_name", flat=True).distinct()
    sidebar_data = {}

    for source in sources:
        sidebar_data[source] = NewsArticle.objects.filter(
            source_name=source
        ).order_by("-published_at")[:5]

    return render(request, "core/home.html", {
        "news": news,
        "sidebar_data": sidebar_data
    })
def about(request):
    return render(request, "core/about.html", {"content": "About Page"})


def contact(request):
    return render(request, "base.html", {"content": "Contact Page"})


from django.http import JsonResponse
from django.core.management import call_command
import os


def run_scrapers(request):
    # सुरक्षा token (IMPORTANT)
    token = request.GET.get("token")

    if token != os.environ.get("SCRAPE_TOKEN", "dev123"):
        return JsonResponse({"error": "Unauthorized"}, status=403)

    try:
        call_command("scrape_all")  # your command name
        return JsonResponse({"status": "Scraping completed successfully"})
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)