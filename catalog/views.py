from collections import Counter

from django.db.models import Prefetch, Q
from django.db.models.functions import Lower
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from . import categories, subcategories
from .grouping import group_products, unit_price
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
        ).select_related('store', 'product').order_by('price', 'store__name'),
        to_attr='offers',
    )
    return Product.objects.select_related('category').prefetch_related(offers)


def comparison_items():
    """Karty porovnania: jeden druh produktu (alebo nezaradený produkt)."""
    products = [p for p in products_with_offers().order_by(Lower('name')) if p.offers]
    items = []
    for label, members in group_products(products):
        rows = []
        for product in members:
            for offer in product.offers:
                value, unit = unit_price(offer.price, offer.package_size, product.name)
                rows.append({
                    'offer': offer, 'product': product,
                    'unit_price': value, 'unit': unit,
                })
        rows.sort(key=lambda r: (r['unit_price'] or r['offer'].price, r['offer'].price))
        cheapest = {}
        for row in rows:
            cheapest.setdefault(row['offer'].store_id, row)
        best = list(cheapest.values())
        saving = None
        if len(best) > 1 and best[0]['unit_price'] is not None:
            saving = best[1]['unit_price'] - best[0]['unit_price']
        single = len(members) == 1
        image = next((r['product'] for r in rows if r['product'].image_url), None)
        category = Counter(p.category for p in members).most_common(1)[0][0]
        items.append({
            'name': members[0].name if single else label,
            'product': rows[0]['product'],
            'category': category,
            'subcategory': subcategories.subcategory(
                category.name if category else None, label, members[0].name,
            ),
            'ids': {p.pk for p in members},
            'names': [p.name for p in members] + ([label] if label else []),
            'count': len(members),
            'image_url': image.thumbnail_url if image else '',
            'rows': rows,
            'best': best,
            'hidden': len(rows) - len(best),
            'saving': saving,
        })
    return sorted(items, key=lambda item: item['name'].lower())


def product_list(request):
    query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '')
    only_matched = request.GET.get('multi') == '1'

    items = comparison_items()
    if query:
        items = [i for i in items if any(query.casefold() in n.casefold() for n in i['names'])]
    matched_count = sum(len(i['best']) > 1 for i in items)
    if only_matched:
        items = [i for i in items if len(i['best']) > 1]
    by_category = {}
    for item in items:
        by_category.setdefault(item['category'], []).append(item)

    def position(category):
        if category.name in categories.ORDER:
            return categories.ORDER.index(category.name), category.name
        return len(categories.ORDER), category.name

    groups = [
        {'category': category, 'items': by_category[category]}
        for category in sorted(by_category, key=position)
    ]
    selected_category = None
    if category_id.isdigit():
        selected_category = Category.objects.filter(pk=int(category_id)).first()

    # Bez vybranej kategórie sú sekciami kategórie, inak jej podkategórie.
    subs, selected_sub = [], ''
    if selected_category:
        members = by_category.get(selected_category, [])
        by_sub = {}
        for item in members:
            by_sub.setdefault(item['subcategory'], []).append(item)
        subs = [
            {'title': title, 'items': by_sub[title]}
            for title in subcategories.order(selected_category.name) if title in by_sub
        ]
        selected_sub = request.GET.get('sub', '')
        if subs:
            sections = [s for s in subs if not selected_sub or s['title'] == selected_sub]
        elif members:
            sections = [{'title': selected_category.name, 'items': members}]
        else:
            sections = []
    else:
        sections = [{'title': g['category'].name, 'items': g['items']} for g in groups]

    return render(request, 'catalog/product_list.html', {
        'active_page': 'products',
        'groups': groups,
        'sections': sections,
        'subcategories': subs,
        'selected_sub': selected_sub,
        'total': sum(len(s['items']) for s in sections),
        'matched_count': matched_count,
        'only_matched': only_matched,
        'selected_category': selected_category,
        'query': query,
    })


def product_detail(request, product_id):
    product = get_object_or_404(products_with_offers(), pk=product_id)
    item = next((i for i in comparison_items() if product.pk in i['ids']), None)
    return render(request, 'catalog/product_detail.html', {
        'product': product,
        'item': item,
        'active_page': 'products',
    })
