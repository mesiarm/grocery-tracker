from django.db.models import Prefetch, Q
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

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
    categories = Category.objects.order_by('name')
    selected_category = None
    if category_id.isdigit():
        selected_category = categories.filter(pk=int(category_id)).first()

    products = products_with_offers().order_by('name')
    if query:
        products = products.filter(name__icontains=query)
    if selected_category:
        products = products.filter(category=selected_category)

    stores = list(Store.objects.order_by('name'))
    rows = []
    for product in products:
        offers_by_store = {offer.store_id: offer for offer in product.offers}
        rows.append({
            'product': product,
            'cells': [offers_by_store.get(store.pk) for store in stores],
            'best_offer': product.offers[0] if product.offers else None,
        })

    return render(request, 'catalog/product_list.html', {
        'active_page': 'products',
        'rows': rows,
        'stores': stores,
        'categories': categories,
        'selected_category': selected_category,
        'query': query,
    })


def product_detail(request, product_id):
    product = get_object_or_404(products_with_offers(), pk=product_id)
    return render(request, 'catalog/product_detail.html', {
        'product': product,
        'active_page': 'products',
    })
