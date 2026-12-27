from dataclasses import replace
from urllib.error import URLError
from urllib.request import Request, urlopen

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from catalog.importers.billa import LEAFLET_URL, SOURCE_URL, parse_leaflet, parse_products
from catalog.importers.save import save_offers


class Command(BaseCommand):
    help = 'Načíta produkty z aktuálneho letáku BILLA.'

    def handle(self, *args, **options):
        try:
            valid_from, valid_until, products_url = parse_leaflet(self.download(LEAFLET_URL))
            today = timezone.localdate()
            if not valid_from <= today <= valid_until:
                raise CommandError(
                    f'Leták BILLA platí {valid_from} až {valid_until}, dnes je {today}. '
                    'Import neaktuálneho letáku bol zastavený.'
                )
            offers, skipped = parse_products(self.download(products_url))
        except (URLError, ValueError) as exc:
            raise CommandError(f'Import BILLA sa nepodaril: {exc}') from exc

        offers = [replace(o, valid_from=valid_from, valid_until=valid_until) for o in offers]
        save_offers('BILLA', SOURCE_URL, offers)

        self.stdout.write(self.style.SUCCESS(
            f'BILLA: načítaných {len(offers)} ponúk platných od '
            f'{valid_from} do {valid_until}; preskočených {skipped} klubových alebo '
            'podmienených položiek.'
        ))

    def download(self, url):
        request = Request(url, headers={
            'User-Agent': 'GroceryTracker/0.1 (+https://github.com/mesiarm/grocery-tracker)',
        })
        with urlopen(request, timeout=30) as response:
            return response.read()
