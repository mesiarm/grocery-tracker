from time import sleep
from urllib.error import URLError
from urllib.request import Request, urlopen

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from catalog.importers.akcneletaky import PAGES, SOURCE_URL, STORES, parse_page
from catalog.importers.save import save_offers


class Command(BaseCommand):
    help = 'Načíta letákové ceny Tesco a Lidl podľa druhu tovaru z akcneletaky.sk.'

    def handle(self, *args, **options):
        found = {store: {} for store in STORES}
        for slug in PAGES:
            request = Request(f'{SOURCE_URL}{slug}/', headers={
                'User-Agent': 'GroceryTracker/0.1 (+https://github.com/mesiarm/grocery-tracker)',
            })
            try:
                with urlopen(request, timeout=30) as response:
                    best = parse_page(response.read(), slug, timezone.localdate())
            except (URLError, ValueError) as exc:
                self.stderr.write(f'{slug}: {exc}')
                continue
            finally:
                sleep(3)
            for store, offer in best.items():
                # Dve stránky môžu patriť k jednému druhu (mlieko); ostáva lacnejšia.
                current = found[store].get(offer.name)
                if current is None or offer.price < current.price:
                    found[store][offer.name] = offer

        if not any(found.values()):
            raise CommandError('Z akcneletaky.sk sa nepodarilo načítať žiadne ceny.')
        for store, offers in found.items():
            save_offers(store, STORES[store], offers.values())
            self.stdout.write(self.style.SUCCESS(f'{store}: {len(offers)} druhov z letáku.'))
