from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import login
from django.db.models import Q
from django.utils import timezone
from decimal import Decimal

# Модели и формы
from .models import Category, Product, Order, OrderItem, Promotion, Coupon, Profile, Ingredient
from .cart import Cart
from .constructor_cart import ConstructorCart
from .forms import OrderCreateForm, UserSignupForm, ProfileEditForm
from .utils import send_order_email


# --- ПРОВЕРКИ ПРАВ ДОСТУПА ---
def is_courier(user):
    return user.groups.filter(name='Couriers').exists() or user.is_superuser


def is_manager(user):
    return user.groups.filter(name='Managers').exists() or user.is_superuser


# --- ГЛАВНАЯ СТРАНИЦА ---
def product_list(request, category_slug=None):
    category = None
    categories = Category.objects.all()
    products = Product.objects.filter(is_available=True)
    promotions = Promotion.objects.filter(is_active=True)

    query = request.GET.get('q')
    query = request.GET.get('q')
    if query:
        # Убираем лишние пробелы
        query = query.strip()

        # SQLite костыль для русского языка:
        # ищем оригинальный запрос, полностью строчный и с большой буквы
        products = products.filter(
            Q(name__icontains=query) |
            Q(name__icontains=query.lower()) |
            Q(name__icontains=query.capitalize()) |
            Q(description__icontains=query) |
            Q(description__icontains=query.lower())
        ).distinct()  # distinct() нужен, чтобы один и тот же ролл не вывелся дважды

    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=category)

    cart = Cart(request)
    # Создаем словарь {id_товара: количество} для кнопок на главной
    cart_items = {int(k): v['quantity'] for k, v in cart.cart.items()}

    return render(request, 'menu/index.html', {
        'category': category,
        'categories': categories,
        'products': products,
        'promotions': promotions,
        'query': query,
        'cart_items': cart_items
    })


# --- КАРТОЧКА ТОВАРА (ДЛЯ МОДАЛЬНОГО ОКНА) ---
def product_detail(request, id):
    product = get_object_or_404(Product, id=id)
    cart = Cart(request)
    # Получаем количество именно этого товара
    quantity = cart.cart.get(str(product.id), {}).get('quantity', 0)

    return render(request, 'menu/product_detail_modal.html', {
        'product': product,
        'quantity': quantity
    })


# --- ЛИЧНЫЙ КАБИНЕТ ---
@login_required
def profile_view(request):
    profile, created = Profile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        form = ProfileEditForm(request.POST, instance=profile)
        if form.is_valid():
            request.user.first_name = form.cleaned_data['full_name']
            request.user.email = form.cleaned_data['email']
            request.user.save()
            form.save()
            return redirect('profile')
    else:
        form = ProfileEditForm(instance=profile)
    return render(request, 'registration/profile.html', {'form': form})


# --- ОФОРМЛЕНИЕ ЗАКАЗА ---
@login_required
def order_create(request):
    cart = Cart(request)
    if len(cart) == 0:
        return redirect('product_list')

    if request.method == 'POST':
        form = OrderCreateForm(request.POST)
        if form.is_valid():
            order = form.save(commit=False)
            order.user = request.user
            if cart.coupon:
                order.discount = cart.coupon.discount
            order.save()

            for item in cart:
                OrderItem.objects.create(
                    order=order, product=item['product'],
                    price=item['price'], quantity=item['quantity']
                )

            send_order_email(order)  # Отправка письма
            cart.clear()
            return redirect('order_history')
    else:
        profile, created = Profile.objects.get_or_create(user=request.user)
        initial_data = {
            'first_name': request.user.first_name,
            'phone': profile.phone,
            'address': profile.address,
        }
        form = OrderCreateForm(initial=initial_data)

    return render(request, 'menu/order_create.html', {'cart': cart, 'form': form})


# --- КОРЗИНА (УМНЫЕ КНОПКИ + / -) ---
# Исправленные функции добавления и удаления

