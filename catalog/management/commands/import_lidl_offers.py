from urllib.error import URLError
from urllib.request import Request, urlopen

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from catalog.importers.lidl import PAGES, SOURCE_URL, parse_page
from catalog.importers.save import save_offers


class Command(BaseCommand):
    help = 'Načíta dnes platné ponuky potravín z webu Lidl.'

    def handle(self, *args, **options):
        offers = {}
        try:
            for page in PAGES:
                request = Request(SOURCE_URL + page, headers={
                    'User-Agent': 'GroceryTracker/0.1 (+https://github.com/mesiarm/grocery-tracker)',
                })
                with urlopen(request, timeout=30) as response:
                    for offer in parse_page(response.read(), timezone.localdate()):
                        offers[offer.name] = offer
        except (URLError, ValueError, KeyError) as exc:
            raise CommandError(f'Import Lidl sa nepodaril: {exc}') from exc
        if not offers:
            raise CommandError('Lidl teraz na webe neponúka žiadne použiteľné potraviny.')

        save_offers('Lidl', SOURCE_URL, offers.values())
        self.stdout.write(self.style.SUCCESS(f'Lidl: načítaných {len(offers)} ponúk.'))
