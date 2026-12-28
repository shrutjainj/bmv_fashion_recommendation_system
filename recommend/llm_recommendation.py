from typing import Any, Dict, List, Optional

import pandas as pd

from .models import Clothing, UserProfile

from .llm_service import (
    extract_preferences,
    rank_color_combinations,
    safe_float,
    safe_string,
)

from .personalization import calculate_personalization_score


# ============================================================
# Convert Clothing object to dictionary
# ============================================================

def clothing_to_dict(item: Clothing) -> Dict[str, Any]:
    """
    Convert Django Clothing object into a normal Python dictionary.
    """

    return {
        "id": item.pk,
        "name": item.name,
        "category": item.category,
        "pant_type": item.pant_type,
        "color": item.color,
        "color_family": item.color_family,
        "style": item.style,
        "fit": item.fit,
        "suitable_skin_tone": item.suitable_skin_tone,
        "suitable_body_shape": item.suitable_body_shape,
        "season": item.season,
        "price": float(item.price),
        "stock": item.stock,
        "suitable_height": item.suitable_height,
    }


# ============================================================
# Profile data
# ============================================================

def get_profile_data(
    profile: Optional[UserProfile],
) -> Dict[str, Any]:

    if profile is None:
        return {}

    return {
        "name": profile.name,
        "height": profile.height,
        "skin_tone": profile.skin_tone,
        "body_shape": profile.body_shape,
        "shirt_style": profile.shirt_style,
        "pant_style": profile.pant_style,
        "occasion": profile.occasion,
    }


# ============================================================
# Main recommendation function
# ============================================================

