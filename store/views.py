import uuid
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db.models import Sum, Count, Q
from django.http import JsonResponse
from .models import Category, Product, Cart, CartItem, Order, OrderItem, Payment, Notification
from .forms import ProductForm

def is_admin(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)

def get_or_create_cart(request):
    if request.user.is_authenticated:
        cart, created = Cart.objects.get_or_create(user=request.user)
    else:
        if not request.session.session_key:
            request.session.create()
        session_id = request.session.session_key
        cart, created = Cart.objects.get_or_create(session_id=session_id)
    return cart

def index(request):
    query = request.GET.get('q', '')
    category_slug = request.GET.get('category', '')
    sort_by = request.GET.get('sort', 'newest')

    products = Product.objects.all()
    categories = Category.objects.all()

    if query:
        products = products.filter(Q(name__icontains=query) | Q(description__icontains=query))

    if category_slug:
        products = products.filter(category__slug=category_slug)

    if sort_by == 'price_low':
        products = products.order_by('price')
    elif sort_by == 'price_high':
        products = products.order_by('-price')
    else:
        products = products.order_by('-created_at')

    featured_products = Product.objects.filter(is_featured=True)[:4]

    context = {
        'products': products,
        'categories': categories,
        'selected_category': category_slug,
        'search_query': query,
        'sort_by': sort_by,
        'featured_products': featured_products,
    }
    return render(request, 'store/index.html', context)

def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    related_products = Product.objects.filter(category=product.category).exclude(pk=pk)[:4]
    sizes_list = [s.strip() for s in product.sizes.split(',')] if product.sizes else ['S', 'M', 'L', 'XL']
    
    return render(request, 'store/product_detail.html', {
        'product': product,
        'related_products': related_products,
        'sizes_list': sizes_list
    })

def add_to_cart(request, pk):
    product = get_object_or_404(Product, pk=pk)
    cart = get_or_create_cart(request)
    size = request.POST.get('size', 'M')
    quantity = int(request.POST.get('quantity', 1))

    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        selected_size=size,
        defaults={'quantity': quantity}
    )

    if not created:
        cart_item.quantity += quantity
        cart_item.save()

    messages.success(request, f'Added "{product.name}" ({size}) to your shopping cart!')
    return redirect('cart')

def cart_view(request):
    cart = get_or_create_cart(request)
    cart_items = cart.items.select_related('product').all()
    subtotal = cart.get_total_price()
    shipping = 15.00 if subtotal > 0 else 0.00
    grand_total = float(subtotal) + shipping

    return render(request, 'store/cart.html', {
        'cart': cart,
        'cart_items': cart_items,
        'subtotal': subtotal,
        'shipping': shipping,
        'grand_total': grand_total
    })

def update_cart_item(request, item_id):
    cart_item = get_object_or_404(CartItem, id=item_id)
    action = request.POST.get('action')
    if action == 'increase':
        cart_item.quantity += 1
        cart_item.save()
    elif action == 'decrease':
        if cart_item.quantity > 1:
            cart_item.quantity -= 1
            cart_item.save()
        else:
            cart_item.delete()
    elif action == 'remove':
        cart_item.delete()
    return redirect('cart')

@login_required
def checkout(request):
    cart = get_or_create_cart(request)
    cart_items = cart.items.all()
    if not cart_items.exists():
        messages.warning(request, 'Your cart is currently empty!')
        return redirect('index')

    subtotal = cart.get_total_price()
    shipping = 15.00
    grand_total = float(subtotal) + shipping

    return render(request, 'store/checkout.html', {
        'cart': cart,
        'cart_items': cart_items,
        'subtotal': subtotal,
        'shipping': shipping,
        'grand_total': grand_total
    })

@login_required
def process_payment(request):
    if request.method == 'POST':
        cart = get_or_create_cart(request)
        cart_items = cart.items.all()
        if not cart_items.exists():
            return redirect('index')

        full_name = request.POST.get('full_name')
        email = request.POST.get('email')
        address = request.POST.get('address')
        city = request.POST.get('city')
        postal_code = request.POST.get('postal_code')
        payment_method = request.POST.get('payment_method', 'Card')

        subtotal = cart.get_total_price()
        grand_total = float(subtotal) + 15.00

        # Create Order
        order = Order.objects.create(
            user=request.user,
            full_name=full_name,
            email=email,
            address=address,
            city=city,
            postal_code=postal_code,
            total_amount=grand_total,
            status='Pending'
        )

        # Create OrderItems & update product stock
        for item in cart_items:
            OrderItem.objects.create(
                order=order,
                product=item.product,
                price=item.product.price,
                quantity=item.quantity,
                size=item.selected_size
            )
            # Deduct stock
            if item.product.stock >= item.quantity:
                item.product.stock -= item.quantity
                item.product.save()

        # Create Payment Record
        txn_id = f"TXN-{uuid.uuid4().hex[:10].upper()}"
        Payment.objects.create(
            order=order,
            transaction_id=txn_id,
            payment_method=payment_method,
            amount=grand_total,
            is_paid=True
        )

        # Create Notification
        Notification.objects.create(
            user=request.user,
            message=f"Order #{order.order_id[:8]} placed successfully! Transaction ID: {txn_id}"
        )

        # Clear cart
        cart_items.delete()

        messages.success(request, f"Payment successful! Order #{order.order_id[:8]} has been placed.")
        return redirect('order_detail', order_id=order.order_id)

    return redirect('checkout')

