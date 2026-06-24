from decimal import Decimal
from django.conf import settings
from .models import Product, Coupon # Добавили импорт купона

class Cart:
    def __init__(self, request):
        self.session = request.session
        cart = self.session.get(settings.CART_SESSION_ID)
        if not cart:
            cart = self.session[settings.CART_SESSION_ID] = {}
        self.cart = cart
        self.coupon_id = self.session.get('coupon_id')

    def __len__(self):
        """
        Считает общее количество товаров в корзине.
        """
        return sum(item['quantity'] for item in self.cart.values())

    def add(self, product, quantity=1, override_quantity=False):
        """
        Добавить товар в корзину или обновить его количество.
        """
        product_id = str(product.id)
        if product_id not in self.cart:
            self.cart[product_id] = {'quantity': 0, 'price': str(product.price)}

        if override_quantity:
            self.cart[product_id]['quantity'] = quantity
        else:
            self.cart[product_id]['quantity'] += quantity
        self.save()

    def save(self):
        # пометить сессию как "измененную", чтобы обеспечить ее сохранение
        self.session.modified = True

    def remove(self, product):
        """
        Удаление товара из корзины.
        """
        product_id = str(product.id)
        if product_id in self.cart:
            del self.cart[product_id]
            self.save()

    def __iter__(self):
        """
        Перебор элементов в корзине и получение продуктов из базы данных.
        """
        product_ids = self.cart.keys()
        # получение объектов Product и добавление их в корзину
        products = Product.objects.filter(id__in=product_ids)
        cart = self.cart.copy()
        for product in products:
            cart[str(product.id)]['product'] = product

        for item in cart.values():
            item['price'] = Decimal(item['price'])
            item['total_price'] = item['price'] * item['quantity']
            yield item

    def get_total_price(self):
        """
        Подсчет общей стоимости товаров в корзине (БЕЗ скидки).
        """
        return sum(Decimal(item['price']) * item['quantity'] for item in self.cart.values())

    # --- НОВЫЕ МЕТОДЫ ДЛЯ КУПОНОВ ---

    @property
    def coupon(self):
        """
        Получает объект купона из базы данных по его ID.
        """
        if self.coupon_id:
            try:
                return Coupon.objects.get(id=self.coupon_id)
            except Coupon.DoesNotExist:
                pass
        return None

    def get_discount(self):
        """
        Рассчитывает сумму скидки в рублях.
        """
        if self.coupon:
            return (self.coupon.discount / Decimal(100)) * self.get_total_price()
        return Decimal(0)

    def get_total_price_after_discount(self):
        """
        Возвращает итоговую сумму после вычета скидки.
        """
        return self.get_total_price() - self.get_discount()

    # --------------------------------

    def clear(self):
        # удалить корзину из сессии
        del self.session[settings.CART_SESSION_ID]
        # также удаляем купон из сессии при очистке
        if 'coupon_id' in self.session:
            del self.session['coupon_id']
        self.save()