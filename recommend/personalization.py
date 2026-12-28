from collections import defaultdict

from .models import UserInteraction, Order


def build_user_personalization_data(user):
    """
    Load user's interaction and purchase history once.
    """

    scores = defaultdict(float)

    interactions = UserInteraction.objects.filter(
        user=user
    ).select_related("clothing")

    for interaction in interactions:
        clothing_id = interaction.clothing_id

        if interaction.interaction_type == "like":
            scores[clothing_id] += 20

        elif interaction.interaction_type == "dislike":
            scores[clothing_id] -= 25

        elif interaction.interaction_type == "view":
            scores[clothing_id] += 5

    orders = Order.objects.filter(
        customer_name=user.name
    )

    for order in orders:
        for item in order.items:
            shirt_id = item.get("shirt_id")
            pant_id = item.get("pant_id")

            if shirt_id:
                scores[int(shirt_id)] += 15

            if pant_id:
                scores[int(pant_id)] += 15

    return scores


def calculate_personalization_score(
    personalization_data,
    clothing_id
):
    """
    Return the already calculated personalization score.
    """

    return personalization_data.get(
        clothing_id,
        0.0
    )