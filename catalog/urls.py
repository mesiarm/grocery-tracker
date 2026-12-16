from django.urls import path

from . import views


urlpatterns = [
    path('stores/', views.store_list, name='store-list'),
    path('products/', views.product_list, name='product-list'),
    path('products/<int:product_id>/', views.product_detail, name='product-detail'),
]
