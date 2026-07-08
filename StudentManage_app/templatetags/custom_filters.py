from django import template

register = template.Library()

@register.filter
def get_item(dictionary, key):
    """Get item from dictionary by key"""
    return dictionary.get(key)
@register.filter
def grade_color(marks):
    if marks >= 70:
        return '#34d399'
    elif marks >= 50:
        return '#fbbf24'
    else:
        return '#f87171'