def get_llm_recommendations(
    user_request: str,
    profile: Optional[UserProfile] = None,
) -> Dict[str, Any]:

    # --------------------------------------------------------
    # 1. Clean user request
    # --------------------------------------------------------

    user_request = safe_string(
        user_request,
        "Give me a good outfit."
    )

    # --------------------------------------------------------
    # 2. Profile information
    # --------------------------------------------------------

    profile_data = get_profile_data(profile)

    # --------------------------------------------------------
    # 3. Extract preferences using LLM
    # --------------------------------------------------------

    preferences = extract_preferences(
        user_request=user_request,
        profile=profile_data if profile_data else None,
    )

    if not isinstance(preferences, dict):
        preferences = {}

    # --------------------------------------------------------
    # 4. Get available clothing
    # --------------------------------------------------------

    clothing_qs = Clothing.objects.filter(
        stock__gt=0
    )

    clothing_items: List[Dict[str, Any]] = []

    for item in clothing_qs:
        clothing_items.append(
            clothing_to_dict(item)
        )

    if not clothing_items:
        return {
            "preferences": preferences,
            "recommendations": [],
            "message": "No clothing items are currently available.",
        }

    # --------------------------------------------------------
    # 5. Convert to Pandas DataFrame
    # --------------------------------------------------------

    df = pd.DataFrame(clothing_items)

    if df.empty:
        return {
            "preferences": preferences,
            "recommendations": [],
            "message": "No clothing data available.",
        }

    # --------------------------------------------------------
    # 6. Normalize preferences
    # --------------------------------------------------------

    occasion = safe_string(
        preferences.get("occasion"),
        ""
    ).lower()

    style = safe_string(
        preferences.get("style"),
        ""
    ).lower()

    preferred_fit = safe_string(
        preferences.get("preferred_fit"),
        ""
    ).lower()

    color_preference = safe_string(
        preferences.get("color_preference"),
        ""
    ).lower()

    preferred_colors = preferences.get(
        "preferred_colors",
        []
    )

    if not isinstance(preferred_colors, list):
        preferred_colors = []

    preferred_colors = [
        safe_string(color).lower()
        for color in preferred_colors
    ]

    # --------------------------------------------------------
    # 7. Filter shirts
    # --------------------------------------------------------

    shirts_df = df[
        df["category"]
        .astype(str)
        .str.lower()
        == "shirt"
    ].copy()

    # --------------------------------------------------------
    # 8. Filter pants
    # --------------------------------------------------------

    pants_df = df[
        df["category"]
        .astype(str)
        .str.lower()
        == "pant"
    ].copy()

    # --------------------------------------------------------
    # 9. Style filtering
    # --------------------------------------------------------

    if style:

        matching_shirts = shirts_df[
            shirts_df["style"]
            .astype(str)
            .str.lower()
            .eq(style)
        ]

        if not matching_shirts.empty:
            shirts_df = matching_shirts

        matching_pants = pants_df[
            pants_df["style"]
            .astype(str)
            .str.lower()
            .eq(style)
        ]

        if not matching_pants.empty:
            pants_df = matching_pants

    # --------------------------------------------------------
    # 10. Fit filtering
    # --------------------------------------------------------

    if preferred_fit:

        matching_shirts = shirts_df[
            shirts_df["fit"]
            .astype(str)
            .str.lower()
            .eq(preferred_fit)
        ]

        if not matching_shirts.empty:
            shirts_df = matching_shirts

        matching_pants = pants_df[
            pants_df["fit"]
            .astype(str)
            .str.lower()
            .eq(preferred_fit)
        ]

        if not matching_pants.empty:
            pants_df = matching_pants

    # --------------------------------------------------------
    # 11. Skin tone filtering
    # --------------------------------------------------------

    skin_tone = safe_string(
        profile_data.get("skin_tone"),
        ""
    ).lower()

    if skin_tone:

        skin_matching = shirts_df[
            (
                shirts_df["suitable_skin_tone"]
                .astype(str)
                .str.lower()
                .isin([skin_tone, "all"])
            )
        ]

        if not skin_matching.empty:
            shirts_df = skin_matching

    # --------------------------------------------------------
    # 12. Body shape filtering
    # --------------------------------------------------------

    body_shape = safe_string(
        profile_data.get("body_shape"),
        ""
    ).lower()

    if body_shape:

        body_matching = shirts_df[
            (
                shirts_df["suitable_body_shape"]
                .astype(str)
                .str.lower()
                .isin([body_shape, "all"])
            )
        ]

        if not body_matching.empty:
            shirts_df = body_matching

    # --------------------------------------------------------
    # 13. Occasion filtering
    # --------------------------------------------------------

    occasion_clothing_ids = set()

    if occasion:

        try:

            occasion_items = Clothing.objects.filter(
                occasions__name__iexact=occasion
            ).values_list(
                "pk",
                flat=True
            )

            occasion_clothing_ids = set(
                occasion_items
            )

        except Exception:
            occasion_clothing_ids = set()

    if occasion_clothing_ids:

        occasion_shirts = shirts_df[
            shirts_df["id"].isin(
                occasion_clothing_ids
            )
        ]

        if not occasion_shirts.empty:
            shirts_df = occasion_shirts

        occasion_pants = pants_df[
            pants_df["id"].isin(
                occasion_clothing_ids
            )
        ]

        if not occasion_pants.empty:
            pants_df = occasion_pants

    # --------------------------------------------------------
    # 14. Check availability
    # --------------------------------------------------------

    if shirts_df.empty or pants_df.empty:

        # Fallback to all available products

        shirts_df = df[
            df["category"]
            .astype(str)
            .str.lower()
            .eq("shirt")
        ].copy()

        pants_df = df[
            df["category"]
            .astype(str)
            .str.lower()
            .eq("pant")
        ].copy()

    if shirts_df.empty or pants_df.empty:

        return {
            "preferences": preferences,
            "recommendations": [],
            "message": "We need at least one shirt and one pant.",
        }

    # --------------------------------------------------------
    # 15. Limit products
    # --------------------------------------------------------

    shirts_df = shirts_df.head(15)
    pants_df = pants_df.head(15)

    # --------------------------------------------------------
    # 16. Generate combinations
    # --------------------------------------------------------

    combinations: List[Dict[str, Any]] = []

    for _, shirt in shirts_df.iterrows():

        for _, pant in pants_df.iterrows():

            shirt_id = int(shirt["id"])
            pant_id = int(pant["id"])

            combinations.append(
                {
                    "shirt_id": shirt_id,
                    "pant_id": pant_id,
                    "shirt": shirt.to_dict(),
                    "pant": pant.to_dict(),
                }
            )

    if not combinations:

        return {
            "preferences": preferences,
            "recommendations": [],
            "message": "No outfit combinations found.",
        }

    # --------------------------------------------------------
    # 17. Cache clothing objects
    # --------------------------------------------------------
    # IMPORTANT:
    # This must be AFTER combinations are created.
    # It prevents database queries inside every combination loop.

    clothing_ids = set()

    for combination in combinations:

        clothing_ids.add(
            combination["shirt_id"]
        )

        clothing_ids.add(
            combination["pant_id"]
        )

    clothing_map = {
        clothing.pk: clothing
        for clothing in Clothing.objects.filter(
            pk__in=clothing_ids
        )
    }

    # --------------------------------------------------------
    # 18. Prepare combinations for LLM scoring
    # --------------------------------------------------------

    color_combinations = []

    for combination in combinations:

        color_combinations.append(
            {
                "shirt_id": combination["shirt_id"],
                "pant_id": combination["pant_id"],
                "shirt_color": combination["shirt"]["color"],
                "shirt_color_family": combination["shirt"][
                    "color_family"
                ],
                "pant_color": combination["pant"]["color"],
                "pant_color_family": combination["pant"][
                    "color_family"
                ],
                "style": combination["shirt"]["style"],
            }
        )

    # --------------------------------------------------------
    # 19. LLM + Python color scoring
    # --------------------------------------------------------

    color_scores = rank_color_combinations(
    combinations=combinations,
    preferences=preferences,
    )

    if not isinstance(color_scores, dict):
        color_scores = {}

        # --------------------------------------------------------
    # 20. Build final recommendations
    # --------------------------------------------------------

    recommendations: List[Dict[str, Any]] = []

    for combination in combinations:

        shirt_id = int(combination["shirt_id"])
        pant_id = int(combination["pant_id"])

        # Color score lookup
        score_data = color_scores.get(
            (shirt_id, pant_id),
            {}
        )

        if not isinstance(score_data, dict):
            score_data = {}

        # LLM score
        llm_score = safe_float(
            score_data.get("llm_score"),
            0.0
        )

        # Python compatibility score
        python_score = safe_float(
            score_data.get("python_score"),
            0.0
        )

        # Final score
        final_score = safe_float(
            score_data.get("final_score"),
            0.0
        )

        # Color explanation
        color_reason = safe_string(
            score_data.get("color_reason"),
            "Good color combination."
        )

        # ----------------------------------------------------
        # PERSONALIZATION SCORE
        # ----------------------------------------------------

        personalization_score = 0.0

        if profile:

            shirt_object = clothing_map.get(shirt_id)
            pant_object = clothing_map.get(pant_id)

            # Shirt personalization
            if shirt_object:
                personalization_score += safe_float(
                    calculate_personalization_score(
                        personalization_data=profile,
                        clothing_id=shirt_id
                    ),
                    0.0
                )

            # Pant personalization
            if pant_object:
                personalization_score += safe_float(
                    calculate_personalization_score(
                        personalization_data=profile,
                        clothing_id=pant_id
                    ),
                    0.0
                )

        # Add personalization to final score
        final_score += personalization_score

        # Keep score between 0 and 100
        final_score = max(
            0.0,
            min(100.0, final_score)
        )

        # Store recommendation
        recommendations.append(
            {
                "shirt": combination["shirt"],
                "pant": combination["pant"],

                "shirt_id": shirt_id,
                "pant_id": pant_id,

                "llm_score": llm_score,
                "python_score": python_score,
                "personalization_score": personalization_score,

                "final_score": final_score,

                "color_reason": color_reason,
            }
        )

    # --------------------------------------------------------
    # 21. Preferred color boost
    # --------------------------------------------------------

    if preferred_colors or color_preference:

        for recommendation in recommendations:

            shirt_color = safe_string(
                recommendation["shirt"].get("color"),
                ""
            ).lower()

            pant_color = safe_string(
                recommendation["pant"].get("color"),
                ""
            ).lower()

            color_match = False

            # Preferred colors

            for preferred_color in preferred_colors:

                if (
                    preferred_color in shirt_color
                    or preferred_color in pant_color
                ):
                    color_match = True
                    break

            # Single color preference

            if (
                color_preference
                and color_preference in shirt_color
            ):
                color_match = True

            if (
                color_preference
                and color_preference in pant_color
            ):
                color_match = True

            # Apply bonus

            if color_match:

                recommendation["final_score"] = min(
                    100.0,
                    recommendation["final_score"] + 5.0
                )

    # --------------------------------------------------------
    # 22. Sort by final score
    # --------------------------------------------------------

    recommendations.sort(
        key=lambda item: safe_float(
            item.get("final_score"),
            0.0
        ),
        reverse=True,
    )

    # --------------------------------------------------------
    # 23. Return top recommendations
    # --------------------------------------------------------

    recommendations = recommendations[:10]

    return {
        "preferences": preferences,
        "recommendations": recommendations,
        "message": (
            f"Found {len(recommendations)} "
            "AI-powered outfit recommendations."
        ),
    }