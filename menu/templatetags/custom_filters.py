from django import template

register = template.Library()

@register.filter(name='get_item')
def get_item(dictionary, key):
    """Позволяет получить значение из словаря по ключу в шаблоне"""
    return dictionary.get(key)

@register.filter(name='subtract')
def subtract(value, arg):
    """Вычитает arg из value"""
    try:
        return int(value) - int(arg)
    except (ValueError, TypeError):
        return 0