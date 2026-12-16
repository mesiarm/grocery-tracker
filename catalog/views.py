from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, render

from .models import Product, Store, StoreProduct


def store_list(request):
    stores = Store.objects.order_by('name')
    return render(request, 'catalog/store_list.html', {'stores': stores})


def products_with_offers():
    offers = Prefetch(
        'storeproduct_set',
        queryset=StoreProduct.objects.select_related('store').order_by('price', 'store__name'),
        to_attr='offers',
    )
    return Product.objects.select_related('category').prefetch_related(offers)


def product_list(request):
    query = request.GET.get('q', '').strip()
    products = products_with_offers().order_by('name')
    if query:
        products = products.filter(name__icontains=query)
    return render(request, 'catalog/product_list.html', {'products': products, 'query': query})


def product_detail(request, product_id):
    product = get_object_or_404(products_with_offers(), pk=product_id)
    return render(request, 'catalog/product_detail.html', {'product': product})
