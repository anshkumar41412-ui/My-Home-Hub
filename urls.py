from django.contrib import admin
from django.urls import path
from portal import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),
    path('properties/', views.properties, name='properties'),
    path('properties/<int:pk>/', views.property_detail, name='property_detail'),
    path('properties/<int:pk>/purchase/', views.request_purchase, name='request_purchase'),
    path('purchase-requests/<int:req_id>/action/', views.handle_purchase_request, name='handle_purchase_request'),
    path('contact/', views.contact, name='contact'),
    path('sell/', views.sell_property, name='sell'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.user_dashboard, name='dashboard'),
    path('dashboard/wishlist/', views.wishlist_page, name='wishlist'),
    path('dashboard/enquiries/', views.user_enquiries, name='user_enquiries'),
    path('administrator/', views.admin_dashboard, name='admin_dashboard'),
    path('api/properties/', views.api_properties, name='api_properties'),
    path('api/wishlist/toggle/', views.api_wishlist_toggle, name='api_wishlist_toggle'),
    path('api/enquiries/', views.api_enquiry, name='api_enquiry'),
]
