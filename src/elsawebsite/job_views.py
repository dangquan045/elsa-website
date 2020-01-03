# JOBS PAGES
from django.shortcuts import render
from django.views import View


class Backend(View):
    def get(self, request):
        return render(request, 'jobs/backend.html')


class DevOps(View):
    def get(self, request):
        return render(request, 'jobs/devops.html')


class QAEngineer(View):
    def get(self, request):
        return render(request, 'jobs/qa.html')


class BrandCommunication(View):
    def get(self, request):
        return render(request, 'jobs/brand_communication.html')


class FullStack(View):
    def get(self, request):
        return render(request, 'jobs/fullstack.html')


class IOS(View):
    def get(self, request):
        return render(request, 'jobs/ios.html')


class IntegrationAndroid(View):
    def get(self, request):
        return render(request, 'jobs/integration_android.html')


class IntegrationBackend(View):
    def get(self, request):
        return render(request, 'jobs/integration_backend.html')


class JPCountryManager(View):
    def get(self, request):
        return render(request, 'jobs/japanese_country_manager.html')


class JuniorBackend(View):
    def get(self, request):
        return render(request, 'jobs/junior_backend.html')


class JuniorFrontend(View):
    def get(self, request):
        return render(request, 'jobs/junior_frontend.html')


class PerformanceMarketing(View):
    def get(self, request):
        return render(request, 'jobs/performance_marketing.html')


class SeniorDesigner(View):
    def get(self, request):
        return render(request, 'jobs/senior_designer.html')


class SeniorIOS(View):
    def get(self, request):
        return render(request, 'jobs/senior-ios.html')


class SP(View):
    def get(self, request):
        return render(request, 'jobs/sp.html')


class SSP(View):
    def get(self, request):
        return render(request, 'jobs/ssp.html')


class TelesalesExec(View):
    def get(self, request):
        return render(request, 'jobs/telesales_exec.html')


class VP(View):
    def get(self, request):
        return render(request, 'jobs/vp-engineer.html')