@login_required
def order_history(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'store/order_history.html', {'orders': orders})

@login_required
def order_detail(request, order_id):
    order = get_object_or_404(Order, order_id=order_id, user=request.user)
    return render(request, 'store/order_detail.html', {'order': order})

def user_register(request):
    if request.method == 'POST':
        u_name = request.POST.get('username')
        email = request.POST.get('email')
        pass1 = request.POST.get('password')
        pass2 = request.POST.get('confirm_password')

        if pass1 != pass2:
            messages.error(request, 'Passwords do not match.')
            return redirect('register')

        if User.objects.filter(username=u_name).exists():
            messages.error(request, 'Username already taken.')
            return redirect('register')

        user = User.objects.create_user(username=u_name, email=email, password=pass1)
        login(request, user)
        messages.success(request, f'Welcome to Clothify, {user.username}!')
        return redirect('index')

    return render(request, 'store/register.html')

def user_login(request):
    if request.method == 'POST':
        u_name = request.POST.get('username')
        pass1 = request.POST.get('password')
        user = authenticate(request, username=u_name, password=pass1)
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {user.username}!')
            return redirect('index')
        else:
            messages.error(request, 'Invalid username or password.')
    return render(request, 'store/login.html')

def demo_login(request, role):
    if role == 'admin':
        admin_user, created = User.objects.get_or_create(username='admin', defaults={'email': 'admin@clothify.com', 'is_staff': True, 'is_superuser': True})
        if created:
            admin_user.set_password('admin123')
            admin_user.save()
        login(request, admin_user)
        messages.success(request, 'Logged in as Admin (Alan Jose P - Demo Administrator)')
        return redirect('admin_dashboard')
    else:
        customer, created = User.objects.get_or_create(username='customer_demo', defaults={'email': 'customer@clothify.com'})
        if created:
            customer.set_password('demo123')
            customer.save()
        login(request, customer)
        messages.success(request, 'Logged in as Demo Customer')
        return redirect('index')

@login_required
def user_logout(request):
    logout(request)
    messages.info(request, 'Logged out successfully.')
    return redirect('index')

# --- ADMIN DASHBOARD & MODULES ---

@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    total_sales = Order.objects.aggregate(Sum('total_amount'))['total_amount__sum'] or 0
    total_orders = Order.objects.count()
    total_products = Product.objects.count()
    low_stock = Product.objects.filter(stock__lt=5).count()

    recent_orders = Order.objects.all().order_by('-created_at')[:10]
    
    # Category sales summary
    category_summary = Product.objects.values('category__name').annotate(count=Count('id'))

    context = {
        'total_sales': total_sales,
        'total_orders': total_orders,
        'total_products': total_products,
        'low_stock': low_stock,
        'recent_orders': recent_orders,
        'category_summary': category_summary,
    }
    return render(request, 'store/admin_dashboard.html', context)

@login_required
@user_passes_test(is_admin)
def admin_products(request):
    products = Product.objects.all().order_by('-created_at')
    return render(request, 'store/admin_products.html', {'products': products})

@login_required
@user_passes_test(is_admin)
def product_create(request):
    if request.method == 'POST':
        form = ProductForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Product added successfully!')
            return redirect('admin_products')
    else:
        form = ProductForm()
    return render(request, 'store/product_form.html', {'form': form, 'title': 'Add New Clothing Item'})

@login_required
@user_passes_test(is_admin)
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        form = ProductForm(request.POST, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, f'Updated product "{product.name}"!')
            return redirect('admin_products')
    else:
        form = ProductForm(instance=product)
    return render(request, 'store/product_form.html', {'form': form, 'title': f'Edit Product - {product.name}'})

@login_required
@user_passes_test(is_admin)
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        name = product.name
        product.delete()
        messages.success(request, f'Deleted product "{name}".')
        return redirect('admin_products')
    return render(request, 'store/product_confirm_delete.html', {'product': product})

@login_required
@user_passes_test(is_admin)
def update_order_status(request, order_id):
    order = get_object_or_404(Order, order_id=order_id)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        order.status = new_status
        order.save()

        # Send notification to user
        Notification.objects.create(
            user=order.user,
            message=f"Order #{order.order_id[:8]} status updated to: {new_status}"
        )
        messages.success(request, f"Order #{order.order_id[:8]} status set to {new_status}")
    return redirect('admin_dashboard')
