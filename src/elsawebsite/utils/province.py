from api.models import LCWardModel, LCDistrictModel, LCProvinceModel
VN_PROVINCES = {}


class LocationProvinceView:
    def get_provinces(self, country):
        list_province = LCProvinceModel.objects.filter(country_code=country)
        data = []
        for province in list_province:
            data.append({
                'id': province.id,
                'text': province.province_name
            })
        if len(data) == 0:
            return {
                'provinces': data,
                'districts': [],
                'wards': [],
            }
        districts = LocationDistrictView().get_districts(country, data[0]['id'])
        wards = LocationWardView().get_wards(country, data[0]['id'], districts[0]['id'])
        return {
            'provinces': data,
            'districts': districts,
            'wards': wards,
        }


class LocationDistrictView():
    def get_districts(self, country, province):
        list_district = LCDistrictModel.objects.filter(
            country_code=country,
            province_id=province
        )
        data = []
        for district in list_district:
            data.append({
                'id': district.id,
                'text': district.district_name
            })
        return data


class LocationWardView():
    def get_wards(self, country, province, district):
        list_ward = LCWardModel.objects.filter(
            country_code=country,
            province_id=province,
            district_id=district
        )
        data = []
        for ward in list_ward:
            data.append({
                'id': ward.id,
                'text': ward.commune_name
            })
        return data


def get_vn_provinces():
    global VN_PROVINCES
    if not VN_PROVINCES:
        VN_PROVINCES = LocationProvinceView().get_provinces('VN')
    return VN_PROVINCES
