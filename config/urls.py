from django.contrib import admin
from django.urls import path, include
from recommend.views import shop_home
from django.conf import settings
from django.conf.urls.static import static
from recommend import views

urlpatterns = [
    path('', shop_home, name='shop_home'),
    path('admin/', admin.site.urls),
    path("api/", include("recommend.urls")),
    path("ai-recommendation/", views.llm_recommendation_page, name="llm_recommendaion"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root = settings.MEDIA_ROOT)