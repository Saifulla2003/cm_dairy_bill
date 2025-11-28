from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
     path("add-customer/", views.add_customer, name="add_customer"),
     path("customers/", views.view_customers, name="view_customers"),
     path("customer/<int:pk>/edit/", views.edit_customer, name="edit_customer"),
     path("customer/<int:pk>/delete/", views.delete_customer, name="delete_customer"),
     path('customers/<int:customer_id>/attendance/', views.customer_attendance,name='customer_attendance'),
]
