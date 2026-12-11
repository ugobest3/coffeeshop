"""
Views for the coffee shop.

A view receives a web request, gathers the data the page needs,
and returns a rendered template.
"""

from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import SignUpForm
from .models import Product, Order, OrderItem


# Name of the cart stored in the customer's browser session.
# The cart maps product IDs (as text) to quantities, e.g. {"1": 2, "3": 1}.
CART_KEY = "cart"


def _get_cart(request):
    """Return the session cart as a dict, or an empty dict if there is none."""
    return request.session.get(CART_KEY, {})


def _save_cart(request, cart):
    """Store the cart in the session and tell Django it has changed."""
    request.session[CART_KEY] = cart
    request.session.modified = True


@login_required
def home(request):
    """Best Coffee Shop: the product list shown after sign-in."""
    products = Product.objects.all()
    return render(request, "shop/home.html", {"products": products})


@login_required
def menu(request):
    """Menu page: every product, with the customer's current quantities."""
    cart = _get_cart(request)
    products = list(Product.objects.all())
    cart_total = Decimal("0.00")
    cart_count = 0

    for product in products:
        quantity = cart.get(str(product.pk), 0)
        product.quantity_in_cart = quantity          # used by menu.html
        product.line_total = product.price * quantity
        cart_total += product.line_total
        cart_count += quantity

    return render(request, "shop/menu.html", {
        "products": products,
        "cart_count": cart_count,
        "cart_total": cart_total,
    })


@login_required
@require_POST
def add_to_cart(request, pk):
    """Adds one of a product to the cart, if there is stock left."""
    product = get_object_or_404(Product, pk=pk)
    cart = _get_cart(request)
    key = str(product.pk)
    current = cart.get(key, 0)

    if current + 1 > product.quantity:
        messages.error(request, f"Sorry, only {product.quantity} {product.name} left.")
    else:
        cart[key] = current + 1
        _save_cart(request, cart)

    return redirect("shop:menu")


@login_required
@require_POST
def remove_from_cart(request, pk):
    """Removes one of a product from the cart, and removes the line at zero."""
    cart = _get_cart(request)
    key = str(pk)

    if key in cart:
        cart[key] -= 1
        if cart[key] <= 0:
            del cart[key]
        _save_cart(request, cart)

    return redirect("shop:menu")


@login_required
def order(request):
    """Shows the current cart for review, and the customer's past orders."""
    cart = _get_cart(request)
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
    cart = _get_cart(request)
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

    _save_cart(request, {})  # empty the cart
    messages.success(request, f"Order #{new_order.pk} placed. Thank you!")
    return redirect("shop:order")


def signup(request):
    """Shows the sign-up form, and creates and logs in the new customer on submit."""
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()        # saves the new user to the database
            login(request, user)      # logs them in straight away
            return redirect("shop:home")
    else:
        form = SignUpForm()           # first visit: an empty form

    return render(request, "registration/signup.html", {"form": form})