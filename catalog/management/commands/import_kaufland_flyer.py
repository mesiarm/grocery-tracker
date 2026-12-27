from urllib.error import URLError
from urllib.request import Request, urlopen

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from catalog.importers.kaufland import SOURCE_URL, parse_overview
from catalog.importers.save import save_offers


class Command(BaseCommand):
    help = 'Načíta aktuálne akciové produkty Kauflandu bez potreby karty XTRA.'

    def handle(self, *args, **options):
        request = Request(SOURCE_URL, headers={
            'User-Agent': 'GroceryTracker/0.1 (+https://github.com/mesiarm/grocery-tracker)',
        })
        try:
            with urlopen(request, timeout=30) as response:
                offers, skipped = parse_overview(
                    response.read(), timezone.localdate()
                )
        except (URLError, ValueError) as exc:
            raise CommandError(f'Import Kauflandu sa nepodaril: {exc}') from exc

        save_offers('Kaufland', 'https://predajne.kaufland.sk/', offers)

        self.stdout.write(self.style.SUCCESS(
            f'Kaufland: načítaných {len(offers)} dnes platných ponúk; '
            f'preskočených {skipped} položiek dostupných '
            'len s kartou alebo bez názvu.'
        ))
