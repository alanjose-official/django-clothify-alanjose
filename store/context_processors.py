from .models import Cart, Notification

def cart_context(request):
    cart_count = 0
    notifications = []
    if request.user.is_authenticated:
        cart = Cart.objects.filter(user=request.user).first()
        if cart:
            cart_count = cart.get_total_items()
        notifications = Notification.objects.filter(user=request.user, is_read=False).order_by('-created_at')[:5]
    else:
        session_key = request.session.session_key
        if session_key:
            cart = Cart.objects.filter(session_id=session_key).first()
            if cart:
                cart_count = cart.get_total_items()
    return {
        'global_cart_count': cart_count,
        'global_notifications': notifications
    }
