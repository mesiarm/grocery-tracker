from django.shortcuts import render

from .models import Store


def store_list(request):
    stores = Store.objects.order_by('name')
    return render(request, 'catalog/store_list.html', {'stores': stores})
