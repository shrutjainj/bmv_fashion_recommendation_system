from django.db import models


class Occasion(models.Model):
    name = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name


class Clothing(models.Model):

    CATEGORY_CHOICES = [
        ("shirt", "Shirt"),
        ("pant", "Pant"),
    ]

    STYLE_CHOICES = [
        ("casual", "Casual"),
        ("formal", "Formal"),
        ("trendy", "Trendy"),
        ("traditional", "Traditional"),
        ("streetwear", "Streetwear"),
    ]

    FIT_CHOICES = [
        ("slim", "Slim"),
        ("regular", "Regular"),
        ("oversized", "Oversized"),
        ("straight", "Straight"),
        ("relaxed", "Relaxed"),
    ]

    SKIN_TONE_CHOICES = [
        ("warm", "Warm"),
        ("cool", "Cool"),
        ("neutral", "Neutral"),
        ("all", "All"),
    ]

    BODY_SHAPE_CHOICES = [
        ("rectangle", "Rectangle"),
        ("triangle", "Triangle"),
        ("inverted_triangle", "Inverted Triangle"),
        ("oval", "Oval"),
        ("all", "All"),
    ]

    HEIGHT_CHOICES = [
        ("short", "Short"),
        ("medium", "Medium"),
        ("tall", "Tall"),
        ("all", "All"),
    ]

    PANT_TYPE_CHOICES = [
        ("jeans", "Jeans"),
        ("chinos", "Chinos"),
        ("straight", "Straight Pants"),
        ("cargo", "Cargo"),
        ("relaxed", "Relaxed Pants"),
        ("other", "Other"),
    ]

    name = models.CharField(max_length=100)

    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES
    )

    pant_type = models.CharField(
        max_length=20,
        choices=PANT_TYPE_CHOICES,
        default="other"
    )

    color = models.CharField(max_length=50)

    color_family = models.CharField(max_length=50)

    style = models.CharField(
        max_length=20,
        choices=STYLE_CHOICES
    )

    fit = models.CharField(
        max_length=20,
        choices=FIT_CHOICES
    )

    suitable_skin_tone = models.CharField(
        max_length=20,
        choices=SKIN_TONE_CHOICES,
        default="all"
    )

    suitable_body_shape = models.CharField(
        max_length=30,
        choices=BODY_SHAPE_CHOICES,
        default="all"
    )

    occasions = models.ManyToManyField(
        Occasion,
        related_name="clothing_items",
        blank=True
    )

    season = models.CharField(
        max_length=50
    )

    image = models.ImageField(
        upload_to="clothes/",
        blank=True,
        null=True
    )

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    stock = models.PositiveIntegerField(
        default=0
    )

    suitable_height = models.CharField(
        max_length=20,
        choices=HEIGHT_CHOICES,
        default="all"
    )

    def __str__(self):
        return self.name


class OutfitCombination(models.Model):

    shirt = models.ForeignKey(
        Clothing,
        on_delete=models.CASCADE,
        related_name="shirt_combinations"
    )

    pant = models.ForeignKey(
        Clothing,
        on_delete=models.CASCADE,
        related_name="pant_combinations"
    )

    score = models.FloatField(
        default=50
    )

    def __str__(self):
        return f"{self.shirt.name} + {self.pant.name}"


class UserProfile(models.Model):

    SKIN_TONE_CHOICES = [
        ("warm", "Warm"),
        ("cool", "Cool"),
        ("neutral", "Neutral"),
    ]

    BODY_SHAPE_CHOICES = [
        ("rectangle", "Rectangle"),
        ("triangle", "Triangle"),
        ("inverted_triangle", "Inverted Triangle"),
        ("hourglass", "Hourglass"),
        ("oval", "Oval"),
    ]

    STYLE_CHOICES = [
        ("casual", "Casual"),
        ("formal", "Formal"),
        ("trendy", "Trendy"),
        ("traditional", "Traditional"),
        ("streetwear", "Streetwear"),
    ]

    PANT_STYLE_CHOICES = [
        ("jeans", "Jeans"),
        ("chinos", "Chinos"),
        ("straight", "Straight"),
        ("cargo", "Cargo"),
        ("relaxed", "Relaxed"),
    ]

    OCCASION_CHOICES = [
        ("college", "College"),
        ("casual", "Casual"),
        ("office", "Office"),
        ("party", "Party"),
        ("wedding", "Wedding"),
    ]

    name = models.CharField(
        max_length=100
    )

    height = models.FloatField()

    skin_tone = models.CharField(
        max_length=20,
        choices=SKIN_TONE_CHOICES
    )

    body_shape = models.CharField(
        max_length=30,
        choices=BODY_SHAPE_CHOICES
    )

    shirt_style = models.CharField(
        max_length=20,
        choices=STYLE_CHOICES
    )

    pant_style = models.CharField(
        max_length=20,
        choices=PANT_STYLE_CHOICES
    )

    occasion = models.CharField(
        max_length=20,
        choices=OCCASION_CHOICES
    )

    def __str__(self):
        return self.name


class Order(models.Model):

    customer_name = models.CharField(
        max_length=100
    )

    mobile = models.CharField(
        max_length=15
    )

    address = models.TextField()

    total_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    items = models.JSONField(
        default=list
    )

    status = models.CharField(
        max_length=20,
        default="Pending"
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"Order #{self.pk} - {self.customer_name}"


class RecommendationHistory(models.Model):

    user_request = models.TextField()

    preferences = models.JSONField(
        default=dict,
        blank=True
    )

    recommendations = models.JSONField(
        default=list,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.user_request[:50]

    class Meta:
        ordering = ["-created_at"]

        verbose_name = "Recommendation History"

        verbose_name_plural = "Recommendation Histories"

class UserInteraction(models.Model):

    INTERACTION_CHOICES = [
        ("view", "View"),
        ("like", "Like"),
        ("dislike", "Dislike"),
    ]

    user = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name="interactions"
    )

    clothing = models.ForeignKey(
        Clothing,
        on_delete=models.CASCADE,
        related_name="user_interactions"
    )

    interaction_type = models.CharField(
        max_length=20,
        choices=INTERACTION_CHOICES
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return (
            f"{self.user.name} - "
            f"{self.clothing.name} - "
            f"{self.interaction_type}"
        )

    class Meta:
        ordering = ["-created_at"]

class Wishlist(models.Model):
    user = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name="wishlist_items"
    )

    clothing = models.ForeignKey(
        Clothing,
        on_delete=models.CASCADE,
        related_name="wishlist_items"
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return (
            f"{self.user.name} - "
            f"{self.clothing.name}"
        )

    class Meta:
        ordering = ["-created_at"]
        unique_together = ("user", "clothing")