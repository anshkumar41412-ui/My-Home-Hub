from django.contrib import admin
from .models import Property, Enquiry, Wishlist, PurchaseRequest, LoginActivity


@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = ('title', 'property_type', 'listing_type', 'status', 'price', 'city', 'is_approved')
    list_filter = ('listing_type', 'property_type', 'status', 'city', 'is_approved')
    search_fields = ('title', 'city', 'description')


@admin.register(PurchaseRequest)
class PurchaseRequestAdmin(admin.ModelAdmin):
    list_display = ('property', 'buyer', 'offer_price', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('property__title', 'buyer__username', 'buyer__email')


@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'subject', 'status', 'created_at')
    list_filter = ('status',)
    search_fields = ('name', 'email')


admin.site.register(Wishlist)


@admin.register(LoginActivity)
class LoginActivityAdmin(admin.ModelAdmin):
    list_display = ('user', 'logged_in_at')
    list_filter = ('logged_in_at',)
    search_fields = ('user__username', 'user__email')
    readonly_fields = ('user', 'logged_in_at')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
