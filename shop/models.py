from django.db import models

class Product(models.Model):
  name=models.CharField(max_length=100)
  price=models.DecimalField(max_digits=6, decimal_places=2)
  description=models.TextField(blank=True)
  quantity=models.PositiveIntegerField(default=0)
  image_url=models.URLField(blank=True)

  def __str__(self):
    return self.name
# Create your models here.
