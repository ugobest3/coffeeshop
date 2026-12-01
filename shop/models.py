from django.db import models
from django.contrib.auth.models import User

class Product(models.Model):
  name=models.CharField(max_length=100)
  price=models.DecimalField(max_digits=6, decimal_places=2)
  description=models.TextField(blank=True)
  quantity=models.PositiveIntegerField(default=0)
  image_url=models.URLField(blank=True)

  def __str__(self):
    return self.name
# Create your models here.

class Order(models.Model):
    """One placed order, linked to the customer who made it."""
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name="orders")
    created_at = models.DateTimeField(auto_now_add=True)  # set automatically when placed
    total = models.DecimalField(max_digits=8, decimal_places=2, default=0)

    class Meta:
        ordering = ["-created_at"]  # newest orders first

    def __str__(self):
        return f"Order {self.pk} by {self.customer.username}"


class OrderItem(models.Model):
    """One product line inside an order, with the price paid at the time."""
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=6, decimal_places=2)

    def __str__(self):
        return f"{self.quantity} x {self.product.name}"
