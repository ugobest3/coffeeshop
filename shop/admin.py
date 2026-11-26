from django.contrib import admin
from .models import Product

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name','price_with_symbol')

    def price_with_symbol(self,obj):
        return f"${obj.price}"
    price_with_symbol.short_description = 'Price'
# Register your models here.
