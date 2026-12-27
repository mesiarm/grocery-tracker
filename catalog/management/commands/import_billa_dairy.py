from dataclasses import replace
from datetime import timedelta
from time import sleep
from urllib.error import URLError
from urllib.request import Request, urlopen

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from catalog.importers.billa import SOURCE_URL, parse_products
from catalog.importers.save import save_offers
from catalog.models import StoreProduct


DAIRY_CATEGORIES = [
    'milk-2434', 'milk-based-drinks-2435', 'yogurt-2436', 'dessert-2437',
    'smotana-und-tvaroh-2438', 'butter-margarine-und-cream-2439', 'cheese-spreads-2531',
    'processed-cheese-2529', 'hard-cheese-2527', 'soft-cheese-molded-2528', 'fresh-cheese-2566',
]
# Bežná cena nemá koniec platnosti; po týždni bez importu ju prestaneme ukazovať.
VALID_DAYS = 7


class Command(BaseCommand):
    help = 'Načíta bežné ceny mliečnych výrobkov zo sortimentu BILLA.'

    def handle(self, *args, **options):
        today = timezone.localdate()
        offers = {}
        for slug in DAIRY_CATEGORIES:
            request = Request(f'{SOURCE_URL}produkty/{slug}?page=13', headers={
                'User-Agent': 'GroceryTracker/0.1 (+https://github.com/mesiarm/grocery-tracker)',
            })
            try:
                with urlopen(request, timeout=30) as response:
                    found, _ = parse_products(response.read())
            except (URLError, ValueError) as exc:
                self.stderr.write(f'{slug}: {exc}')
                continue
            offers.update({offer.name: offer for offer in found})
            sleep(1)
        if not offers:
            raise CommandError('Zo sortimentu BILLA sa nepodarilo načítať nič.')

        # Rovnaká cena z letáku už v databáze je aj so skutočnou platnosťou.
        # Vlastné záznamy (platnosť presne VALID_DAYS) musíme predlžovať.
        current = {
            (row.product.name, row.price)
            for row in StoreProduct.objects.filter(
                store__name='BILLA', valid_until__gte=today,
            ).select_related('product')
            if row.valid_until - row.valid_from != timedelta(days=VALID_DAYS)
        }
        new = [
            replace(offer, valid_from=today, valid_until=today + timedelta(days=VALID_DAYS))
            for offer in offers.values() if (offer.name, offer.price) not in current
        ]
        save_offers('BILLA', SOURCE_URL, new)
        self.stdout.write(self.style.SUCCESS(
            f'BILLA sortiment: {len(offers)} mliečnych výrobkov, uložených {len(new)}.'
        ))
