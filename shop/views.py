"""
Views for the coffee shop.

A view receives a web request, gathers the data the page needs,
and returns a rendered template.
"""
from decimal import Decimal

from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from .models import Product, Order, OrderItem


from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from .forms import SignUpForm

from django.contrib import messages
from django.db import transaction


# Name of the cart stored in the customer's browser session.
# The cart maps product IDs (as text) to quantities, e.g. {"1": 2, "3": 1}.
CART_KEY = 'cart'


@login_required
def home(request):
    """Homepage for signed-in customers: the Best Coffee Shop product list."""
    products = Product.objects.all()
    return render(request, "shop/home.html", {"products": products})

def menu(request):
    """
    Menu page: works out each item's subtotal, the total number of
    items, and the cart total. Prices come from the database, never
    from the browser, so customers cannot change them.
    """
    products = Product.objects.all()
    cart = request.session.get(CART_KEY, {})

    total_items = 0                # number of items in the whole cart
    cart_total = Decimal('0.00')   # money owed for the whole cart

    for product in products:
        quantity = cart.get(str(product.pk), 0)
        product.quantity_in_cart = quantity
        product.line_total = product.price * quantity   # price x quantity

        total_items += quantity
        cart_total += product.line_total

    return render(request, 'shop/menu.html', {
        'products': products,
        'cart_count': total_items,
        'cart_total': cart_total,
    })


@require_POST
def add_to_cart(request, pk):
    """Plus button: add one of the product with this ID."""
    product = get_object_or_404(Product, pk=pk)
    cart = request.session.get(CART_KEY, {})
    key = str(product.pk)
    cart[key] = cart.get(key, 0) + 1
    request.session[CART_KEY] = cart
    return redirect('shop:menu')


@require_POST
def remove_from_cart(request, pk):
    """Minus button: take one of the product with this ID out."""
    product = get_object_or_404(Product, pk=pk)
    cart = request.session.get(CART_KEY, {})
    key = str(product.pk)

    if key in cart:
        cart[key] -= 1
        if cart[key] <= 0:
            del cart[key]          # remove the item when it reaches zero
        request.session[CART_KEY] = cart

    return redirect('shop:menu')


@login_required
def order(request):
    """Shows the current cart for review and the customer's past orders."""
    cart = request.session.get(CART_KEY, {})  # e.g. {"1": 2, "3": 1}
    cart_items = []
    cart_total = Decimal("0.00")

    if cart:
        for product in Product.objects.filter(pk__in=cart.keys()):
            quantity = cart[str(product.pk)]
            line_total = product.price * quantity
            cart_items.append({
                "product": product,
                "quantity": quantity,
                "line_total": line_total,
            })
            cart_total += line_total

    # prefetch_related loads every order's items in one extra query,
    # instead of one query per order.
    past_orders = (
        Order.objects.filter(customer=request.user)
        .prefetch_related("items__product")
    )

    return render(request, "shop/order.html", {
        "cart_items": cart_items,
        "cart_total": cart_total,
        "past_orders": past_orders,
    })


@login_required
@require_POST
def place_order(request):
    """Turns the session cart into a saved Order, then empties the cart."""
    cart = request.session.get(CART_KEY, {})
    if not cart:
        messages.error(request, "Your cart is empty.")
        return redirect("shop:order")

    with transaction.atomic():
        # select_for_update locks these product rows until the transaction ends,
        # so two customers can't both buy the last cup at the same moment.
        products = list(
            Product.objects.select_for_update().filter(pk__in=cart.keys())
        )

        # Check stock again inside the transaction, using the locked rows.
        for product in products:
            if product.quantity < cart[str(product.pk)]:
                messages.error(
                    request,
                    f"Sorry, only {product.quantity} of {product.name} left.",
                )
                return redirect("shop:order")

        new_order = Order.objects.create(customer=request.user)
        total = Decimal("0.00")

        for product in products:
            quantity = cart[str(product.pk)]
            OrderItem.objects.create(
                order=new_order,
                product=product,
                quantity=quantity,
                price=product.price,  # snapshot the price paid
            )
            product.quantity -= quantity
            product.save(update_fields=["quantity"])
            total += product.price * quantity

        new_order.total = total
        new_order.save(update_fields=["total"])

    request.session[CART_KEY] = {}  # empty the cart
    request.session.modified = True  # tell Django the session changed
    messages.success(request, f"Order #{new_order.pk} placed. Thank you!")
    return redirect("shop:order")

def signup(request):
    """Shows the sign-up form, and creates and logs in the new customer on submit."""
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()        # saves the new user to the database
            login(request, user)      # logs them in straight away
            return redirect("shop:menu")
    else:
        form = SignUpForm()           # first visit: an empty form

    return render(request, "registration/signup.html", {"form": form})