@require_POST
def cart_add(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id)
    cart.add(product=product, quantity=1)

    # ПРОВЕРКА: Получаем свежее количество сразу из сессии
    quantity = cart.cart.get(str(product.id), {}).get('quantity', 0)

    if request.headers.get('HX-Request'):
        # Определяем, какой блок обновлять (на главной или в модалке)
        target = request.headers.get('HX-Target', '')
        template = 'menu/quantity_selector.html'

        return render(request, template, {
            'product': product,
            'quantity': quantity,
            'cart_length': len(cart),
            'is_modal': 'modal' in target  # флаг, если нажали в окне
        })
    return redirect('cart_detail')


@require_POST
def cart_remove(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id)

    # Уменьшаем количество
    p_id = str(product.id)
    if p_id in cart.cart:
        if cart.cart[p_id]['quantity'] > 1:
            cart.cart[p_id]['quantity'] -= 1
            cart.save()
            quantity = cart.cart[p_id]['quantity']
        else:
            cart.remove(product)
            quantity = 0

    if request.headers.get('HX-Request'):
        if quantity > 0:
            return render(request, 'menu/quantity_selector.html', {
                'product': product,
                'quantity': quantity,
                'cart_length': len(cart)
            })
        else:
            # Если стало 0 - возвращаем кнопку "В корзину"
            return HttpResponse(f"""
                <div id="product-btn-{product.id}">
                    <button hx-post="/cart/add/{product.id}/" hx-target="#product-btn-{product.id}" hx-swap="outerHTML" class="btn btn-dark btn-sm rounded-pill px-3 shadow-sm">В корзину</button>
                    <span id="cart-counter" hx-swap-oob="true" class="badge bg-dark rounded-pill">{len(cart)}</span>
                </div>
            """)
    return redirect('cart_detail')


def cart_detail(request):
    cart = Cart(request)
    return render(request, 'menu/cart_detail.html', {'cart': cart})


# --- КОНСТРУКТОР СЕТА ---
def constructor_view(request, category_slug=None):
    categories = Category.objects.exclude(Q(slug__icontains='set') | Q(name__icontains='сет'))
    products = Product.objects.filter(is_available=True).exclude(
        Q(category__slug__icontains='set') | Q(category__name__icontains='сет') |
        Q(name__icontains='Сет') | Q(name__icontains='Набор')
    )

    current_category = get_object_or_404(Category, slug=category_slug) if category_slug else None
    if current_category:
        products = products.filter(category=current_category)

    c_cart = ConstructorCart(request)
    selected_ids = [int(i) for i in c_cart.ingredients]
    selected_products = Product.objects.filter(id__in=selected_ids)

    raw_total = sum(p.price for p in selected_products)
    discount_percent = 10 if len(selected_products) >= 2 else 0
    total_price = raw_total - (raw_total * Decimal(discount_percent) / Decimal(100))

    return render(request, 'menu/constructor.html', {
        'categories': categories, 'current_category': current_category,
        'products': products, 'selected_ids': selected_ids,
        'selected_products': selected_products, 'raw_total': raw_total,
        'discount_percent': discount_percent, 'total_price': total_price,
        'savings': raw_total - total_price, 'items_needed': 2 - len(selected_products)
    })


@require_POST
def constructor_toggle(request, product_id):
    c_cart = ConstructorCart(request)
    product_id_str = str(product_id)
    if product_id_str in c_cart.ingredients:
        c_cart.remove(product_id_str)
    elif len(c_cart.ingredients) < 5:
        c_cart.add(product_id_str)
    return redirect('constructor')


@require_POST
def constructor_clear(request):
    ConstructorCart(request).clear()
    return redirect('constructor')


