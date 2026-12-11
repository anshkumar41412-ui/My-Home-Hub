from django.db import models
from django.contrib.auth.models import User


class Property(models.Model):
    TYPES = [
        ('Apartment', 'Apartment'),
        ('Villa', 'Villa'),
        ('Independent House', 'Independent House'),
        ('Commercial', 'Commercial'),
        ('Plot', 'Plot'),
    ]
    MODES = [('Buy', 'Buy'), ('Rent', 'Rent')]
    STATUS_CHOICES = [
        ('Available', 'Available'),
        ('Sold', 'Sold'),
    ]

    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    property_type = models.CharField(max_length=40, choices=TYPES, default='Apartment')
    listing_type = models.CharField(max_length=10, choices=MODES, default='Buy')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Available')
    price = models.DecimalField(max_digits=14, decimal_places=2)
    city = models.CharField(max_length=80)
    state = models.CharField(max_length=80, default='Uttar Pradesh')
    address = models.CharField(max_length=255, blank=True)
    bedrooms = models.PositiveSmallIntegerField(default=2)
    bathrooms = models.PositiveSmallIntegerField(default=2)
    area_sqft = models.PositiveIntegerField(default=1000)
    image_url = models.URLField(blank=True)
    owner = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='properties')
    is_approved = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class PurchaseRequest(models.Model):
    STATUS = [
        ('Pending', 'Pending'),
        ('Accepted', 'Accepted'),
        ('Rejected', 'Rejected'),
    ]

    buyer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='purchase_requests')
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='purchase_requests')
    offer_price = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    message = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.buyer.username} -> {self.property.title} ({self.status})"


class Enquiry(models.Model):
    STATUS = [('Pending', 'Pending'), ('Responded', 'Responded'), ('Closed', 'Closed')]
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    property = models.ForeignKey(Property, on_delete=models.SET_NULL, null=True, blank=True)
    name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=30, blank=True)
    subject = models.CharField(max_length=180, blank=True)
    message = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.name} - {self.subject}'


class Wishlist(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    property = models.ForeignKey(Property, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'property')


class LoginActivity(models.Model):
    """Successful application login events; never stores passwords."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='login_activities')
    logged_in_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-logged_in_at']
        verbose_name_plural = 'Login activities'

    def __str__(self):
        return f'{self.user.username} - {self.logged_in_at:%Y-%m-%d %H:%M}'
