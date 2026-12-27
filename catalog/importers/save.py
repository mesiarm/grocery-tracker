from django.db import transaction

from catalog.models import Category, Product, Store, StoreProduct


@transaction.atomic
def save_offers(store_name, website, offers):
    """Uloží ponuky jedného obchodu; opakovaný import záznamy aktualizuje."""
    store, _ = Store.objects.get_or_create(name=store_name, defaults={'website': website})
    for offer in offers:
        category, _ = Category.objects.get_or_create(name=offer.category)
        product = Product.objects.filter(name=offer.name, storeproduct__store=store).first()
        if product is None:
            product = Product.objects.create(name=offer.name, category=category)
        product.category = category
        product.image_url = offer.image_url
        product.save(update_fields=['category', 'image_url'])
        StoreProduct.objects.update_or_create(
            store=store,
            product=product,
            defaults={
                'price': offer.price,
                'price_type': (
                    StoreProduct.PriceType.PROMOTION if offer.is_promotion
                    else StoreProduct.PriceType.REGULAR
                ),
                'package_size': offer.package_size,
                'source_url': offer.source_url,
                'valid_from': offer.valid_from,
                'valid_until': offer.valid_until,
            },
        )
