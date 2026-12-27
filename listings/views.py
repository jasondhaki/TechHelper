from django.http import HttpResponse


def listing_list(request, **kwargs):
    return HttpResponse("stub")


def detail(request, **kwargs):
    return HttpResponse("stub")
