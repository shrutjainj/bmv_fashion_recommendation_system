import os
import django
from decimal import Decimal

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from recommend.models import Clothing

products = [
    # Shirts
    {"name": "White Casual Shirt", "category": "shirt", "color": "White", "style": "casual", "fit": "regular", "price": 500},
    {"name": "Black Formal Shirt", "category": "shirt", "color": "Black", "style": "formal", "fit": "regular", "price": 700},
    {"name": "Blue Oversized Shirt", "category": "shirt", "color": "Blue", "style": "casual", "fit": "oversized", "price": 650},
    {"name": "Cream Office Shirt", "category": "shirt", "color": "Cream", "style": "formal", "fit": "slim", "price": 600},
    {"name": "Green Casual Shirt", "category": "shirt", "color": "Green", "style": "casual", "fit": "relaxed", "price": 550},

    # Pants
    {"name": "Black Casual Pant", "category": "pant", "color": "Black", "style": "casual", "fit": "straight", "price": 700},
    {"name": "Blue Straight Jeans", "category": "pant", "color": "Blue", "style": "casual", "fit": "straight", "price": 900},
    {"name": "Cream Formal Pant", "category": "pant", "color": "Cream", "style": "formal", "fit": "slim", "price": 800},
    {"name": "Grey Office Pant", "category": "pant", "color": "Grey", "style": "formal", "fit": "regular", "price": 850},
    {"name": "Beige Relaxed Pant", "category": "pant", "color": "Beige", "style": "casual", "fit": "relaxed", "price": 750},
]

for product in products:
    Clothing.objects.get_or_create(
        name=product["name"],
        defaults={
            **product,
            "price": Decimal(str(product["price"])),
            "stock": 250,
        },
    )

print("Temporary shirt-pant data added successfully!")