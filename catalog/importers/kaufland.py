import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from urllib.parse import quote

from bs4 import BeautifulSoup


SOURCE_URL = 'https://predajne.kaufland.sk/aktualna-ponuka/prehlad.html?kloffer-week=current'
HEADING_PATTERN = re.compile(
    r'Ponuka OD DO\s+(\d{1,2})\.(\d{1,2})\.(\d{4})\s*[-–]\s*'
    r'(\d{1,2})\.(\d{1,2})\.(\d{4})'
)


@dataclass(frozen=True)
class FlyerOffer:
    name: str
    package_size: str
    price: Decimal
    source_url: str


def parse_overview(html, today):
    soup = BeautifulSoup(html, 'html.parser')
    selected = None
    for heading in soup.select('.k-product-section__headline'):
        match = HEADING_PATTERN.search(heading.get_text(' ', strip=True))
        if match is None:
            continue
        start_day, start_month, start_year, end_day, end_month, end_year = map(int, match.groups())
        valid_from = date(start_year, start_month, start_day)
        valid_until = date(end_year, end_month, end_day)
        if valid_from <= today <= valid_until:
            selected = (heading, valid_from, valid_until)
            break
    if selected is None:
        raise ValueError('Na stránke Kauflandu chýba aktuálna sekcia „Ponuka OD DO“.')

    heading, valid_from, valid_until = selected
    section = heading.find_parent(class_='k-product-section')
    if section is None:
        raise ValueError('Nepodarilo sa nájsť produkty sekcie Kauflandu.')
    category_id = section.get('id', '').removeprefix('cat_')
    source_url = SOURCE_URL + ('&kloffer-category=' + quote(category_id) if category_id else '')

    offers = []
    skipped = 0
    for tile in section.select('a.k-product-tile'):
        def value(selector):
            element = tile.select_one(selector)
            return element.get_text(' ', strip=True) if element else ''

        title = value('.k-product-tile__title')
        subtitle = value('.k-product-tile__subtitle')
        package_size = value('.k-product-tile__unit-price')
        price_text = value('.k-product-tile__pricetags-normal .k-price-tag__price')
        conditions = value('.k-product-tile__eye-catchers') + ' ' + value('.k-product-tile__promo')
        if not title or not price_text or 'Kúp ' in conditions or 'nad 20' in conditions:
            skipped += 1
            continue
        try:
            price = Decimal(price_text.replace(' ', '').replace(',', '.'))
        except InvalidOperation as exc:
            raise ValueError(f'Neznámy formát ceny Kauflandu: {price_text}') from exc
        if price <= 0:
            raise ValueError(f'Neplatná cena Kauflandu: {price_text}')

        name = ' '.join(part for part in (title, subtitle) if part)
        if package_size and package_size.casefold() not in name.casefold():
            name += f' ({package_size})'
        if len(name) > 200 or len(package_size) > 100:
            raise ValueError(f'Príliš dlhý názov alebo balenie produktu: {name}')
        offers.append(FlyerOffer(name, package_size, price, source_url))

    if not offers:
        raise ValueError('Aktuálna sekcia Kauflandu neobsahuje použiteľné produkty.')
    return valid_from, valid_until, offers, skipped
