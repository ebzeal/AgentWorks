from django.contrib import admin
from .models import Product, Order, RefundRequest


class ProductAdmin(admin.ModelAdmin):
    list_display = ["name", "price", "category", "in_stock"]
    search_fields = ["name", "category"]
    list_filter = ["category", "in_stock"]


class OrderAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "user",
        "product_name",
        "amount",
        "status",
        "carrier",
        "tracking_number",
        "created_at",
    ]
    search_fields = ["user__username", "product_name", "status"]
    list_filter = ["status"]


class RefundRequestAdmin(admin.ModelAdmin):
    list_display = ["id", "user", "order", "reason", "status", "created_at"]
    search_fields = ["user__username", "order__id", "status"]
    list_filter = ["status"]


admin.site.register(Product, ProductAdmin)
admin.site.register(Order, OrderAdmin)
admin.site.register(RefundRequest, RefundRequestAdmin)
