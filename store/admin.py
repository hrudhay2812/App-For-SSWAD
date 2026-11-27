from django.contrib import admin

from .models import Item, Month, Order, OrderLine, Profile, Warehouse


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ["name", "unit", "store_price", "wholesale_price", "depot_stock", "wholesaler_stock", "cancellable", "active"]
    list_editable = ["depot_stock", "active"]


class OrderLineInline(admin.TabularInline):
    model = OrderLine
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["id", "customer", "month", "status", "paid"]
    list_filter = ["month", "status", "paid"]
    inlines = [OrderLineInline]


admin.site.register(Month)
admin.site.register(Profile)
admin.site.register(Warehouse)