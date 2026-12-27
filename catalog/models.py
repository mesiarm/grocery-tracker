from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class Product(models.Model):
    name = models.CharField(max_length=200)
    image_url = models.URLField(max_length=500, blank=True)
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='products',
    )

    def __str__(self):
        return self.name


class Store(models.Model):
    name = models.CharField(max_length=100, unique=True)
    website = models.URLField(blank=True)

    def __str__(self):
        return self.name


class StoreProduct(models.Model):
    class PriceType(models.TextChoices):
        REGULAR = 'regular', 'Bežná cena'
        PROMOTION = 'promotion', 'Akciová cena'
        CLUB = 'club', 'Klubová cena'

    store = models.ForeignKey(Store, on_delete=models.PROTECT)
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    price = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    price_type = models.CharField(max_length=10, choices=PriceType.choices, default=PriceType.REGULAR)
    package_size = models.CharField(max_length=100, blank=True)
    source_url = models.URLField(max_length=500, blank=True)
    valid_from = models.DateField(null=True, blank=True)
    valid_until = models.DateField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('store', 'product'),
                name='unique_store_product',
            ),
        ]

    def __str__(self):
        return f'{self.product} – {self.store}'
