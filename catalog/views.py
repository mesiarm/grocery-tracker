from django.db.models import Prefetch, Q
from django.db.models.functions import Lower
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from . import categories
from .models import Category, Product, Store, StoreProduct


def store_list(request):
    stores = Store.objects.order_by('name')
    return render(request, 'catalog/store_list.html', {'stores': stores, 'active_page': 'stores'})


def products_with_offers():
    today = timezone.localdate()
    offers = Prefetch(
        'storeproduct_set',
        queryset=StoreProduct.objects.filter(
            Q(valid_from__isnull=True) | Q(valid_from__lte=today),
            Q(valid_until__isnull=True) | Q(valid_until__gte=today),
        ).select_related('store').order_by('price', 'store__name'),
        to_attr='offers',
    )
    return Product.objects.select_related('category').prefetch_related(offers)


def product_list(request):
    query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '')

    products = products_with_offers().order_by(Lower('name'))
    if query:
        products = products.filter(name__icontains=query)
    # Produkty bez platnej ponuky nemá zmysel porovnávať.
    by_category = {}
    for product in products:
        if product.offers:
            by_category.setdefault(product.category, []).append(product)

    def position(category):
        if category.name in categories.ORDER:
            return categories.ORDER.index(category.name), category.name
        return len(categories.ORDER), category.name

    groups = [
        {'category': category, 'products': by_category[category]}
        for category in sorted(by_category, key=position)
    ]
    selected_category = None
    if category_id.isdigit():
        selected_category = Category.objects.filter(pk=int(category_id)).first()
    shown = [g for g in groups if not selected_category or g['category'] == selected_category]

    return render(request, 'catalog/product_list.html', {
        'active_page': 'products',
        'groups': groups,
        'shown_groups': shown,
        'total': sum(len(g['products']) for g in shown),
        'selected_category': selected_category,
        'query': query,
    })


def product_detail(request, product_id):
    product = get_object_or_404(products_with_offers(), pk=product_id)
    return render(request, 'catalog/product_detail.html', {
        'product': product,
        'active_page': 'products',
    })
