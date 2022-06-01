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
- Replace `"` with `&#34;`
- Replace `%` with `&#37;`

```shell
# Make messages (avoid line break / clear fuzzy line)
python manage.py makemessages --no-wrap --no-location --no-obsolete -s -l vi

# Remember to check the change on .po file carefully before compiling
python manage.py compilemessages -l vi
```

### Note for translation with Lokalise CLI

1. Setup Lokalise CLI

```shell
brew tap lokalise/cli-2
brew install lokalise2
```

2. Upload

- Make messages first `python manage.py makemessages --no-wrap --no-location --no-obsolete -s -l pt`
- Find and clear `fuzzy` with **Regular Expression** `^\n#, fuzzy`

```shell
lokalise2 \
    --token <token> \
    --project-id "6729306461dd1a1467b138.39847288" \
    file upload \
    --file "src/elsawebsite/locale/pt/LC_MESSAGES/django.po" \
    --lang-iso pt \
    --tags "20220530" \
    --replace-modified
```

3. Download

```shell
# Single
lokalise2 \
    --token <token> \
    --project-id "6729306461dd1a1467b138.39847288" \
    file download \
    --directory-prefix "" \
    --export-empty-as skip \
    --export-sort first_added \
    --filter-langs es \
    --format po \
    --include-comments \
    --original-filenames=true \
    --unzip-to "src/elsawebsite/locale/es/LC_MESSAGES/"

# All
lokalise2 \
    --token <token> \
    --project-id "6729306461dd1a1467b138.39847288" \
    file download \
    --directory-prefix "%LANG_ISO%/LC_MESSAGES" \
    --export-empty-as skip \
    --export-sort first_added \
    --format po \
    --include-comments \
    --original-filenames=true \
    --unzip-to "src/elsawebsite/locale/"
```

- Find and add `python-format`
- Find and clear `fuzzy` with **Regular Expression** `^\n#, fuzzy`
- Check change and compile `python manage.py compilemessages -l es`

### Note on payment view related development

Do not deploy on Friday or after 5p.m

Put your code inside try except to avoid flow break

Do enough test
    
 
### How to test on local
    
go to `src/elsawebsite/management/command`

use example files, write your own test file, import correct Command on testing.py file

run: `python manage.py testing`
    