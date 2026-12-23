
from django.urls import path

from .views import (
    product_list,
    product_detail,
    add_to_cart,
    view_cart,
    increase_quantity,
    decrease_quantity,
    remove_from_cart,
    place_order,
    order_success,
    view_orders,
    register,
    user_login,
    user_logout,
    set_security_pin,
    add_to_wishlist,
    view_wishlist,
    remove_from_wishlist
)

urlpatterns = [
    path('', product_list, name='product_list'),
    path('product/<int:product_id>/', product_detail, name='product_detail'),
    path('add-to-cart/<int:product_id>/', add_to_cart, name='add_to_cart'),
    path('cart/', view_cart, name='view_cart'),
    path('increase/<int:cart_id>/', increase_quantity, name='increase_quantity'),
    path('decrease/<int:cart_id>/', decrease_quantity, name='decrease_quantity'),
    path('remove/<int:cart_id>/', remove_from_cart, name='remove_from_cart'),
    path('checkout/', place_order, name='place_order'),
    path('order-success/', order_success, name='order_success'),
    path('orders/', view_orders, name='view_orders'),
    path('register/', register, name='register'),
    path('login/', user_login, name='login'),
    path('logout/', user_logout, name='logout'),
    path('security-pin/set/', set_security_pin, name='set_security_pin'),
    path('wishlist/add/<int:product_id>/', add_to_wishlist, name='add_to_wishlist'),
    path('wishlist/', view_wishlist, name='view_wishlist'),
    path('wishlist/remove/<int:product_id>/', remove_from_wishlist, name='remove_from_wishlist'),
]

