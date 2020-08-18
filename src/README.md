Discount Links:
```
/appspecial-vn
/ceospecial-vn
/holidayspecial-vn
/emailspecial-vn
/day7special-vn
/appspecial-en
/ceospecial-en
/holidayspecial
/emailspecial-en
/day7special-en
/fbspecial-vn
/fbspecial-en
/promote
/welcomespecial-en
/elsasupersale
/holidayspecial-vn
```
**Note: 
- Name of class-based views are the same as URL links, without the -vn and -en suffix.
- All -VN endpoints have separate classes (e.g HolidaySpecialVN) which does not depend on the getIP function to localize the app
**


Templates that need new design:

```
templates/promo_campaigns/facebook-template.html
templates/promo_campaigns/facebook-vn_template.html
templates/promo_campaigns/new-holiday-vn_template.html
templates/promo_campaigns/new-holidayspecial-template.html
templates/promo_campaigns/singleSpecialVN_template.html
```

Feel free to create new CSS, JS, and Template files as needed.


### Command
    
    # Make messages (avoid line break/ clear fuzzy line)
    python manage.py makemessages --no-wrap -l vi 
    
    python manage.py compilemessages -l vi 
