# 14 Mahaveer Collection — Front Page

This ZIP contains the Django homepage frontend for the 14 Mahaveer Collection project.

## Files

- templates/recommend/home.html
- static/recommend/css/home.css
- static/recommend/js/home.js

## Integration

Place the `templates` and `static` folders into your Django project.

The page expects these URL names:
- shop_home
- llm_recommendation
- wishlist_page
- cart_page
- outfit_detail

The homepage expects:
- `collection_items`
- `featured_clothes`

It uses Django templates and vanilla JavaScript. No React is required.

## Important

The product area uses your database data. Run migrations and seed your Clothing records before expecting product cards to appear.

The Virtual Try-On section currently previews the uploaded photo in the browser. It does not claim to generate a real AI try-on result.
