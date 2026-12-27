import json
from datetime import date
from decimal import Decimal
from html import escape

from django.test import SimpleTestCase

from catalog.grouping import product_type
from catalog.importers import akcneletaky, billa, kaufland, lidl


def billa_tile(name, price_html):
    return f'''
    <div data-test="product-tile">
      <a data-test="product-tile-link" href="/produkt/{name}"></a>
      <h3 data-test="product-title">{name}</h3>
      <ul data-test="product-information-piece-description"><li>1 l</li></ul>
      <div data-test="product-price">{price_html}</div>
    </div>'''


def billa_price(value):
    return f'<span class="ecom-ws-product-price-value__main">{value}</span>'


class BillaImporterTest(SimpleTestCase):
    def test_reads_validity_and_week(self):
        html = ('<p>Akciová ponuka platí od 30. 12. do 5. 1. 2027</p>'
                '<a href="x.pdf?name=BILLA_letak_W01_2027.pdf">Stiahnuť</a>')

        valid_from, valid_until, url = billa.parse_leaflet(html)

        self.assertEqual((valid_from, valid_until), (date(2026, 12, 30), date(2027, 1, 5)))
        self.assertIn('/produkty/kw-012027?', url)

    def test_skips_club_and_multibuy_prices(self):
        html = (
            billa_tile('mlieko', billa_price('0,89 €') + '<s>1,09 €</s>')
            + billa_tile('klub', 's BILLA Bonus' + billa_price('0,69 €'))
            + billa_tile('multi', 'od 2 ks' + billa_price('1,59 €'))
        )

        offers, skipped = billa.parse_products(html)

        self.assertEqual([offer.name for offer in offers], ['mlieko'])
        self.assertEqual(offers[0].price, Decimal('0.89'))
        self.assertTrue(offers[0].is_promotion)
        self.assertEqual(skipped, 2)


class KauflandImporterTest(SimpleTestCase):
    def test_reads_food_offers_available_without_card(self):
        dates = {'dateFrom': '2026-12-25', 'dateTo': '2026-12-31'}
        milk = {'offerId': '1', 'klNr': '00033', 'title': 'Mlieko', 'unit': '1 l', 'formattedPrice': '0,89', **dates}
        club = {'offerId': '2', 'title': 'Klub', 'loyaltyFormattedPrice': '0,50', **dates}
        data = {'component': 'OfferTemplate', 'props': {'offerData': {'cycles': [{'categories': [
            {'name': '03_Čerstvé', 'offers': [milk, club]},
            {'name': '11_Dom', 'offers': [{**milk, 'offerId': '3'}]},
        ]}]}}}
        html = '<script>x = ' + json.dumps(data, separators=(',', ':')) + '</script>'

        offers, skipped = kaufland.parse_overview(html, date(2026, 12, 27))

        self.assertEqual([offer.name for offer in offers], ['Mlieko (1 l)'])
        self.assertEqual(offers[0].price, Decimal('0.89'))
        self.assertEqual(offers[0].category, 'Mliečne výrobky a vajcia')
        self.assertIn('kloffer-articleID=00033', offers[0].source_url)
        self.assertEqual(skipped, 1)


class LidlImporterTest(SimpleTestCase):
    def test_reads_current_food_price_without_lidl_plus(self):
        def item(title, category, start, end):
            price = {'price': 0.99, 'startDate': start, 'endDateExclusive': end,
                     'packaging': {'text': 'cena za 1 kg'}}
            return {'fullTitle': title, 'category': category, 'canonicalUrl': '/p/x/p1',
                    'regionsPrices': {'1': {'currentPrice': price,
                                            'currentLidlPlusPrice': {'price': {'price': 0.5}}}}}

        now = ('2026-12-20T23:00Z', '2026-12-27T23:00Z')
        later = ('2026-12-27T23:00Z', '2027-01-03T23:00Z')
        data = [item('Mandarínky', 'Food', *now), item('Neskôr', 'Food', *later),
                item('Vŕtačka', 'Category Manager', *now)]
        page = f'<div data-grid-data="{escape(json.dumps(data))}"></div>'

        offers = lidl.parse_page(page, date(2026, 12, 27))

        self.assertEqual([offer.name for offer in offers], ['Mandarínky'])
        self.assertEqual(offers[0].price, Decimal('0.99'))
        self.assertEqual(offers[0].valid_until, date(2026, 12, 27))


class AkcneLetakyImporterTest(SimpleTestCase):
    def test_takes_cheapest_current_unconditional_price(self):
        def row(store, validity, price, condition=''):
            return f'<tr><td>{store}</td><td>{validity}</td><td>{price}</td><td>{condition}</td></tr>'

        current = '27. 12. – 3. 1. 2027'
        html = '<table class="ak-tabulka"><tbody>' + ''.join([
            row('Tesco', current, '8,95 €/kg'),
            row('Tesco', current, '6,76 €/kg'),
            row('Tesco', current, '4,95 €/kg', 's kartou Clubcard'),
            row('Tesco', '14. 9. – 20. 9. 2026', '1,00 €/kg'),
            row('Billa', current, '2,00 €/kg'),
        ]) + '</tbody></table>'

        best = akcneletaky.parse_page(html, 'maslo', date(2026, 12, 28))

        self.assertEqual(list(best), ['Tesco'])
        self.assertEqual(best['Tesco'].price, Decimal('6.76'))
        self.assertEqual(best['Tesco'].valid_from, date(2026, 12, 27))
        self.assertEqual(product_type(best['Tesco'].name), 'Maslo')
