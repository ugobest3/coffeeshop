from django.urls import path
from .import views 

app_name = "shop"

urlpatterns = [
    path( "", views.home, name='home'),
    path('menu/',views.menu, name='menu'),
    path('add/<int:pk>/',views.add_to_cart, name='add_to_cart'),
    path('remove/<int:pk>/', views.remove_from_cart, name='remove_from_cart'),
    path('order/', views.order, name='order'),
    path("order/place/", views.place_order, name="place_order"),
    path("signup/", views.signup, name="signup"),

]