@require_POST
def constructor_add_to_main_cart(request):
    c_cart = ConstructorCart(request)
    selected_products = Product.objects.filter(id__in=[int(i) for i in c_cart.ingredients])
    if not selected_products: return redirect('constructor')

    raw_total = sum(p.price for p in selected_products)
    final_price = (raw_total * Decimal('0.90')).quantize(Decimal('0.01'))
    names = ", ".join([p.name for p in selected_products])

    custom_set, created = Product.objects.get_or_create(
        name="Индивидуальный сет",
        defaults={'category': Category.objects.first(), 'price': final_price, 'is_available': False}
    )
    custom_set.price = final_price
    custom_set.description = f"Состав: {names}"
    custom_set.image = selected_products.first().image
    custom_set.save()

    Cart(request).add(product=custom_set, quantity=1, override_quantity=True)
    c_cart.clear()
    return redirect('cart_detail')


# --- СТРАНИЦЫ ИНФО ---
def delivery_terms(request): return render(request, 'menu/delivery_terms.html')


def help_center(request): return render(request, 'menu/help_center.html')


def return_policy(request): return render(request, 'menu/return_policy.html')


# --- ПОЛЬЗОВАТЕЛИ ---
def signup(request):
    if request.method == 'POST':
        form = UserSignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('product_list')
    else:
        form = UserSignupForm()
    return render(request, 'registration/signup.html', {'form': form})


@login_required
def order_history(request):
    orders = request.user.orders.all().order_by('-created')
    return render(request, 'menu/order_history.html', {'orders': orders})


# --- МЕНЕДЖЕР И КУРЬЕР ---
@login_required
@user_passes_test(is_manager)
def manager_orders(request):
    profile = request.user.profile
    orders = Order.objects.filter(status__in=['new', 'preparing', 'delivery'])
    history = Order.objects.filter(status__in=['completed', 'canceled'])

    if profile.managed_shore != 'all':
        orders = orders.filter(shore=profile.managed_shore)
        history = history.filter(shore=profile.managed_shore)

    return render(request, 'menu/manager_orders.html', {
        'active_orders': orders.order_by('-created'),
        'completed_orders': history.order_by('-created')[:10],
        'manager_shore': profile.get_managed_shore_display()
    })


@staff_member_required
@require_POST
def update_order_status(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    new_status = request.POST.get('status')
    if new_status in dict(Order.STATUS_CHOICES):
        order.status = new_status
        order.save()
    return HttpResponse(f'<span class="badge bg-secondary">{order.get_status_display()}</span>')


@login_required
@user_passes_test(is_courier)
def courier_orders(request):
    profile = request.user.profile
    orders = Order.objects.filter(status='delivery')
    if profile.managed_shore != 'all':
        orders = orders.filter(shore=profile.managed_shore)
    return render(request, 'menu/courier_orders.html', {
        'orders': orders.order_by('-updated'),
        'courier_shore': profile.get_managed_shore_display()
    })


@login_required
@user_passes_test(is_courier)
@require_POST
def courier_complete_order(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    if order.status == 'delivery':
        order.status = 'completed'
        order.save()
    return HttpResponse("")


@require_POST
def coupon_apply(request):
    now = timezone.now()
    code = request.POST.get('code')
    try:
        coupon = Coupon.objects.get(code__iexact=code, valid_from__lte=now, valid_to__gte=now, active=True)
        request.session['coupon_id'] = coupon.id
        msg = f'<div class="text-success mt-2">Промокод "{code}" применен!</div>'
    except Coupon.DoesNotExist:
        request.session['coupon_id'] = None
        msg = f'<div class="text-danger mt-2">Код не найден</div>'

    cart = Cart(request)
    discount_html = f'<div class="text-end h5 text-muted">Скидка ({cart.coupon.discount}%): -{cart.get_discount()} ₽</div>' if cart.coupon else ""
    res = f'{msg}<div id="cart-total-section" hx-swap-oob="true">{discount_html}<div class="text-end h3 text-danger fw-bold">Итого: {cart.get_total_price_after_discount()} ₽</div></div>'
    return HttpResponse(res)