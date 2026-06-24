from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings


def send_order_email(order):
    """
    Отправка детального HTML-письма клиенту с информацией о заказе,
    включая выбранный берег Ульяновска.
    """
    subject = f"🏮 Red Dragon | Заказ №{order.id} оформлен"
    from_email = settings.DEFAULT_FROM_EMAIL

    # Определяем адрес получателя
    to_email = order.user.email if order.user and order.user.email else 'customer@example.com'

    # Получаем понятное название берега (через get_shore_display)
    shore_name = order.get_shore_display()

    # 1. Создаем расширенный контекст для шаблона письма
    context = {
        'order': order,
        'user': order.first_name,
        'shore': shore_name,
        'delivery_method': order.get_delivery_method_display(),
    }

    # 2. Рендерим HTML-шаблон
    # Убедись, что файл шаблона лежит по пути: menu/templates/emails/order_confirm.html
    try:
        html_content = render_to_string('emails/order_confirm.html', context)
        text_content = strip_tags(html_content)  # Текстовая копия
    except Exception as e:
        print(f"Ошибка рендеринга шаблона письма: {e}")
        return

    # 3. Формируем письмо
    msg = EmailMultiAlternatives(subject, text_content, from_email, [to_email])
    msg.attach_alternative(html_content, "text/html")

    # 4. Отправка
    try:
        msg.send()
        print(f"✅ Успех: Письмо для заказа №{order.id} отправлено на {to_email} ({shore_name})")
    except Exception as e:
        print(f"❌ Ошибка отправки почты: {e}")