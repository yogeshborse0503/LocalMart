from django.shortcuts import render, redirect,get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required

from datetime import timedelta

from django.contrib.auth.hashers import make_password, check_password
from django.utils import timezone


from .models import Product, Cart, Order,  SecurityPIN, Wishlist

@login_required
def product_list(request):
    search_query = request.GET.get('search', '')
    category = request.GET.get('category', '')

    products = Product.objects.all()

    if search_query:
        products = products.filter(name__icontains=search_query)

    if category:
        products = products.filter(category__iexact=category)

    categories = (
        Product.objects
        .values_list('category', flat=True)
        .distinct()
        .order_by('category')
    )

    cart_count = sum(
        item.quantity
        for item in Cart.objects.filter(user=request.user)
    )

    return render(request, 'store/product_list.html', {
        'products': products,
        'cart_count': cart_count,
        'search_query': search_query,
        'categories': categories,
        'selected_category': category,
    })



@login_required
def product_detail(request, product_id):

    product = Product.objects.get(id=product_id)

    return render(
        request,
        'store/product_detail.html',
        {
            'product': product
        }
    )

@login_required
def add_to_cart(request, product_id):

    product = Product.objects.get(id=product_id)

    cart_item = Cart.objects.filter(
        user=request.user,
        product=product
    ).first()

    # Product stock is 0
    if product.stock == 0:

        messages.error(
            request,
            f"{product.name} is out of stock."
        )

        return redirect('product_list')

    # Product is not in cart
    if cart_item is None:

        Cart.objects.create(
            user=request.user,
            product=product,
            quantity=1
        )

        return redirect('product_list')

    # Cart quantity already reached stock
    if cart_item.quantity >= product.stock:

        messages.error(
            request,
            f"Only {product.stock} stock available for {product.name}."
        )

        return redirect('product_list')

    # Increase quantity
    cart_item.quantity += 1
    cart_item.save()

    return redirect('product_list')

@login_required
def view_cart(request):
    cart_items = Cart.objects.filter(
        user=request.user
    )
    grand_total = sum(
        item.product.price * item.quantity
        for item in cart_items
    )
    return render(request, 'store/cart.html', {
        'cart_items': cart_items,
        'grand_total': grand_total
    })


@login_required
def increase_quantity(request, cart_id):

    cart_item = Cart.objects.get(
        id=cart_id,
        user=request.user
    )

    # Check stock before increasing quantity
    if cart_item.quantity >= cart_item.product.stock:

        messages.error(
            request,
            f"Only {cart_item.product.stock} stock available for {cart_item.product.name}."
        )

        return redirect('view_cart')

    cart_item.quantity += 1
    cart_item.save()

    return redirect('view_cart')

@login_required
def decrease_quantity(request, cart_id):
    cart_item = Cart.objects.get(
        id=cart_id,
        user=request.user
    )
    if cart_item.quantity > 1:
        cart_item.quantity -= 1
        cart_item.save()
    return redirect('view_cart')


@login_required
def remove_from_cart(request, cart_id):
    cart_item = Cart.objects.filter(
        id=cart_id,
        user=request.user
    ).first()
    if cart_item:
        cart_item.delete()
    return redirect('view_cart')


