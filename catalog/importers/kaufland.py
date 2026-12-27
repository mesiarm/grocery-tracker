import json
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from urllib.parse import quote

from catalog import categories


SOURCE_URL = 'https://predajne.kaufland.sk/aktualna-ponuka/prehlad.html?kloffer-week=current'
# Stránka nesie všetky ponuky ako JSON vložený do skriptu.
DATA_MARKER = '{"component":"OfferTemplate"'


@dataclass(frozen=True)
class FlyerOffer:
    name: str
    package_size: str
    price: Decimal
    source_url: str
    is_promotion: bool
    valid_from: date
    valid_until: date
    category: str
    image_url: str


def parse_overview(html, today):
    """Vráti dnes platné ponuky potravín a drogérie a počet preskočených."""
    if isinstance(html, bytes):
        html = html.decode('utf-8')
    start = html.find(DATA_MARKER)
    if start == -1:
        raise ValueError('Na stránke Kauflandu chýbajú dáta ponúk.')
    data, _ = json.JSONDecoder().raw_decode(html, start)

    offers = {}
    skipped = 0
    for cycle in data['props']['offerData']['cycles']:
        for category in cycle['categories']:
            # Potraviny a drogéria majú kategórie 01 až 09.
            if not category['name'].startswith('0'):
                continue
            source_url = SOURCE_URL + '&kloffer-category=' + quote(category['name'])
            for item in category['offers']:
                valid_from = date.fromisoformat(item['dateFrom'])
                valid_until = date.fromisoformat(item['dateTo'])
                if not valid_from <= today <= valid_until:
                    continue
                title = ' '.join(item.get('title', '').split())
                # Bez "price" je ponuka len s Kaufland Card XTRA.
                if not title or not item.get('formattedPrice'):
                    skipped += 1
                    continue

                subtitle = ' '.join(item.get('subtitle', '').split())
                package_size = ' '.join(item.get('unit', '').split())[:100]
                name = ' '.join(part for part in (title, subtitle) if part)
                if package_size and package_size.casefold() not in name.casefold():
                    name += f' ({package_size})'
                offers[item['offerId']] = FlyerOffer(
                    name=name[:200],
                    package_size=package_size,
                    price=Decimal(item['formattedPrice'].replace(' ', '').replace(',', '.')),
                    # S číslom artikla Kaufland otvorí priamo detail ponuky.
                    source_url=source_url + (
                        f'&kloffer-articleID={quote(item["klNr"])}' if item.get('klNr') else ''
                    ),
                    is_promotion=bool(item.get('formattedOldPrice')),
                    valid_from=valid_from,
                    valid_until=valid_until,
                    category=categories.from_kaufland(category['name'], name),
                    image_url=item.get('listImage', ''),
                )

    if not offers:
        raise ValueError('Kaufland teraz neponúka žiadne použiteľné produkty.')
    return list(offers.values()), skipped
