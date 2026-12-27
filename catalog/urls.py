from django.urls import path
from django.views.generic import RedirectView

from . import views


urlpatterns = [
    path('', views.product_list, name='product-list'),
    path('stores/', views.store_list, name='store-list'),
    # Staré odkazy na porovnanie, aj s filtrami.
    path('products/', RedirectView.as_view(pattern_name='product-list', query_string=True)),
    path('products/<int:product_id>/', views.product_detail, name='product-detail'),
]
