from urllib.error import URLError
from urllib.request import Request, urlopen

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from catalog.importers.billa import LEAFLET_URL, SOURCE_URL, parse_leaflet, parse_products
from catalog.models import Category, Product, Store, StoreProduct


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

        with transaction.atomic():
            store, _ = Store.objects.get_or_create(
                name='BILLA', defaults={'website': SOURCE_URL}
            )
            category, _ = Category.objects.get_or_create(name='Leták BILLA')
            for offer in offers:
                product, _ = Product.objects.get_or_create(
                    name=offer.name, category=category
                )
                StoreProduct.objects.update_or_create(
                    store=store,
                    product=product,
                    defaults={
                        'price': offer.price,
                        'price_type': (
                            StoreProduct.PriceType.PROMOTION if offer.is_promotion
                            else StoreProduct.PriceType.REGULAR
                        ),
                        'package_size': offer.package_size,
                        'source_url': offer.source_url,
                        'valid_from': valid_from,
                        'valid_until': valid_until,
                    },
                )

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
