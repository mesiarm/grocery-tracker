"""Akciové ceny z letákov podľa druhu tovaru z akcneletaky.sk.

Stránka neuvádza názov výrobku ani balenie, len obchod, platnosť a cenu za
jednotku. Berieme iba ceny bez podmienky (karta, kúpa viacerých kusov).
"""
import re
from datetime import date
from decimal import Decimal

from bs4 import BeautifulSoup

from catalog import categories
from catalog.grouping import LEAFLET_MARKER
from catalog.importers.billa import FlyerOffer


SOURCE_URL = 'https://www.akcneletaky.sk/akcie/'
STORES = {'Tesco': 'https://www.tesco.sk/', 'Lidl': 'https://www.lidl.sk/'}

# adresa na akcneletaky.sk: (druh z catalog.grouping, kategória)
PAGES = {
    'trvanlive-mlieko': ('Mlieko', categories.DAIRY),
    'cerstve-mlieko': ('Mlieko', categories.DAIRY),
    'maslo': ('Maslo', categories.DAIRY),
    'jogurt': ('Jogurty', categories.DAIRY),
    'eidam': ('Tvrdé a polotvrdé syry', categories.DAIRY),
    'mozzarella': ('Mozzarella', categories.DAIRY),
    'smotana': ('Smotana', categories.DAIRY),
    'tvaroh': ('Tvaroh a tvarohové dezerty', categories.DAIRY),
    'bravcove-kare': ('Bravčové karé', categories.MEAT),
    'bravcove-stehno': ('Bravčové stehno a rezne', categories.MEAT),
    'kuracie-prsia': ('Kuracie prsia a rezne', categories.MEAT),
    'kuracie-stehna': ('Kuracie stehná', categories.MEAT),
    'mlete-maso': ('Mleté mäso', categories.MEAT),
    'sunka': ('Šunka', categories.MEAT),
    'salama': ('Salámy', categories.MEAT),
    'klobasa': ('Klobásy', categories.MEAT),
    'parky': ('Párky', categories.MEAT),
    'slanina': ('Slanina a bok', categories.MEAT),
    'losos': ('Losos', categories.MEAT),
    'chlieb': ('Chlieb', categories.BAKERY),
    'ryza': ('Ryža', categories.PANTRY),
    'cukor': ('Cukor', categories.PANTRY),
    'olej': ('Rastlinný olej', categories.PANTRY),
    'cokolada': ('Čokolády', categories.SNACKS),
    'zrnkova-kava': ('Zrnková káva', categories.COFFEE),
    'mleta-kava': ('Mletá káva', categories.COFFEE),
    'instantna-kava': ('Instantná káva', categories.COFFEE),
    'voda': ('Minerálne vody', categories.DRINKS),
    'pivo': ('Pivo', categories.ALCOHOL),
    'vino': ('Víno', categories.ALCOHOL),
    'vodka': ('Vodka', categories.ALCOHOL),
    'whisky': ('Whisky', categories.ALCOHOL),
    'banany': ('Banány', categories.PRODUCE),
    'jablka': ('Jablká', categories.PRODUCE),
    'mandarinky': ('Mandarínky', categories.PRODUCE),
    'pomarance': ('Pomaranče', categories.PRODUCE),
    'citrony': ('Citróny', categories.PRODUCE),
    'zemiaky': ('Zemiaky', categories.PRODUCE),
    'paradajky': ('Paradajky', categories.PRODUCE),
    'paprika': ('Paprika', categories.PRODUCE),
}

VALIDITY_PATTERN = re.compile(r'(\d+)\.\s*(\d+)\.\s*[–-]\s*(\d+)\.\s*(\d+)\.\s*(\d{4})')
PRICE_PATTERN = re.compile(r'([\d\s]+,\d+)\s*€/(kg|l|ks)$')


def parse_page(html, slug, today):
    """Vráti najlacnejšiu dnes platnú cenu bez podmienky pre Tesco a Lidl."""
    label, category = PAGES[slug]
    best = {}
    for row in BeautifulSoup(html, 'html.parser').select('table.ak-tabulka tbody tr'):
        cells = [cell.get_text(' ', strip=True) for cell in row.select('td')]
        if len(cells) != 4 or cells[0] not in STORES or cells[3]:
            continue
        validity = VALIDITY_PATTERN.search(cells[1])
        price = PRICE_PATTERN.search(cells[2])
        if validity is None or price is None:
            continue
        start_day, start_month, end_day, end_month, end_year = map(int, validity.groups())
        start_year = end_year - 1 if start_month > end_month else end_year
        valid_from = date(start_year, start_month, start_day)
        valid_until = date(end_year, end_month, end_day)
        if not valid_from <= today <= valid_until:
            continue
        store, unit = cells[0], price[2]
        offer = FlyerOffer(
            name=f'{label}{LEAFLET_MARKER}{unit}',
            package_size=f'cena za 1 {unit}',
            price=Decimal(re.sub(r'\s', '', price[1]).replace(',', '.')),
            source_url=f'{SOURCE_URL}{slug}/',
            is_promotion=True,
            category=category,
            image_url='',
            valid_from=valid_from,
            valid_until=valid_until,
        )
        if store not in best or offer.price < best[store].price:
            best[store] = offer
    return best
