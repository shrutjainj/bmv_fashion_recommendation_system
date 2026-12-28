
from decimal import Decimal

from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.db import transaction

from .models import (
    Clothing,
    UserProfile,
    Order,
    RecommendationHistory,
    UserInteraction,
    Wishlist,
)

from .recommendation import recommend_outfits
from .llm_recommendation import get_llm_recommendations


# =========================================================
# BASIC RECOMMENDATION API
# =========================================================

def get_recommendations(request, user_id):

    try:
        user = UserProfile.objects.get(pk=user_id)

    except UserProfile.DoesNotExist:
        return JsonResponse(
            {"error": "User not found"},
            status=404,
        )

    recommendations = recommend_outfits(user)

    return JsonResponse({
        "user": user.name,
        "recommendations": recommendations,
    })


# =========================================================
# PROFILE BASED RECOMMENDATION PAGE
# =========================================================

def recommendation_page(request):

    if request.method == "POST":

        name = request.POST.get("name", "").strip()
        height = request.POST.get("height", "").strip()
        skin_tone = request.POST.get("skin_tone", "").strip()
        body_shape = request.POST.get("body_shape", "").strip()
        shirt_style = request.POST.get("shirt_style", "").strip()
        pant_style = request.POST.get("pant_style", "").strip()
        occasion = request.POST.get("occasion", "").strip()

        user = UserProfile.objects.create(
            name=name,
            height=height,
            skin_tone=skin_tone,
            body_shape=body_shape,
            shirt_style=shirt_style,
            pant_style=pant_style,
            occasion=occasion,
        )

        request.session["profile_id"] = user.pk

        recommendations = recommend_outfits(user)

        return render(
            request,
            "recommend/results.html",
            {
                "user": user,
                "recommendations": recommendations,
            },
        )

    return render(
        request,
        "recommend/recommendation.html",
    )


# =========================================================
# SHOP HOME
# =========================================================

def shop_home(request):

    products = Clothing.objects.filter(
        stock__gt=0
    ).order_by("name")

    return render(
        request,
        "recommend/shop_home.html",
        {
            "products": products,
        },
    )


# =========================================================
# JSON SAFE CONVERTER
# =========================================================

