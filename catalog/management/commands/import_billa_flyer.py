from urllib.error import URLError
from urllib.request import Request, urlopen

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from catalog.importers.billa import SOURCE_URL, parse_homepage
from catalog.models import Category, Product, Store, StoreProduct


class Command(BaseCommand):
    help = 'Načíta aktuálne akciové produkty z domovskej stránky BILLA.'

    def handle(self, *args, **options):
        request = Request(SOURCE_URL, headers={
            'User-Agent': 'GroceryTracker/0.1 (+https://github.com/mesiarm/grocery-tracker)',
        })
        try:
            with urlopen(request, timeout=15) as response:
                valid_from, valid_until, offers = parse_homepage(response.read())
        except (URLError, ValueError) as exc:
            raise CommandError(f'Import BILLA sa nepodaril: {exc}') from exc

        today = timezone.localdate()
        if not valid_from <= today <= valid_until:
            raise CommandError(
                f'Leták BILLA platí {valid_from} až {valid_until}, dnes je {today}. '
                'Import neaktuálneho letáku bol zastavený.'
            )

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
                        'price_type': StoreProduct.PriceType.PROMOTION,
                        'package_size': offer.package_size,
                        'source_url': offer.source_url,
                        'valid_from': valid_from,
                        'valid_until': valid_until,
                    },
                )

        self.stdout.write(self.style.SUCCESS(
            f'BILLA: načítaných {len(offers)} ponúk platných od {valid_from} do {valid_until}.'
        ))
