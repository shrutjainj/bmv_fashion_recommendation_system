import os
import django

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "config.settings"
)

django.setup()

from recommend.llm_recommendation import get_llm_recommendations

request = "I need a relaxed-fit college outfit under 2000 rupees."

result = get_llm_recommendations("Casual outfit under 2000")
print("Preferences:", result["preferences"])
print("Total outfits:", len(result["outfits"]))

for outfit in result["outfits"]:
    print(
        outfit["shirt"].name,
        "+",
        outfit["pant"].name,
        "= ₹",
        outfit["total_price"],
    )