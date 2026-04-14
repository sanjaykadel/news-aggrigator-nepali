from django.core.management.base import BaseCommand

# import all scrapers
from core.scraper.scrape_onlinekhabar import scrape_onlinekhabar
from core.scraper.scrape_setopati import scrape_setopati
from core.scraper.scrape_risingnepal import scrape_risingnepal
from core.scraper.scrape_nepalipatra import scrape_nepalipatra
from core.scraper.scrape_rajdhanidaily import scrape_rajdhanidaily
from core.scraper.scrape_nagariknews import scrape_nagariknews
from core.scraper.scrape_baahrakhari import scrape_baahrakhari
from core.scraper.scrape_lokantar import scrape_lokantar
from core.scraper.scrape_newsofnepal import scrape_newsofnepal
from core.scraper.scrape_onlinetvnepal import scrape_onlinetvnepal
from core.scraper.scrape_osnepal import scrape_osnepal
from core.scraper.scrape_arthasarokar import scrape_arthasarokar
from core.scraper.scrape_nepalsamaya import scrape_nepalsamaya


class Command(BaseCommand):
    help = "Run all scrapers"

    def handle(self, *args, **kwargs):
        self.stdout.write("Starting scraping...")

        scrapers = [
            scrape_onlinekhabar,
            scrape_setopati,
            scrape_risingnepal,
            scrape_nepalipatra,
            scrape_rajdhanidaily,
            scrape_nagariknews,
            scrape_baahrakhari,
            scrape_lokantar,
            scrape_newsofnepal,
            scrape_onlinetvnepal,
            scrape_osnepal,
            scrape_arthasarokar,
            scrape_nepalsamaya,
        ]

        for scraper in scrapers:
            try:
                scraper()
                self.stdout.write(self.style.SUCCESS(f"{scraper.__name__} done"))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"{scraper.__name__} error: {e}"))

        self.stdout.write(self.style.SUCCESS("All scraping completed"))