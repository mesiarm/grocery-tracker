import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from urllib.parse import urljoin

from bs4 import BeautifulSoup


SOURCE_URL = 'https://www.billa.sk/'
VALIDITY_PATTERN = re.compile(
    r'(\d{1,2})\.\s*(\d{1,2})\.\s*[-–]\s*'
    r'(\d{1,2})\.\s*(\d{1,2})\.\s*(\d{4})'
)
PRICE_PATTERN = re.compile(r'(\d[\d\s\u00a0]*,\d{2})\s*€')


@dataclass(frozen=True)
class FlyerOffer:
    name: str
    package_size: str
    price: Decimal
    source_url: str


def parse_homepage(html):
    soup = BeautifulSoup(html, 'html.parser')
    heading = soup.find(
        lambda tag: tag.name == 'h2' and 'Výber z aktuálneho letáku' in tag.get_text(' ', strip=True)
    )
    if heading is None:
        raise ValueError('Na stránke BILLA chýba sekcia aktuálneho letáku.')

    heading_row = heading.find_parent(class_='ws-row')
    validity_element = heading_row.select_one('[data-test="cms-text"]') if heading_row else None
    validity_text = validity_element.get_text(' ', strip=True) if validity_element else ''
    match = VALIDITY_PATTERN.search(validity_text)
    if match is None:
        raise ValueError('Nepodarilo sa prečítať platnosť aktuálneho letáku BILLA.')

    start_day, start_month, end_day, end_month, end_year = map(int, match.groups())
    start_year = end_year - 1 if start_month > end_month else end_year
    valid_from = date(start_year, start_month, start_day)
    valid_until = date(end_year, end_month, end_day)

    section = heading.find_next('section', class_='ecom-ws-product-promotion')
    if section is None:
        raise ValueError('Na stránke BILLA chýbajú produkty aktuálneho letáku.')

    offers = []
    for tile in section.select('[data-test="product-tile"]'):
        title = tile.select_one('[data-test="product-title"]')
        package = tile.select_one('[data-test="product-information-piece-description"]')
        price_element = tile.select_one(
            '[data-test="product-price-type-value"] .ecom-ws-product-price-value__main'
        )
        link = tile.select_one('[data-test="product-tile-link"]')
        if not title or not price_element or not link or not link.get('href'):
            raise ValueError('Jedna z položiek letáku BILLA nemá názov, cenu alebo odkaz.')

        price_match = PRICE_PATTERN.search(price_element.get_text(' ', strip=True))
        if price_match is None:
            raise ValueError('Jedna z položiek letáku BILLA má neznámy formát ceny.')
        price = Decimal(price_match.group(1).replace(' ', '').replace('\u00a0', '').replace(',', '.'))
        if price <= 0:
            raise ValueError('Jedna z položiek letáku BILLA má neplatnú cenu.')

        offers.append(FlyerOffer(
            name=title.get_text(' ', strip=True),
            package_size=package.get_text(' ', strip=True) if package else '',
            price=price,
            source_url=urljoin(SOURCE_URL, link['href']),
        ))

    if not offers:
        raise ValueError('Aktuálny leták BILLA neobsahuje žiadne produkty.')
    return valid_from, valid_until, offers
