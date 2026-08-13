import uuid
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from store.models import Category, Product, Order, OrderItem, Payment, Notification

class Command(BaseCommand):
    help = 'Seeds initial fashion products, categories, admin user, and demo orders into the Clothify database'

    def handle(self, *args, **options):
        self.stdout.write('Seeding Clothify store data...')

        # Create Admin user (Alan Jose P)
        admin, created = User.objects.get_or_create(username='admin', defaults={
            'email': 'alan.jose@clothify.com',
            'first_name': 'Alan Jose',
            'last_name': 'P',
            'is_staff': True,
            'is_superuser': True
        })
        if created or not admin.check_password('admin123'):
            admin.set_password('admin123')
            admin.save()
            self.stdout.write('Created superuser/admin: admin / admin123')

        # Create Customer user
        customer, created = User.objects.get_or_create(username='customer_demo', defaults={
            'email': 'customer@clothify.com',
            'first_name': 'Demo',
            'last_name': 'Customer'
        })
        if created:
            customer.set_password('demo123')
            customer.save()

        # Categories
        cat_data = [
            ('Men Fashion', 'men', 'Apparel for men'),
            ('Women Fashion', 'women', 'Trendy women collection'),
            ('Footwear', 'footwear', 'Sneakers, boots, and casual shoes'),
            ('Accessories', 'accessories', 'Watches, bags, and sunglasses'),
            ('Streetwear', 'streetwear', 'Urban streetwear clothing'),
        ]

        categories = {}
        for name, slug, desc in cat_data:
            c, _ = Category.objects.get_or_create(slug=slug, defaults={'name': name, 'description': desc})
            categories[slug] = c

        # Sample Products with high quality unsplash clothing images
        products_data = [
            {
                'name': 'Vintage Oversized Denim Jacket',
                'category': categories['men'],
                'price': 89.99,
                'stock': 12,
                'description': 'Classic washed blue oversized denim jacket crafted from 100% premium cotton denim.',
                'image_url': 'https://images.unsplash.com/photo-1576995853123-5a10305d93c0?w=800',
                'is_featured': True,
                'sizes': 'S, M, L, XL'
            },
            {
                'name': 'Minimalist Neutral Trench Coat',
                'category': categories['women'],
                'price': 149.50,
                'stock': 8,
                'description': 'Elegant beige long trench coat with waist tie belt and storm flap detail.',
                'image_url': 'https://images.unsplash.com/photo-1544441893-675973e31985?w=800',
                'is_featured': True,
                'sizes': 'XS, S, M, L'
            },
            {
                'name': 'Urban Retro Leather Sneakers',
                'category': categories['footwear'],
                'price': 119.00,
                'stock': 15,
                'description': 'Low-top retro leather sneakers with cushioned insoles and textured rubber soles.',
                'image_url': 'https://images.unsplash.com/photo-1552346154-21d32810aba3?w=800',
                'is_featured': True,
                'sizes': 'US 8, US 9, US 10, US 11'
            },
            {
                'name': 'Luxury Chronograph Leather Watch',
                'category': categories['accessories'],
                'price': 199.99,
                'stock': 4,
                'description': 'Sleek black dial chronograph watch with genuine Italian leather strap.',
                'image_url': 'https://images.unsplash.com/photo-1524805444758-089113d48a6d?w=800',
                'is_featured': True,
                'sizes': 'One Size'
            },
            {
                'name': 'Heavyweight Graphic Streetwear Hoodie',
                'category': categories['streetwear'],
                'price': 69.99,
                'stock': 20,
                'description': '400GSM fleece cotton hoodie featuring custom back print artwork and kangaroo pocket.',
                'image_url': 'https://images.unsplash.com/photo-1556905055-8f358a7a47b2?w=800',
                'is_featured': False,
                'sizes': 'S, M, L, XL, XXL'
            },
            {
                'name': 'Pleated High-Waisted Midi Skirt',
                'category': categories['women'],
                'price': 54.99,
                'stock': 10,
                'description': 'Flowy pleated midi skirt in emerald green with elastic waist band.',
                'image_url': 'https://images.unsplash.com/photo-1583496661160-fb5886a0aaaa?w=800',
                'is_featured': False,
                'sizes': 'S, M, L'
            },
        ]

        created_prods = []
        for item in products_data:
            p, _ = Product.objects.get_or_create(name=item['name'], defaults=item)
            created_prods.append(p)

        # Create a sample order for Customer
        if created_prods and not Order.objects.filter(user=customer).exists():
            order = Order.objects.create(
                user=customer,
                full_name='Alan Jose P',
                email='alan.jose@clothify.com',
                address='123 Fashion Avenue',
                city='Kochi',
                postal_code='682001',
                total_amount=208.99,
                status='Processing'
            )
            OrderItem.objects.create(order=order, product=created_prods[0], price=created_prods[0].price, quantity=1, size='L')
            OrderItem.objects.create(order=order, product=created_prods[2], price=created_prods[2].price, quantity=1, size='US 10')
            
            txn_id = f"TXN-{uuid.uuid4().hex[:10].upper()}"
            Payment.objects.create(order=order, transaction_id=txn_id, payment_method='Card', amount=208.99, is_paid=True)
            Notification.objects.create(user=customer, message=f"Order #{str(order.order_id)[:8]} confirmed and in processing.")

        self.stdout.write(self.style.SUCCESS('Successfully seeded Clothify database!'))
