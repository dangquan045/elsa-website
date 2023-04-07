
# Translation
### How to do translation: follow below steps
0. Run makemessages command to generate a new .po file (for 1 lang English)
1. Upload English .po file to Lokalise -> ask someone to provide translation
2. Download all language files from Lokalise -> Replace local files
3. Run compilemessages command to generate new .mo files
4. Commit your code

### Django Note

```shell
# Make messages (avoid line break / clear fuzzy line)
python manage.py makemessages --no-wrap --no-location --no-obsolete -s -l en

# Review file .po
- Remove fuzzy translation added automatic by Django: You can use **Regular Expression** `^\#, fuzzy`
- For password rule keys: Replace `"` with `&#34;`
- For password rule keys: Replace `%` with `&#37;`

# Remember to check the change on .po file carefully before compiling
python manage.py compilemessages
```

### Lokalise CLI

##### Setup Lokalise CLI

```shell
brew tap lokalise/cli-2
brew install lokalise2
```
##### Project ID:
- Staging: 6729306461dd1a1467b138.39847288
- Django production: 7631620661dd1ab1d72309.62688576

##### Upload
```shell
lokalise2 \
    --token <token> \
    --project-id "<project id>" \
    file upload \
    --file "src/elsawebsite/locale/en/LC_MESSAGES/django.po" \
    --lang-iso en \
    --tags "20220708" \
    --replace-modified
```

##### Download
```shell
# Single
lokalise2 \
    --token <token> \
    --project-id "<project id>" \
    file download \
    --directory-prefix "" \
    --export-empty-as skip \
    --export-sort first_added \
    --filter-langs vi \
    --format po \
    --include-comments \
    --original-filenames=true \
    --unzip-to "src/elsawebsite/locale/vi"

# All
lokalise2 \
    --token <token> \
    --project-id "<project id>" \
    file download \
    --directory-prefix "%LANG_ISO%/LC_MESSAGES" \
    --export-empty-as skip \
    --export-sort first_added \
    --format po \
    --include-comments \
    --original-filenames=true \
    --unzip-to "src/elsawebsite/locale/"
```


### Note on payment view related development

Do not deploy on Friday or after 5p.m

Put your code inside try except to avoid flow break

Do enough test
    
 
### How to test on local
    
go to `src/elsawebsite/management/command`

use example files, write your own test file, import correct Command on testing.py file

run: `python manage.py testing`

# History: 
** Discount Links:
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
** Note: 
- Name of class-based views are the same as URL links, without the -vn and -en suffix.
- All -VN endpoints have separate classes (e.g HolidaySpecialVN) which does not depend on the getIP function to localize the app
- Feel free to create new CSS, JS, and Template files as needed.

