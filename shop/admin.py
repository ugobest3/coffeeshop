from django.contrib import admin
from.models import Product, Order, OrderItem

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name','price_with_symbol','quantity')
    list_editable = ("quantity",) #change stock straight from this list

    def price_with_symbol(self,obj):
        return f"${obj.price}"
    price_with_symbol.short_description = 'Price'
# Register your models here.
