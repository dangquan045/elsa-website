
from django.views.generic import TemplateView
import mistune
from django.shortcuts import render

def login(request):
    if request.method == 'GET':
        return render(request, 'pages/login.html')
    elif request.method == 'POST':
        print ("vien is awesome")

def markdown_template(name):
    with open("templates/%s" % name) as f:
        return mistune.markdown(f.read())


class MarkdownView(TemplateView):

    template_name = "markdown.html"
    markdown = None

    def get_context_data(self, **kwargs):
        context = super(MarkdownView, self).get_context_data(**kwargs)
        context["markdown"] = self.markdown
        return context


class PrivacyView(MarkdownView):
    markdown = markdown_template("privacy.md")


class TermsView(MarkdownView):
    markdown = markdown_template("terms.md")