@login_required
def place_order(request):
    if not SecurityPIN.objects.filter(user=request.user).exists():
        messages.info(request, "Please set your Security PIN first.")
        return redirect('set_security_pin')

    if request.method == 'POST':
        pin_record = SecurityPIN.objects.get(user=request.user)
        now = timezone.now()

        if pin_record.locked_until:
            if pin_record.locked_until > now:
                messages.error(
                    request,
                    "Too many wrong PIN attempts. Try again later."
                )
                return redirect('place_order')

            pin_record.locked_until = None
            pin_record.failed_attempts = 0
            pin_record.save()

        entered_pin = request.POST.get('security_pin', '')

        if not check_password(entered_pin, pin_record.pin_hash):
            pin_record.failed_attempts += 1

            if pin_record.failed_attempts >= 5:
                pin_record.failed_attempts = 0
                pin_record.locked_until = now + timedelta(minutes=10)
                messages.error(
                    request,
                    "Too many wrong attempts. PIN locked for 10 minutes."
                )
            else:
                messages.error(request, "Incorrect Security PIN.")

            pin_record.save()
            return redirect('place_order')

        cart_items = list(Cart.objects.filter(user=request.user))

        if not cart_items:
            messages.error(request, "Your cart is empty.")
            return redirect('view_cart')

        for item in cart_items:
            if item.quantity > item.product.stock:
                messages.error(
                    request,
                    f"Only {item.product.stock} stock available "
                    f"for {item.product.name}."
                )
                return redirect('view_cart')

        from django.db import transaction

        with transaction.atomic():
            for item in cart_items:
                Order.objects.create(
                    user=request.user,
                    product=item.product,
                    quantity=item.quantity,
                    total_price=item.product.price * item.quantity
                )

                item.product.stock -= item.quantity
                item.product.save()

            Cart.objects.filter(user=request.user).delete()

        return redirect('order_success')

    cart_items = list(Cart.objects.filter(user=request.user))
    grand_total = sum(
        item.product.price * item.quantity
        for item in cart_items
    )

    return render(
        request,
        'store/checkout.html',
        {
            'cart_items': cart_items,
            'grand_total': grand_total
        }
    )

@login_required
def order_success(request):
    return render(
        request,
        'store/order_success.html'
    )


@login_required
def view_orders(request):
    orders = Order.objects.filter(
        user=request.user
    ).order_by('-order_date')
    return render(request, 'store/orders.html', {
        'orders': orders
    })


def register(request):
    if request.method == 'POST':
        username = request.POST['username']
        email = request.POST['email']
        password = request.POST['password']
        confirm_password = request.POST['confirm_password']

        if password != confirm_password:
            messages.error(
                request,
                'Passwords do not match.'
            )
            return redirect('register')
        if User.objects.filter(
            username=username
        ).exists():
            messages.error(
                request,
                'Username already exists.'
            )
            return redirect('register')
        User.objects.create_user(
            username=username,
            email=email,
            password=password
        )
        messages.success(
            request,
            'Registration successful.'
        )
        return redirect('login')
    return render(
        request,
        'store/register.html'
    )


def user_login(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            return redirect('product_list')
        else:
            messages.error(
                request,
                'Invalid username or password.'
            )
    return render(
        request,
        'store/login.html'
    )

def user_logout(request):
    logout(request)
    return redirect('login')



@login_required
def set_security_pin(request):
    if SecurityPIN.objects.filter(user=request.user).exists():
        messages.info(request, "Your Security PIN is already set.")
        return redirect('view_cart')

    if request.method == 'POST':
        pin = request.POST.get('pin', '')
        confirm_pin = request.POST.get('confirm_pin', '')

        if len(pin) != 4 or not pin.isdigit():
            messages.error(request, "PIN must contain exactly 4 digits.")
        elif pin != confirm_pin:
            messages.error(request, "PINs do not match.")
        else:
            SecurityPIN.objects.create(
                user=request.user,
                pin_hash=make_password(pin)
            )
            messages.success(request, "Security PIN set successfully.")
            return redirect('place_order')

    return render(request, 'store/set_security_pin.html')


@login_required
def add_to_wishlist(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    Wishlist.objects.get_or_create(
        user=request.user,
        product=product
    )

    messages.success(request, "Product added to Wishlist!")
    return redirect('product_list')


@login_required
def view_wishlist(request):
    wishlist_items = Wishlist.objects.filter(
        user=request.user
    ).select_related('product')

    return render(
        request,
        'store/wishlist.html',
        {'wishlist_items': wishlist_items}
    )


@login_required
def remove_from_wishlist(request, product_id):
    Wishlist.objects.filter(
        user=request.user,
        product_id=product_id
    ).delete()

    messages.success(request, "Product removed from Wishlist.")
    return redirect('view_wishlist')

