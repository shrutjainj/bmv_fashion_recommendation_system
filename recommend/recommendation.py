import numpy as np
import pandas as pd

from .models import Clothing, OutfitCombination


def get_height_category(height):
    if height < 5.5:
        return "short"
    elif height < 5.9:
        return "medium"
    return "tall"


COLOR_COMPATIBILITY = {
    "warm": {
        "olive": 100, "cream": 95, "beige": 90,
        "brown": 90, "navy": 80, "white": 75,
        "black": 70, "grey": 65
    },
    "cool": {
        "navy": 100, "blue": 95, "grey": 90,
        "lavender": 90, "white": 85, "black": 80,
        "beige": 60, "olive": 55
    },
    "neutral": {
        "white": 100, "navy": 95, "black": 90,
        "olive": 90, "grey": 85, "beige": 85,
        "blue": 80, "brown": 75
    }
}


BODY_SHAPE_FIT = {
    "rectangle": {
        "slim": 90, "regular": 100,
        "oversized": 85, "straight": 90, "relaxed": 80
    },
    "triangle": {
        "slim": 60, "regular": 90,
        "oversized": 90, "straight": 85, "relaxed": 90
    },
    "oval": {
        "slim": 55, "regular": 100,
        "oversized": 65, "straight": 90, "relaxed": 90
    }
}


def get_body_shape_score(body_shape, fit):
    return BODY_SHAPE_FIT.get(body_shape, {}).get(fit, 50)


def get_combination_score(shirt_id, pant_id):
    combination = OutfitCombination.objects.filter(
        shirt_id=shirt_id,
        pant_id=pant_id
    ).first()

    return combination.score if combination else 50


def get_color_score(skin_tone, color):
    color = str(color).lower()

    return COLOR_COMPATIBILITY.get(
        skin_tone, {}
    ).get(color, 50)


def get_products_for_occasion(selected_occasion):
    return Clothing.objects.filter(
        occasions__name__iexact=selected_occasion,
        stock__gt=0
    ).distinct()


def calculate_score(user, shirt, pant):
    # Color compatibility
    shirt_color_score = get_color_score(
        user.skin_tone, shirt["color"]
    )
    pant_color_score = get_color_score(
        user.skin_tone, pant["color"]
    )

    color_score = (
        shirt_color_score * 0.7
        + pant_color_score * 0.3
    )

    # Body shape and fit
    shirt_body_score = get_body_shape_score(
        user.body_shape, shirt["fit"]
    )
    pant_body_score = get_body_shape_score(
        user.body_shape, pant["fit"]
    )

    body_score = (
        shirt_body_score * 0.6
        + pant_body_score * 0.4
    )

    if shirt["suitable_body_shape"] not in [
        user.body_shape, "all"
    ]:
        body_score *= 0.7

    if pant["suitable_body_shape"] not in [
        user.body_shape, "all"
    ]:
        body_score *= 0.7

    # Shirt style
    style_score = (
        100 if shirt["style"] == user.shirt_style else 40
    )

    # Multiple occasion matching
    selected_occasion = user.occasion.lower()
    shirt_occasions = shirt["occasion_names"]
    pant_occasions = pant["occasion_names"]

    if (
        selected_occasion in shirt_occasions
        and selected_occasion in pant_occasions
    ):
        occasion_score = 100
    elif (
        "casual" in shirt_occasions
        or "casual" in pant_occasions
    ):
        occasion_score = 60
    else:
        occasion_score = 20

    # Height compatibility
    height_category = get_height_category(user.height)

    shirt_height_match = shirt["suitable_height"] in [
        height_category, "all"
    ]
    pant_height_match = pant["suitable_height"] in [
        height_category, "all"
    ]

    if shirt_height_match and pant_height_match:
        height_score = 100
    elif shirt_height_match or pant_height_match:
        height_score = 70
    else:
        height_score = 50

    combination_score = get_combination_score(
        shirt["id"], pant["id"]
    )

    scores = np.array([
        color_score,
        body_score,
        style_score,
        occasion_score,
        combination_score,
        height_score
    ])

    weights = np.array([
        0.25, 0.20, 0.20, 0.10, 0.15, 0.10
    ])

    return round(float(np.dot(scores, weights)), 2)


def recommend_outfits(user):
    # Include selected occasion and Casual products.
    # One product may have multiple occasions.
    clothes = Clothing.objects.filter(
        stock__gt=0
    ).prefetch_related("occasions").distinct()

    rows = []

    for item in clothes:
        occasion_names = [
            occasion.name.lower()
            for occasion in item.occasions.all()
        ]

        # Keep only products suitable for the selected
        # occasion or products tagged Casual.
        if (
            user.occasion.lower() not in occasion_names
            and "casual" not in occasion_names
        ):
            continue

        rows.append({
            "id": item.pk,
            "name": item.name,
            "category": item.category,
            "color": item.color,
            "color_family": item.color_family,
            "style": item.style,
            "fit": item.fit,
            "suitable_skin_tone": item.suitable_skin_tone,
            "suitable_body_shape": item.suitable_body_shape,
            "suitable_height": item.suitable_height,
            "occasion_names": occasion_names,
            "price": float(item.price),
            "stock": item.stock,
            "pant_type": item.pant_type,
        })

    df = pd.DataFrame(rows)

    if df.empty:
        return []

    # Match the actual model values: shirt and pant
    shirts = df[df["category"] == "shirt"].copy()
    pants = df[df["category"] == "pant"].copy()

    # Match shirt style
    shirts = shirts[
        shirts["style"] == user.shirt_style
    ]

    # Current model has no separate pant-type field.
    # Apply fit matching only when the selected value
    # is also a valid Clothing fit.
    pants = pants[pants["pant_type"] == user.pant_style]

    recommendations = []

    for _, shirt in shirts.iterrows():
        for _, pant in pants.iterrows():
            score = calculate_score(user, shirt, pant)

            recommendations.append({
                "shirt": shirt["name"],
                "pant": pant["name"],
                "shirt_color": shirt["color"],
                "pant_color": pant["color"],
                "shirt_price": shirt["price"],
                "pant_price": pant["price"],
                "total_price": round(
                    shirt["price"] + pant["price"], 2
                ),
                "score": score,
            })

    recommendations.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return recommendations[:10]