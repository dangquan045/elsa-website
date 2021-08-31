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

Feel free to create new CSS, JS, and Template files as needed.


### Note for translation
    
    # Make messages (avoid line break/ clear fuzzy line)
    python manage.py makemessages --no-wrap -l vi 
    
    # Remember to check the change on .po file carefully before compiling
    python manage.py compilemessages -l vi 


### Note on payment view related development

    Do not deploy on Friday or after 5p.m
    
    Put your code inside try except to avoid flow break
    
    Do enough test
    
 
 ### How to test on local
    
    go to src/elsawebsite/management/command
    
    use example files, write your own test file, import correct Command on testing.py file
    
    run: `python manage.py testing`
    