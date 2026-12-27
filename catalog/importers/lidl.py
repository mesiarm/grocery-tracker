import html as html_lib
import json
from datetime import date, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from catalog import categories
from catalog.importers.billa import FlyerOffer


SOURCE_URL = 'https://www.lidl.sk/'
# Lidl zverejňuje na webe len vybrané ponuky potravín, nie celý leták.
PAGES = [
    'c/store/ponuka-od-pondelka/a10102641',
    'h/ovocie-a-zelenina/h10071012',
    'h/maso-a-hydina/h10095752',
    'h/ryby-a-morske-plody/h10071050',
    'h/syry-mliecne-vyrobky-a-vajcia/h10095761',
    'h/mrazene-potraviny-mrazene-potraviny/h10071049',
    'h/sladkosti-a-slane-snacky/h10096205',
    'h/napoje/h10071022',
    'h/vino-pivo-a-liehoviny/h10096268',
]


def local_date(timestamp):
    moment = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
    return moment.astimezone(ZoneInfo('Europe/Bratislava')).date()


def category_for(path, name):
    if 'Ovocie a zelenina' in path:
        return categories.PRODUCE
    if 'Mäso' in path or 'Ryby' in path:
        return categories.MEAT
    return categories.guess(name)


def parse_page(page, today: date):
    """Vráti dnes platné potraviny zo stránky; ceny s Lidl Plus neberie."""
    offers = []
    for tile in BeautifulSoup(page, 'html.parser').select('[data-grid-data]'):
        data = json.loads(html_lib.unescape(tile['data-grid-data']))
        for item in data if isinstance(data, list) else [data]:
            price = item.get('regionsPrices', {}).get('1', {}).get('currentPrice', {})
            if item.get('category') != 'Food' or not price.get('price') or not price.get('startDate'):
                continue
            valid_from = local_date(price['startDate'])
            valid_until = local_date(price['endDateExclusive']) - timedelta(days=1)
            if not valid_from <= today <= valid_until:
                continue
            name = ' '.join(item['fullTitle'].split())[:200]
            path = (item.get('keyfacts') or {}).get('wonCategoryPrimary', '')
            offers.append(FlyerOffer(
                name=name,
                package_size=price.get('packaging', {}).get('text', '')[:100],
                price=Decimal(str(price['price'])),
                source_url=SOURCE_URL.rstrip('/') + item['canonicalUrl'],
                is_promotion=bool(price.get('discount', {}).get('showDiscount')),
                category=category_for(path, name),
                image_url=item.get('image', ''),
                valid_from=valid_from,
                valid_until=valid_until,
            ))
    return offers
