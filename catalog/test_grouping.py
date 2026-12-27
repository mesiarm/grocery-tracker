from decimal import Decimal
from types import SimpleNamespace

from django.test import SimpleTestCase

from catalog.grouping import group_products, product_type, unit_price


def product(pk, name, size):
    offer = SimpleNamespace(package_size=size, price=Decimal('1.00'))
    return SimpleNamespace(pk=pk, name=name, offers=[offer])


class UnitPriceTest(SimpleTestCase):
    def test_converts_to_kilogram_litre_and_piece(self):
        cases = [
            ('1.29', '375 g', '3.44', 'kg'),
            ('0.75', 'cena za 100 g', '7.50', 'kg'),
            ('5.49', '8 x 0,5 l', '1.37', 'l'),
            ('6.99', '500 g', '13.98', 'kg'),
            ('2.29', '105 - 109 g', '21.81', 'kg'),
            ('3.00', '20 ks', '0.15', 'ks'),
        ]
        for price, size, expected, unit in cases:
            with self.subTest(size=size):
                self.assertEqual(unit_price(Decimal(price), size), (Decimal(expected), unit))

    def test_half_counts_as_half_a_piece(self):
        price = unit_price(Decimal('1.29'), '1 ks', 'ANANÁS KRÁJANÝ POLOVICA')

        self.assertEqual(price, (Decimal('2.58'), 'ks'))

    def test_unknown_size_has_no_unit_price(self):
        self.assertEqual(unit_price(Decimal('1'), '1 zväzok'), (None, None))


class ProductTypeTest(SimpleTestCase):
    def test_same_type_for_different_brands(self):
        self.assertEqual(product_type('ZLATÝ BAŽANT 10% SVETLÉ PIVO 0,5L'), 'Pivo')
        self.assertEqual(product_type('Kelt Svetlé pivo (0,5 l)'), 'Pivo')
        self.assertEqual(product_type('SOS RYŽA KLASICKÁ 1KG'), 'Ryža')
        self.assertEqual(product_type('K-Classic Ryža (1 kg)'), 'Ryža')

    def test_similar_words_are_different_types(self):
        self.assertEqual(product_type('BRAVČOVÉ PLECE BEZ KOSTI'), 'Bravčové plece')
        self.assertEqual(product_type('Bravčové stehno bez kosti'), 'Bravčové stehno a rezne')
        self.assertEqual(product_type('Tekovský salámový syr'), 'Tvrdé a polotvrdé syry')

        self.assertEqual(product_type('NIVEA TELOVÉ MLIEKO 400ML'), 'Telové mlieka')
        self.assertEqual(product_type('Nugeta Nátierka (340 g)'), 'Orechové nátierky')

    def test_groups_by_type_and_unit(self):
        groups = group_products([
            product(1, 'Kelt Svetlé pivo', '0,5 l'),
            product(2, 'Leonsteiner Svetlé pivo', '1,5 l'),
            product(3, 'Niečo neznáme', '1 kg'),
        ])

        self.assertEqual(sorted(len(members) for _, members in groups), [1, 2])