def make_json_safe_value(value):

    if isinstance(value, Clothing):

        return {
            "id": value.pk,
            "name": value.name,
            "category": value.category,
            "pant_type": value.pant_type,
            "color": value.color,
            "color_family": value.color_family,
            "style": value.style,
            "fit": value.fit,
            "suitable_skin_tone": value.suitable_skin_tone,
            "suitable_body_shape": value.suitable_body_shape,
            "occasions": list(
                value.occasions.values_list("name", flat=True)
            ),
            "season": value.season,
            "price": str(value.price),
            "stock": value.stock,
            "suitable_height": value.suitable_height,
            "image": value.image.url if value.image else "",
        }

    if isinstance(value, Decimal):
        return str(value)

    if isinstance(value, dict):

        return {
            str(key): make_json_safe_value(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):

        return [
            make_json_safe_value(item)
            for item in value
        ]

    if isinstance(value, (str, int, float, bool)) or value is None:
        return value

    return str(value)


def make_json_safe_recommendations(outfits):

    return make_json_safe_value(outfits)


# =========================================================
# AI / LLM RECOMMENDATION
# =========================================================

def llm_recommendation_page(request):

    if request.method == "POST":

        user_request = request.POST.get(
            "user_request",
            "",
        ).strip()

        profile_id = request.POST.get(
            "profile_id",
            "",
        ).strip()

        profile = None

        if profile_id:

            try:
                profile = UserProfile.objects.get(
                    pk=int(profile_id)
                )

                request.session["profile_id"] = profile.pk

            except (
                UserProfile.DoesNotExist,
                ValueError,
                TypeError,
            ):
                profile = None

        result = get_llm_recommendations(
            user_request=user_request,
            profile=profile,
        )

        preferences = result.get("preferences", {})
        outfits = result.get("recommendations", [])

        safe_outfits = make_json_safe_recommendations(
            outfits
        )

        RecommendationHistory.objects.create(
            user_request=user_request,
            preferences=preferences,
            recommendations=safe_outfits,
        )

        return render(
            request,
            "recommend/llm_recommendation.html",
            {
                "user_request": user_request,
                "preferences": preferences,
                "outfits": outfits,
                "message": result.get("message", ""),
            },
        )

    return render(
        request,
        "recommend/llm_recommendation.html",
        {
            "user_request": "",
            "preferences": {},
            "outfits": [],
            "message": "",
        },
    )


# =========================================================
# RECOMMENDATION HISTORY
# =========================================================

def recommendation_history(request):

    histories = RecommendationHistory.objects.all()

    return render(
        request,
        "recommend/recommendation_history.html",
        {
            "histories": histories,
        },
    )


def recommendation_history_detail(request, history_id):

    history = get_object_or_404(
        RecommendationHistory,
        pk=history_id,
    )

    return render(
        request,
        "recommend/recommendation_history_detail.html",
        {
            "history": history,
        },
    )


# =========================================================
# OUTFIT DETAIL
# =========================================================

def outfit_detail(request, shirt_id, pant_id):

    shirt = get_object_or_404(
        Clothing,
        pk=shirt_id,
        category="shirt",
    )

    pant = get_object_or_404(
        Clothing,
        pk=pant_id,
        category="pant",
    )

    total_price = shirt.price + pant.price

    profile_id = request.session.get("profile_id")

    if profile_id:

        try:
            user = UserProfile.objects.get(pk=profile_id)

            UserInteraction.objects.create(
                user=user,
                clothing=shirt,
                interaction_type="view",
            )

            UserInteraction.objects.create(
                user=user,
                clothing=pant,
                interaction_type="view",
            )

        except UserProfile.DoesNotExist:
            pass

    return render(
        request,
        "recommend/outfit_detail.html",
        {
            "shirt": shirt,
            "pant": pant,
            "total_price": total_price,
        },
    )


# =========================================================
# ADD OUTFIT TO CART
# =========================================================

def add_to_cart(request, shirt_id, pant_id):

    shirt = get_object_or_404(
        Clothing,
        pk=shirt_id,
        category="shirt",
    )

    pant = get_object_or_404(
        Clothing,
        pk=pant_id,
        category="pant",
    )

    if request.method != "POST":
        return redirect("cart_page")

    if shirt.stock <= 0 or pant.stock <= 0:
        return redirect("cart_page")

    cart = request.session.get("cart", [])

    if not isinstance(cart, list):
        cart = []

    existing_item = None

    for item in cart:

        if (
            str(item.get("shirt_id")) == str(shirt.pk)
            and str(item.get("pant_id")) == str(pant.pk)
        ):
            existing_item = item
            break

    if existing_item:

        try:
            quantity = int(existing_item.get("quantity", 1))
        except (ValueError, TypeError):
            quantity = 1

        max_stock = min(shirt.stock, pant.stock)

        if quantity < max_stock:
            existing_item["quantity"] = quantity + 1

    else:

        cart.append({
            "shirt_id": shirt.pk,
            "pant_id": pant.pk,
            "shirt_name": shirt.name,
            "pant_name": pant.name,
            "shirt_price": str(shirt.price),
            "pant_price": str(pant.price),
            "quantity": 1,
        })

    request.session["cart"] = cart
    request.session.modified = True

    return redirect("cart_page")


# =========================================================
# CART PAGE
# =========================================================

def cart_page(request):

    cart = request.session.get("cart", [])

    if not isinstance(cart, list):
        cart = []

    cart_items = []
    total_amount = Decimal("0.00")

    for index, item in enumerate(cart):

        try:
            shirt = Clothing.objects.get(
                pk=item["shirt_id"],
                category="shirt",
            )

            pant = Clothing.objects.get(
                pk=item["pant_id"],
                category="pant",
            )

            quantity = int(item.get("quantity", 1))

            if quantity <= 0:
                continue

        except (
            Clothing.DoesNotExist,
            KeyError,
            ValueError,
            TypeError,
        ):
            continue

        outfit_price = shirt.price + pant.price
        item_total = outfit_price * quantity

        total_amount += item_total

        cart_items.append({
            "index": index,
            "shirt": shirt,
            "pant": pant,
            "quantity": quantity,
            "shirt_price": shirt.price,
            "pant_price": pant.price,
            "outfit_price": outfit_price,
            "item_total": item_total,
        })

    context = {
        "cart_items": cart_items,
        "total_amount": total_amount,
        "cart_count": sum(
            item["quantity"] for item in cart_items
        ),
    }

    return render(
        request,
        "recommend/cart.html",
        context,
    )


# =========================================================
# REMOVE FROM CART
# =========================================================

def remove_from_cart(request, index):

    if request.method != "POST":
        return redirect("cart_page")

    cart = request.session.get("cart", [])

    if isinstance(cart, list) and 0 <= index < len(cart):

        cart.pop(index)

        request.session["cart"] = cart
        request.session.modified = True

    return redirect("cart_page")


# =========================================================
# UPDATE CART QUANTITY
# =========================================================

def update_cart_quantity(request, index, action):

    if request.method != "POST":
        return redirect("cart_page")

    cart = request.session.get("cart", [])

    if not isinstance(cart, list):
        return redirect("cart_page")

    if index < 0 or index >= len(cart):
        return redirect("cart_page")

    item = cart[index]

    try:
        shirt = Clothing.objects.get(
            pk=item["shirt_id"],
            category="shirt",
        )

        pant = Clothing.objects.get(
            pk=item["pant_id"],
            category="pant",
        )

        quantity = int(item.get("quantity", 1))

    except (
        Clothing.DoesNotExist,
        KeyError,
        ValueError,
        TypeError,
    ):

        cart.pop(index)

        request.session["cart"] = cart
        request.session.modified = True

        return redirect("cart_page")

    if action == "increase":

        max_stock = min(shirt.stock, pant.stock)

        if quantity < max_stock:
            quantity += 1

    elif action == "decrease":

        quantity -= 1

        if quantity <= 0:

            cart.pop(index)

            request.session["cart"] = cart
            request.session.modified = True

            return redirect("cart_page")

    else:
        return redirect("cart_page")

    item["quantity"] = quantity

    cart[index] = item

    request.session["cart"] = cart
    request.session.modified = True

    return redirect("cart_page")


# =========================================================
# CHECKOUT
# =========================================================

@transaction.atomic
def checkout(request):

    cart = request.session.get("cart", [])

    if not isinstance(cart, list) or not cart:
        return redirect("cart_page")

    # Collect product IDs
    product_ids = set()

    for item in cart:

        try:
            product_ids.add(int(item["shirt_id"]))
            product_ids.add(int(item["pant_id"]))

        except (KeyError, ValueError, TypeError):
            return redirect("cart_page")

    # Fetch products
    products = {
        product.pk: product
        for product in Clothing.objects.select_for_update().filter(
            pk__in=product_ids
        ).order_by("pk")
    }

    total = Decimal("0.00")
    order_items = []
    required_stock = {}

    # Calculate final amount using database prices
    for item in cart:

        try:
            shirt_id = int(item["shirt_id"])
            pant_id = int(item["pant_id"])
            quantity = int(item.get("quantity", 1))

        except (KeyError, ValueError, TypeError):
            return redirect("cart_page")

        shirt = products.get(shirt_id)
        pant = products.get(pant_id)

        if (
            not shirt
            or not pant
            or shirt.category != "shirt"
            or pant.category != "pant"
            or quantity <= 0
        ):
            return redirect("cart_page")

        required_stock[shirt_id] = (
            required_stock.get(shirt_id, 0) + quantity
        )

        required_stock[pant_id] = (
            required_stock.get(pant_id, 0) + quantity
        )

        outfit_total = (
            shirt.price + pant.price
        ) * quantity

        total += outfit_total

        order_items.append({
            "shirt_id": shirt.pk,
            "pant_id": pant.pk,
            "shirt_name": shirt.name,
            "pant_name": pant.name,
            "shirt_price": str(shirt.price),
            "pant_price": str(pant.price),
            "quantity": quantity,
            "total": str(outfit_total),
        })

    if request.method == "POST":

        customer_name = request.POST.get(
            "customer_name", ""
        ).strip()

        mobile = request.POST.get(
            "mobile", ""
        ).strip()

        address = request.POST.get(
            "address", ""
        ).strip()

        if not customer_name or not mobile or not address:

            return render(
                request,
                "recommend/checkout.html",
                {
                    "cart": cart,
                    "total": total,
                    "error": "Please fill all details.",
                },
            )

        # Check stock for all products
        for product_id, quantity in required_stock.items():

            product = products[product_id]

            if product.stock < quantity:

                return render(
                    request,
                    "recommend/checkout.html",
                    {
                        "cart": cart,
                        "total": total,
                        "error": (
                            f"Insufficient stock for {product.name}. "
                            f"Available: {product.stock}"
                        ),
                    },
                )

        # Create order
        order = Order.objects.create(
            customer_name=customer_name,
            mobile=mobile,
            address=address,
            total_amount=total,
            items=order_items,
            status="Pending",
        )

        # Reduce stock according to quantity
        for product_id, quantity in required_stock.items():

            product = products[product_id]
            product.stock -= quantity

            product.save(
                update_fields=["stock"]
            )

        # Clear cart
        request.session["cart"] = []
        request.session.modified = True

        return render(
            request,
            "recommend/order_success.html",
            {
                "order": order,
            },
        )

    return render(
        request,
        "recommend/checkout.html",
        {
            "cart": cart,
            "total": total,
        },
    )


# =========================================================
# TRACK USER INTERACTION
# =========================================================

def track_interaction(request, clothing_id, interaction_type):

    if request.method != "POST":

        return JsonResponse(
            {"error": "POST request required"},
            status=405,
        )

    profile_id = request.session.get("profile_id")

    if not profile_id:

        return JsonResponse(
            {
                "error": "No user profile found",
                "message": "Please select a profile first.",
            },
            status=400,
        )

    try:
        user = UserProfile.objects.get(
            pk=profile_id
        )

    except UserProfile.DoesNotExist:

        return JsonResponse(
            {"error": "User profile not found"},
            status=404,
        )

    if interaction_type not in ["view", "like", "dislike"]:

        return JsonResponse(
            {"error": "Invalid interaction type"},
            status=400,
        )

    try:
        clothing = Clothing.objects.get(
            pk=clothing_id
        )

    except Clothing.DoesNotExist:

        return JsonResponse(
            {"error": "Clothing item not found"},
            status=404,
        )

    UserInteraction.objects.create(
        user=user,
        clothing=clothing,
        interaction_type=interaction_type,
    )

    return JsonResponse({
        "success": True,
        "message": f"{interaction_type.capitalize()} recorded",
        "clothing_id": clothing.pk,
        "interaction_type": interaction_type,
    })


# =========================================================
# ADD TO WISHLIST
# =========================================================

def add_to_wishlist(request, clothing_id):

    if request.method != "POST":

        return redirect("recommendation_page")

    profile_id = request.session.get("profile_id")

    if not profile_id:
        return redirect("llm_recommendation")

    try:
        user = UserProfile.objects.get(
            pk=profile_id
        )

    except UserProfile.DoesNotExist:
        return redirect("llm_recommendation")

    clothing = get_object_or_404(
        Clothing,
        pk=clothing_id,
    )

    Wishlist.objects.get_or_create(
        user=user,
        clothing=clothing,
    )

    return redirect(
        request.META.get(
            "HTTP_REFERER",
            "recommendation_page",
        )
    )


# =========================================================
# WISHLIST PAGE
# =========================================================

def wishlist_page(request):

    profile_id = request.session.get("profile_id")

    if not profile_id:

        return render(
            request,
            "recommend/wishlist.html",
            {
                "wishlist_items": [],
                "message": "Please select a profile first.",
            },
        )

    try:
        user = UserProfile.objects.get(
            pk=profile_id
        )

    except UserProfile.DoesNotExist:

        return render(
            request,
            "recommend/wishlist.html",
            {
                "wishlist_items": [],
                "message": "User profile not found.",
            },
        )

    wishlist_items = Wishlist.objects.filter(
        user=user
    ).select_related("clothing")

    return render(
        request,
        "recommend/wishlist.html",
        {
            "wishlist_items": wishlist_items,
            "user": user,
        },
    )


# =========================================================
# REMOVE FROM WISHLIST
# =========================================================

def remove_from_wishlist(request, clothing_id):

    if request.method != "POST":

        return JsonResponse(
            {"error": "POST request required"},
            status=405,
        )

    profile_id = request.session.get("profile_id")

    if not profile_id:

        return JsonResponse(
            {
                "error": "No user profile found",
                "message": "Please select a profile first.",
            },
            status=400,
        )

    try:
        user = UserProfile.objects.get(
            pk=profile_id
        )

    except UserProfile.DoesNotExist:

        return JsonResponse(
            {"error": "User profile not found"},
            status=404,
        )

    deleted_count, _ = Wishlist.objects.filter(
        user=user,
        clothing_id=clothing_id,
    ).delete()

    return JsonResponse({
        "success": True,
        "removed": deleted_count > 0,
        "message": (
            "Removed from wishlist"
            if deleted_count
            else "Item was not in wishlist"
        ),
        "clothing_id": clothing_id,
    })