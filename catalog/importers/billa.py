import json
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from catalog import categories


SOURCE_URL = 'https://www.billa.sk/'
LEAFLET_URL = SOURCE_URL + 'letaky-a-akcie/letaky'
# Stránky sa sčítavajú: ?page=13 vráti prvých 390 produktov. Pri vyšších číslach
# BILLA prestáva produkty posielať v HTML.
PRODUCT_PAGES = 13
VALIDITY_PATTERN = re.compile(
    r'platí od\s+(\d{1,2})\.\s*(\d{1,2})\.\s+do\s+(\d{1,2})\.\s*(\d{1,2})\.\s*(\d{4})'
)
WEEK_PATTERN = re.compile(r'BILLA_letak_W(\d{2})_(\d{4})')
PRICE_PATTERN = re.compile(r'(\d[\d\s\u00a0]*,\d{2})\s*€')
MULTIBUY_PATTERN = re.compile(r'\bod\s+\d+\s*ks\b', re.IGNORECASE)


@dataclass(frozen=True)
class FlyerOffer:
    name: str
    package_size: str
    price: Decimal
    source_url: str
    is_promotion: bool
    category: str
    image_url: str
    valid_from: date | None = None
    valid_until: date | None = None


def parse_leaflet(html):
    """Vráti platnosť aktuálneho letáku a adresu jeho produktov."""
    soup = BeautifulSoup(html, 'html.parser')
    validity = VALIDITY_PATTERN.search(' '.join(soup.get_text(' ').split()))
    week = WEEK_PATTERN.search(str(soup))
    if validity is None or week is None:
        raise ValueError('Nepodarilo sa prečítať platnosť alebo číslo letáku BILLA.')

    start_day, start_month, end_day, end_month, end_year = map(int, validity.groups())
    start_year = end_year - 1 if start_month > end_month else end_year
    products_url = f'{SOURCE_URL}produkty/kw-{week[1]}{week[2]}?page={PRODUCT_PAGES}'
    return date(start_year, start_month, start_day), date(end_year, end_month, end_day), products_url


def product_details(soup):
    """Obrázok a kľúč kategórie z dát vložených v stránke, podľa slugu produktu."""
    script = soup.find('script', id='__NUXT_DATA__')
    if script is None:
        return {}
    # Nuxt ukladá hodnoty do jedného zoznamu a objekty na ne odkazujú indexom.
    data = json.loads(script.string)

    def value(index):
        item = data[index]
        if isinstance(item, list) and len(item) == 2 and isinstance(item[0], str):
            return value(item[1])
        return item

    details = {}
    for item in data:
        if not isinstance(item, dict) or not {'slug', 'images', 'parentCategories'} <= item.keys():
            continue
        images = [value(index) for index in value(item['images'])]
        keys = []
        for path in value(item['parentCategories']):
            top = value(value(path)[0])
            key = value(top['key'])
            if key.isdigit() and not value(top['slug']).startswith(('leaflet', 'kw-')):
                keys.append(key)
        details[value(item['slug'])] = (images[0] if images else '', keys[0] if keys else '')
    return details


def parse_products(html):
    """Vráti ponuky dostupné bez karty a počet preskočených."""
    soup = BeautifulSoup(html, 'html.parser')
    details = product_details(soup)
    offers = []
    skipped = 0
    for tile in soup.select('[data-test="product-tile"]'):
        title = tile.select_one('[data-test="product-title"]')
        package = tile.select_one('[data-test="product-information-piece-description"]')
        price_box = tile.select_one('[data-test="product-price"]')
        link = tile.select_one('[data-test="product-tile-link"]')
        price_element = price_box.select_one('.ecom-ws-product-price-value__main') if price_box else None
        if not title or not price_element or not link or not link.get('href'):
            skipped += 1
            continue

        conditions = price_box.get_text(' ', strip=True)
        club_only = 'BILLA Bonus' in conditions and 'Bežná cena' not in conditions
        price_match = PRICE_PATTERN.search(price_element.get_text(' ', strip=True))
        if club_only or MULTIBUY_PATTERN.search(conditions) or price_match is None:
            skipped += 1
            continue

        name = title.get_text(' ', strip=True)[:200]
        image_url, category_key = details.get(tile.get('data-product-slug'), ('', ''))
        offers.append(FlyerOffer(
            name=name,
            category=categories.from_billa(category_key, name),
            image_url=image_url,
            package_size=package.get_text(' ', strip=True)[:100] if package else '',
            price=Decimal(re.sub(r'\s', '', price_match[1]).replace(',', '.')),
            source_url=urljoin(SOURCE_URL, link['href']),
            is_promotion=price_box.find('s') is not None,
        ))

    if not offers:
        raise ValueError('Stránka letáku BILLA neobsahuje žiadne použiteľné produkty.')
    return offers, skipped
