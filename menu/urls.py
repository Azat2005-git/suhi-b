from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
from .forms import UserLoginForm

urlpatterns = [
    path('', views.product_list, name='product_list'),
    path('category/<slug:category_slug>/', views.product_list, name='product_list_by_category'),

    # КАРТОЧКА ТОВАРА (Пункт 3 требований)
    path('product/<int:id>/', views.product_detail, name='product_detail'),

    # ЛИЧНЫЙ КАБИНЕТ (Пункт 4 требований)
    path('profile/', views.profile_view, name='profile'),

    path('signup/', views.signup, name='signup'),
    path('login/', auth_views.LoginView.as_view(authentication_form=UserLoginForm), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('profile/orders/', views.order_history, name='order_history'),

    path('cart/', views.cart_detail, name='cart_detail'),
    path('cart/add/<int:product_id>/', views.cart_add, name='cart_add'),
    path('cart/remove/<int:product_id>/', views.cart_remove, name='cart_remove'),
    path('order/create/', views.order_create, name='order_create'),
    path('coupon/apply/', views.coupon_apply, name='coupon_apply'),

    path('manager/orders/', views.manager_orders, name='manager_orders'),
    path('manager/orders/update/<int:order_id>/', views.update_order_status, name='update_order_status'),
    path('constructor/add-to-cart/', views.constructor_add_to_main_cart, name='constructor_add_to_cart'),
    path('constructor/', views.constructor_view, name='constructor'),
    path('constructor/<slug:category_slug>/', views.constructor_view, name='constructor_by_category'), # Новая строка
    path('constructor/toggle/<int:product_id>/', views.constructor_toggle, name='constructor_toggle'),
    path('constructor/clear/', views.constructor_clear, name='constructor_clear'),
    path('delivery-terms/', views.delivery_terms, name='delivery_terms'),
    path('help-center/', views.help_center, name='help_center'),
    path('return-policy/', views.return_policy, name='return_policy'),
    path('courier/orders/', views.courier_orders, name='courier_orders'),
    path('courier/orders/complete/<int:order_id>/', views.courier_complete_order, name='courier_complete_order'),
]