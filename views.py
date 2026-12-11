import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.conf import settings
from django.http import JsonResponse
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.views.decorators.http import require_POST
from django.db.models import Q
from .models import Property, Enquiry, Wishlist, PurchaseRequest, LoginActivity


def _wishlist_ids(request):
    if request.user.is_authenticated:
        return set(Wishlist.objects.filter(user=request.user).values_list('property_id', flat=True))
    return set()


def home(request):
    featured = Property.objects.filter(is_approved=True, status='Available')[:6]
    return render(request, 'home.html', {
        'featured': featured,
        'total': Property.objects.filter(is_approved=True, status='Available').count(),
        'wishlist_ids': _wishlist_ids(request),
    })


def properties(request):
    return render(request, 'properties.html')


def property_detail(request, pk):
    p = get_object_or_404(Property, pk=pk, is_approved=True)
    user_request = None
    in_wishlist = False
    if request.user.is_authenticated:
        user_request = PurchaseRequest.objects.filter(buyer=request.user, property=p).order_by('-created_at').first()
        in_wishlist = Wishlist.objects.filter(user=request.user, property=p).exists()
    return render(request, 'property_detail.html', {
        'p': p,
        'user_request': user_request,
        'in_wishlist': in_wishlist,
    })


def api_properties(request):
    qs = Property.objects.filter(is_approved=True, status='Available')
    q = request.GET.get('q', '').strip()
    city = request.GET.get('city', '')
    mode = request.GET.get('mode', '')
    typ = request.GET.get('type', '')
    ordering = request.GET.get('sort', 'latest')

    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(city__icontains=q) | Q(description__icontains=q))
    if city:
        qs = qs.filter(city__iexact=city)
    if mode:
        qs = qs.filter(listing_type=mode)
    if typ:
        qs = qs.filter(property_type=typ)

    qs = qs.order_by('price' if ordering == 'low' else '-price' if ordering == 'high' else '-created_at')
    count = qs.count()
    page = max(int(request.GET.get('page', 1)), 1)
    start = (page - 1) * 12
    w_ids = _wishlist_ids(request)

    results = [{
        'id': p.id,
        'title': p.title,
        'description': p.description,
        'property_type': p.property_type,
        'listing_type': p.listing_type,
        'status': p.status,
        'price': float(p.price),
        'city': p.city,
        'state': p.state,
        'bedrooms': p.bedrooms,
        'bathrooms': p.bathrooms,
        'area_sqft': p.area_sqft,
        'image_url': p.image_url,
        'is_wishlisted': p.id in w_ids,
        'url': f'/properties/{p.id}/',
    } for p in qs[start:start + 12]]

    return JsonResponse({'count': count, 'results': results, 'page': page, 'pages': (count + 11) // 12})


@require_POST
def api_wishlist_toggle(request):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Please login to save properties to your wishlist.'}, status=401)
    try:
        pid = json.loads(request.body).get('property_id')
    except Exception:
        return JsonResponse({'error': 'Invalid request'}, status=400)
    p = get_object_or_404(Property, pk=pid, is_approved=True)
    obj, created = Wishlist.objects.get_or_create(user=request.user, property=p)
    if not created:
        obj.delete()
    return JsonResponse({'saved': created})


@require_POST
def request_purchase(request, pk):
    if not request.user.is_authenticated:
        messages.error(request, 'Please login first to submit a purchase request.')
        return redirect('login')

    p = get_object_or_404(Property, pk=pk, is_approved=True)
    if p.status == 'Sold':
        messages.error(request, 'This property has already been marked as Sold.')
        return redirect('property_detail', pk=p.id)

    if p.owner == request.user:
        messages.error(request, 'You cannot submit a purchase request for your own property.')
        return redirect('property_detail', pk=p.id)

    existing = PurchaseRequest.objects.filter(buyer=request.user, property=p, status__in=['Pending', 'Accepted']).first()
    if existing:
        messages.info(request, f'You already have an active ({existing.status}) purchase request for this property.')
        return redirect('dashboard')

    offer_raw = request.POST.get('offer_price', '').strip()
    try:
        offer_price = float(offer_raw) if offer_raw else float(p.price)
    except ValueError:
        offer_price = float(p.price)

    PurchaseRequest.objects.create(
        buyer=request.user,
        property=p,
        offer_price=offer_price,
        phone=request.POST.get('phone', '').strip()[:30],
        message=request.POST.get('message', '').strip(),
    )
    messages.success(request, 'Purchase request submitted! Track status in your dashboard.')
    return redirect('dashboard')


@login_required
@require_POST
def handle_purchase_request(request, req_id):
    pr = get_object_or_404(PurchaseRequest, pk=req_id)
    # Allow property owner or staff/admin to manage the request
    if not (request.user.is_staff or pr.property.owner == request.user):
        messages.error(request, 'You are not authorized to manage this request.')
        return redirect('dashboard')

    action = request.POST.get('action')
    if action == 'accept':
        pr.status = 'Accepted'
        pr.save()
        if request.POST.get('mark_sold') == '1':
            pr.property.status = 'Sold'
            pr.property.save()
            messages.success(request, f'Purchase request accepted and "{pr.property.title}" marked as Sold.')
        else:
            messages.success(request, f'Purchase request from {pr.buyer.username} accepted.')
    elif action == 'reject':
        pr.status = 'Rejected'
        pr.save()
        messages.success(request, f'Purchase request from {pr.buyer.username} rejected.')
    elif action == 'mark_sold':
        pr.property.status = 'Sold'
        pr.property.save()
        messages.success(request, f'"{pr.property.title}" marked as Sold.')

    next_url = request.POST.get('next') or ('admin_dashboard' if request.user.is_staff else 'dashboard')
    return redirect(next_url)


@require_POST
def api_enquiry(request):
    """Save a property enquiry submitted from the property detail page."""
    try:
        if request.content_type == 'application/json':
            data = json.loads(request.body.decode('utf-8') or '{}')
        else:
            data = request.POST

        name = str(data.get('name', '')).strip()
        email = str(data.get('email', '')).strip()
        phone = str(data.get('phone', '')).strip()[:30]
        subject = str(data.get('subject', '')).strip()[:180]
        message = str(data.get('message', '')).strip()
        property_id = data.get('property_id')

        if not name or not email or not message:
            return JsonResponse({
                'success': False,
                'error': 'Please enter your name, email address and message.'
            }, status=400)

        try:
            validate_email(email)
        except ValidationError:
            return JsonResponse({
                'success': False,
                'error': 'Please enter a valid email address.'
            }, status=400)

        property_obj = None
        if property_id:
            property_obj = Property.objects.filter(pk=property_id, is_approved=True).first()
            if property_obj is None:
                return JsonResponse({
                    'success': False,
                    'error': 'The selected property could not be found.'
                }, status=404)

        enquiry = Enquiry.objects.create(
            user=request.user if request.user.is_authenticated else None,
            property=property_obj,
            name=name[:120],
            email=email,
            phone=phone,
            subject=subject,
            message=message,
        )

        # Email notification is optional; the enquiry is saved even if SMTP is not configured.
        if settings.EMAIL_HOST_USER:
            try:
                send_mail(
                    f'MyHomeHub enquiry: {enquiry.subject or "New message"}',
                    f'{enquiry.name}\\n{enquiry.email}\\n{enquiry.phone}\\n\\n{enquiry.message}',
                    settings.DEFAULT_FROM_EMAIL,
                    [settings.EMAIL_HOST_USER],
                    fail_silently=True,
                )
            except Exception:
                pass

        return JsonResponse({
            'success': True,
            'message': 'Enquiry submitted successfully. Thank you!'
        })
    except (ValueError, TypeError, json.JSONDecodeError):
        return JsonResponse({
            'success': False,
            'error': 'Invalid enquiry details. Please try again.'
        }, status=400)


def contact(request):
    """Handle the public Contact MyHomeHub form."""
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()[:30]
        subject = request.POST.get('subject', '').strip()[:180]
        message = request.POST.get('message', '').strip()

        if not name or not email or not message:
            messages.error(request, 'Please enter your name, a valid email address and your message.')
            return redirect('contact')

        try:
            validate_email(email)
        except ValidationError:
            messages.error(request, 'Please enter a valid email address.')
            return redirect('contact')

        enquiry = Enquiry.objects.create(
            user=request.user if request.user.is_authenticated else None,
            name=name[:120],
            email=email,
            phone=phone,
            subject=subject,
            message=message,
        )

        if settings.EMAIL_HOST_USER:
            try:
                send_mail(
                    f'MyHomeHub contact message: {enquiry.subject or "New message"}',
                    f'{enquiry.name}\\n{enquiry.email}\\n{enquiry.phone}\\n\\n{enquiry.message}',
                    settings.DEFAULT_FROM_EMAIL,
                    [settings.EMAIL_HOST_USER],
                    fail_silently=True,
                )
            except Exception:
                pass

        messages.success(request, 'Your message has been submitted successfully.')
        return redirect('contact')

    return render(request, 'contact.html')


def sell_property(request):
    if request.method == 'POST':
        if not request.user.is_authenticated:
            return redirect('login')
        Property.objects.create(
            title=request.POST['title'],
            description=request.POST.get('description', ''),
            property_type=request.POST.get('property_type', 'Apartment'),
            listing_type=request.POST.get('listing_type', 'Buy'),
            price=request.POST['price'],
            city=request.POST['city'],
            state=request.POST.get('state', 'Uttar Pradesh'),
            bedrooms=request.POST.get('bedrooms') or 2,
            bathrooms=request.POST.get('bathrooms') or 2,
            area_sqft=request.POST.get('area_sqft') or 1000,
            image_url=request.POST.get('image_url', ''),
            owner=request.user,
            is_approved=False,
        )
        messages.success(request, 'Listing submitted. It will appear after admin approval.')
        return redirect('dashboard')
    return render(request, 'sell.html')


def register_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        email = request.POST['email']
        password = request.POST['password']
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
        else:
            u = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=request.POST.get('name', ''),
            )
            login(request, u)
            return redirect('dashboard')
    return render(request, 'auth.html', {'register': True})


def login_view(request):
    if request.method == 'POST':
        u = authenticate(request, username=request.POST['username'], password=request.POST['password'])
        if u:
            login(request, u)
            LoginActivity.objects.create(user=u)
            return redirect('admin_dashboard' if u.is_staff else 'dashboard')
        messages.error(request, 'Invalid username or password.')
    return render(request, 'auth.html', {'register': False})


def logout_view(request):
    logout(request)
    return redirect('home')


@login_required
def user_dashboard(request):
    my_purchase_requests = PurchaseRequest.objects.filter(buyer=request.user).select_related('property').order_by('-created_at')
    received_requests = PurchaseRequest.objects.filter(property__owner=request.user).select_related('property', 'buyer').order_by('-created_at')
    return render(request, 'dashboard.html', {
        'my_properties': Property.objects.filter(owner=request.user),
        'enquiries': Enquiry.objects.filter(user=request.user).order_by('-created_at')[:8],
        'wishlist_count': Wishlist.objects.filter(user=request.user).count(),
        'my_purchase_requests': my_purchase_requests,
        'received_requests': received_requests,
    })


@login_required
def wishlist_page(request):
    return render(request, 'wishlist.html', {
        'items': Wishlist.objects.filter(user=request.user).select_related('property'),
    })


@login_required
def user_enquiries(request):
    return render(request, 'user_enquiries.html', {
        'items': Enquiry.objects.filter(user=request.user).order_by('-created_at'),
    })


@user_passes_test(lambda u: u.is_staff, login_url='/login/')
def admin_dashboard(request):
    if request.method == 'POST':
        action = request.POST.get('action')
        pid = request.POST.get('property_id')
        if action == 'approve' and pid:
            Property.objects.filter(pk=pid).update(is_approved=True)
            messages.success(request, 'Property approved and published.')
        elif action == 'mark_sold' and pid:
            Property.objects.filter(pk=pid).update(status='Sold')
            messages.success(request, 'Property marked as Sold.')
        elif action == 'mark_available' and pid:
            Property.objects.filter(pk=pid).update(status='Available')
            messages.success(request, 'Property marked as Available.')

    return render(request, 'admin_dashboard.html', {
        'properties': Property.objects.order_by('-created_at')[:15],
        'pending': Property.objects.filter(is_approved=False).count(),
        'users': User.objects.count(),
        'enquiries': Enquiry.objects.count(),
        'total': Property.objects.count(),
        'sold_total': Property.objects.filter(status='Sold').count(),
        'available_total': Property.objects.filter(status='Available', is_approved=True).count(),
        'user_list': User.objects.order_by('-date_joined')[:50],
        'login_activities': LoginActivity.objects.select_related('user').order_by('-logged_in_at')[:30],
        'messages_list': Enquiry.objects.order_by('-created_at')[:12],
        'purchase_requests': PurchaseRequest.objects.select_related('property', 'buyer').order_by('-created_at')[:20],
        'pending_purchases': PurchaseRequest.objects.filter(status='Pending').count(),
    })
