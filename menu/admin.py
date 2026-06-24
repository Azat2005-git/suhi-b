from django.contrib import admin
from .models import Category, Product
from .models import Order, OrderItem
from .models import Promotion
from .models import Coupon
from .models import Ingredient
from django.contrib import admin
from .models import Category, Product, Order, OrderItem, Promotion, Coupon, Profile, Ingredient

# Регистрируем Профиль
@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'managed_shore', 'phone']
    list_editable = ['managed_shore']
    list_filter = ['managed_shore']

@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    list_display = ['name', 'price']

@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ['code', 'valid_from', 'valid_to', 'discount', 'active']
    list_filter = ['active', 'valid_from', 'valid_to']
    search_fields = ['code']

@admin.register(Promotion)
class PromotionAdmin(admin.ModelAdmin):
    list_display = ['title', 'is_active', 'created']
    list_editable = ['is_active']

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    raw_id_fields = ['product']

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'first_name', 'phone', 'delivery_method', 'paid', 'created']
    list_filter = ['paid', 'created', 'updated', 'delivery_method']
    inlines = [OrderItemInline]

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    prepopulated_fields = {'slug': ('name',)}

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'price', 'is_available']
    list_filter = ['is_available', 'category']
    list_editable = ['price', 'is_available']