"""
Views for the coffee shop.

A view receives a web request, gathers the data the page needs,
and returns a rendered template.
"""
from decimal import Decimal

from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from .models import Product

from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from .forms import SignUpForm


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


def order(request):
    """Order page: placeholder until checkout is built."""
    return render(request, 'shop/order.html')


    # ---------- Sign-up ----------

def signup(request):
    # If the form was submitted, try to create the account.
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()       # saves the new user to the database
            login(request, user)     # logs them in straight away
            return redirect("shop:menu")
    else:
        # First visit: show an empty form.
        form = SignUpForm()

    return render(request, "registration/signup.html", {"form": form})