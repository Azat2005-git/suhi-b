from django.db import models
from django.contrib.auth.models import User
from decimal import Decimal
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db.models.signals import post_save
from django.dispatch import receiver

# --- МОДЕЛЬ ПРОФИЛЯ (для Личного кабинета и автозаполнения) ---
class Profile(models.Model):
    SHORE_CHOICES = [
        ('right', 'Правый берег'),
        ('left', 'Левый берег'),
        ('all', 'Все филиалы'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, verbose_name="Пользователь")
    phone = models.CharField(max_length=20, blank=True, verbose_name="Телефон")
    address = models.CharField(max_length=250, blank=True, verbose_name="Адрес доставки по умолчанию")

    managed_shore = models.CharField(
        max_length=10,
        choices=SHORE_CHOICES,
        default='right',
        verbose_name="Зона ответственности (для сотрудников)"
    )

    def __str__(self):
        return f"Профиль {self.user.username}"


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    # Если пользователь только что создан - создаем профиль
    if created:
        Profile.objects.create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    # Проверяем, есть ли у пользователя профиль перед сохранением
    if hasattr(instance, 'profile'):
        instance.profile.save()
    else:
        # Если профиля нет (для старых пользователей), создаем его
        Profile.objects.create(user=instance)

# --- ИНГРЕДИЕНТЫ (для функции "Собери свой сет") ---
class Ingredient(models.Model):
    name = models.CharField(max_length=100, verbose_name="Название ингредиента")
    price = models.DecimalField(max_digits=6, decimal_places=2, verbose_name="Цена")

    def __str__(self):
        return f"{self.name} (+{self.price} ₽)"

# --- ПРОМОКОДЫ ---
class Coupon(models.Model):
    code = models.CharField(max_length=50, unique=True, verbose_name="Промокод")
    valid_from = models.DateTimeField(verbose_name="Действует с")
    valid_to = models.DateTimeField(verbose_name="Действует до")
    discount = models.IntegerField(validators=[MinValueValidator(0), MaxValueValidator(100)], verbose_name="Скидка в %")
    active = models.BooleanField(default=True, verbose_name="Активен")

    class Meta:
        verbose_name = "Промокод"
        verbose_name_plural = "Промокоды"

    def __str__(self):
        return self.code

# --- АКЦИИ ---
class Promotion(models.Model):
    title = models.CharField(max_length=200, verbose_name="Заголовок акции")
    description = models.TextField(verbose_name="Описание", blank=True)
    image = models.ImageField(upload_to='promotions/', verbose_name="Картинка баннера")
    button_text = models.CharField(max_length=50, default="Заказать сейчас", verbose_name="Текст кнопки")
    is_active = models.BooleanField(default=True, verbose_name="Активна")
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Акция"
        verbose_name_plural = "Акции"

    def __str__(self):
        return self.title

# --- КАТЕГОРИИ ---
class Category(models.Model):
    name = models.CharField(max_length=100, verbose_name="Название категории")
    slug = models.SlugField(max_length=100, unique=True)

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"

    def __str__(self):
        return self.name

# --- ТОВАРЫ ---
class Product(models.Model):
    category = models.ForeignKey(Category, related_name='products', on_delete=models.CASCADE)
    name = models.CharField(max_length=200, verbose_name="Название")
    description = models.TextField(verbose_name="Описание", blank=True)
    detail_description = models.TextField(blank=True, verbose_name="Подробное описание")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Цена")
    image = models.ImageField(upload_to='products/%Y/%m/%d', verbose_name="Изображение")
    is_available = models.BooleanField(default=True, verbose_name="В наличии")
    weight = models.PositiveIntegerField(default=200, verbose_name="Вес (г)")
    composition = models.TextField(verbose_name="Состав", blank=True)

    class Meta:
        verbose_name = "Продукт"
        verbose_name_plural = "Продукты"

    def __str__(self):
        return self.name

# --- ЗАКАЗЫ ---
class Order(models.Model):
    DELIVERY_CHOICES = [('delivery', 'Доставка курьером'), ('pickup', 'Самовывоз')]
    STATUS_CHOICES = [('new', 'Новый'), ('preparing', 'Готовится'), ('delivery', 'В доставке'), ('completed', 'Завершен'), ('canceled', 'Отменен')]
    SHORE_CHOICES = [
        ('right', 'Правый берег (Засвияжье, Центр, Железнодорожный)'),
        ('left', 'Левый берег (Заволжье, Новый город)'),
    ]

    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='orders')
    first_name = models.CharField(max_length=50, verbose_name="Имя")
    phone = models.CharField(max_length=20, verbose_name="Телефон")
    delivery_method = models.CharField(max_length=10, choices=DELIVERY_CHOICES, default='delivery', verbose_name="Способ получения")
    delivery_time = models.CharField(max_length=50, verbose_name="Время доставки", default="Как можно быстрее")
    address = models.CharField(max_length=250, verbose_name="Адрес доставки", blank=True)
    comment = models.TextField(verbose_name="Комментарий к заказу", blank=True)
    discount = models.IntegerField(default=0, verbose_name="Скидка %")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new', verbose_name="Статус заказа")
    paid = models.BooleanField(default=False, verbose_name="Оплачено")
    created = models.DateTimeField(auto_now_add=True, verbose_name="Создан")
    updated = models.DateTimeField(auto_now=True, verbose_name="Обновлен")

    shore = models.CharField(
        max_length=10,
        choices=SHORE_CHOICES,
        default='right',
        verbose_name="Берег/Район"
    )

    class Meta:
        ordering = ('-created',)
        verbose_name = "Заказ"
        verbose_name_plural = "Заказы"

    def __str__(self):
        return f'Заказ {self.id}'

    def get_total_cost(self):
        total_cost = sum(item.get_cost() for item in self.items.all())
        return total_cost - total_cost * (Decimal(self.discount) / Decimal(100))

class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Product, related_name='order_items', on_delete=models.CASCADE)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)

    def get_cost(self):
        return self.price * self.quantity