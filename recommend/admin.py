from django.contrib import admin
from .models import UserInteraction, Wishlist

from .models import (
    Clothing,
    UserProfile,
    OutfitCombination,
    Occasion,
    Order,
    RecommendationHistory,
)


# =========================================================
# CLOTHING ADMIN
# =========================================================

@admin.register(Clothing)
class ClothingAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "name",
        "category",
        "pant_type",
        "color",
        "style",
        "fit",
        "price",
        "stock",
    )

    list_filter = (
        "category",
        "pant_type",
        "style",
        "fit",
        "color",
        "occasions",
    )

    search_fields = (
        "name",
        "color",
        "color_family",
        "style",
    )

    filter_horizontal = (
        "occasions",
    )


# =========================================================
# USER PROFILE ADMIN
# =========================================================

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "name",
        "height",
        "skin_tone",
        "body_shape",
        "shirt_style",
        "pant_style",
        "occasion",
    )

    list_filter = (
        "skin_tone",
        "body_shape",
        "shirt_style",
        "pant_style",
        "occasion",
    )

    search_fields = (
        "name",
    )


# =========================================================
# OUTFIT COMBINATION ADMIN
# =========================================================

@admin.register(OutfitCombination)
class OutfitCombinationAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "shirt",
        "pant",
        "score",
    )

    list_filter = (
        "score",
    )

    search_fields = (
        "shirt__name",
        "pant__name",
    )


# =========================================================
# OCCASION ADMIN
# =========================================================

@admin.register(Occasion)
class OccasionAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "name",
    )

    search_fields = (
        "name",
    )


# =========================================================
# ORDER ADMIN
# =========================================================

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "customer_name",
        "mobile",
        "total_amount",
        "status",
        "created_at",
    )

    list_filter = (
        "status",
        "created_at",
    )

    search_fields = (
        "customer_name",
        "mobile",
    )

    readonly_fields = (
        "created_at",
    )


# =========================================================
# RECOMMENDATION HISTORY ADMIN
# =========================================================

@admin.register(RecommendationHistory)
class RecommendationHistoryAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "short_request",
        "created_at",
    )

    list_filter = (
        "created_at",
    )

    search_fields = (
        "user_request",
    )

    readonly_fields = (
        "created_at",
    )

    def short_request(self, obj):
        return obj.user_request[:60]

    short_request.short_description = "User Request"

@admin.register(UserInteraction)
class UserInteractionAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "clothing",
        "interaction_type",
        "created_at",
    )

    list_filter = (
        "interaction_type",
        "created_at",
    )

    search_fields = (
        "user__name",
        "clothing__name",
    )

@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "clothing",
        "created_at",
    )

    list_filter = (
        "created_at",
    )

    search_fields = (
        "user__name",
        "clothing__name",
    )