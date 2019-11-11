class MappingURLWeb():

    type_lang = ''
    path = ''

    def __init__(self, type_lang, path):
        self.type_lang = type_lang
        self.path = path

    def get_url_vi(self):
        url_new = ''
        if 'promembership' in self.path:
            url_new = 'dang-ky-elsa-pro'
        elif 'product-b2b' in self.path:
            url_new = 'san-pham-danh-cho-doanh-nghiep'
        elif 'about-us' in self.path:
            url_new = 've-elsa'
        elif 'introduce' in self.path:
            url_new = 'gioi-thieu'
        elif 'success-stories' in self.path:
            url_new = 'cau-chuyen-thanh-cong'
        elif 'faq' in self.path:
            url_new = 'cau-hoi-thuong-gap'
        elif 'career' in self.path:
            url_new = 'tuyen-dung'
        elif 'contact' in self.path:
            url_new = 'lien-he'
        elif 'product-learn-english-elsa-speak' in self.path:
            url_new = 'san-pham-hoc-tieng-anh-elsa-speak'
        else:
            url_new = ''
            return '/{}/{}'.format(self.type_lang, url_new)
        
        return '/{}/{}/'.format(self.type_lang, url_new)

    def get_url_en(self):
        url_new = ''
        if 'dang-ky-elsa-pro' in self.path:
            url_new = 'promembership'
        elif 'san-pham-danh-cho-doanh-nghiep' in self.path:
            url_new = 'product-b2b'
        elif 've-elsa' in self.path:
            url_new = 'about-us'
        elif 'gioi-thieu' in self.path:
            url_new = 'introduce'
        elif 'cau-chuyen-thanh-cong' in self.path:
            url_new = 'success-stories'
        elif 'cau-hoi-thuong-gap' in self.path:
            url_new = 'faq'
        elif 'tuyen-dung' in self.path:
            url_new = 'career'
        elif 'lien-he' in self.path:
            url_new = 'contact'
        elif 'san-pham-hoc-tieng-anh-elsa-speak' in self.path:
            url_new = 'product-learn-english-elsa-speak'
        else:
            url_new = ''
            return '/{}/{}'.format(self.type_lang, url_new)
        
        return '/{}/{}/'.format(self.type_lang, url_new)