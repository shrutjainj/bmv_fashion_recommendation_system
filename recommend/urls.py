from django.urls import path

from . import views


urlpatterns = [

    # =========================================================
    # Basic recommendation
    # =========================================================

    path(
        "recommend/<int:user_id>/",
        views.get_recommendations,
        name="recommend",
    ),


    # =========================================================
    # AI recommendation
    # =========================================================

    path(
        "ai-recommendation/",
        views.llm_recommendation_page,
        name="llm_recommendation",
    ),


    # =========================================================
    # User interactions
    # =========================================================

    path(
        "interaction/<int:clothing_id>/<str:interaction_type>/",
        views.track_interaction,
        name="track_interaction",
    ),


    # =========================================================
    # Recommendation history
    # =========================================================

    path(
        "history/",
        views.recommendation_history,
        name="recommendation_history",
    ),

    path(
        "history/<int:history_id>/",
        views.recommendation_history_detail,
        name="recommendation_history_detail",
    ),


    # =========================================================
    # Outfit details
    # =========================================================

    path(  # pyright: ignore[reportCallIssue]
        "outfit/<int:shirt_id>/<int:pant_id>/",
        views.outfit_detail,  # pyright: ignore[reportArgumentType]
        name="outfit_detail",
    ),


    # =========================================================
    # CART
    # =========================================================

    # Add complete outfit to cart
    path(
        "cart/add/<int:shirt_id>/<int:pant_id>/",
        views.add_to_cart,
        name="add_to_cart",
    ),

    # View cart
    path(
        "cart/",
        views.cart_page,
        name="cart_page",
    ),

    # Increase / decrease quantity
    path(
        "cart/update/<int:index>/<str:action>/",
        views.update_cart_quantity,
        name="update_cart_quantity",
    ),

    # Remove item
    path(
        "cart/remove/<int:index>/",
        views.remove_from_cart,
        name="remove_from_cart",
    ),


    # =========================================================
    # CHECKOUT
    # =========================================================

    path(
        "checkout/",
        views.checkout,
        name="checkout",
    ),


    # =========================================================
    # Old profile recommendation page
    # =========================================================

    path(
        "",
        views.recommendation_page,
        name="recommendation_page",
    ),
    path("wishlist/", views.wishlist_page, name="wishlist_page"),

    path("wishlist/add/<int:clothing_id>/", views.add_to_wishlist, name="add_to_wishlist"),

    path("wishlist/remove/<int:clothing_id>/", views.remove_from_wishlist, name="remove_from_wishlist"),
    
]