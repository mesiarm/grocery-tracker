from urllib.error import URLError
from urllib.request import Request, urlopen

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from catalog.importers.kaufland import SOURCE_URL, parse_overview
from catalog.models import Category, Product, Store, StoreProduct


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

        with transaction.atomic():
            store, _ = Store.objects.get_or_create(
                name='Kaufland', defaults={'website': 'https://predajne.kaufland.sk/'}
            )
            category, _ = Category.objects.get_or_create(name='Leták Kaufland')
            for offer in offers:
                product, _ = Product.objects.get_or_create(name=offer.name, category=category)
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
                        'valid_from': offer.valid_from,
                        'valid_until': offer.valid_until,
                    },
                )

        self.stdout.write(self.style.SUCCESS(
            f'Kaufland: načítaných {len(offers)} dnes platných ponúk; '
            f'preskočených {skipped} položiek dostupných '
            'len s kartou alebo bez názvu.'
        ))
