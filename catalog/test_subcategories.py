from django.test import SimpleTestCase

from catalog import categories
from catalog.subcategories import subcategory


class SubcategoryTest(SimpleTestCase):
    def test_meat_types(self):
        cases = {
            'Bravčové karé': 'Bravčové',
            'Kuracie stehná': 'Hydina',
            'Hovädzie mäso': 'Hovädzie a teľacie',
            'Mleté mäso': 'Mleté a na guláš',
            'ÚD.BR.KRKOVIČKA CA.9,6KG': 'Údené mäso',
            'Losos': 'Ryby',
            'Salámy': 'Salámy, klobásy a párky',
        }
        for name, expected in cases.items():
            self.assertEqual(subcategory(categories.MEAT, None, name), expected, name)

    def test_category_without_rules(self):
        self.assertIsNone(subcategory(categories.FROZEN, None, 'Pizza'))
