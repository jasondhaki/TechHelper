from django.http import HttpResponse


def home(request, **kwargs):
    return HttpResponse("stub")


def staff(request, **kwargs):
    return HttpResponse("stub")


def staff_approve(request, **kwargs):
    return HttpResponse("stub")


def staff_reject(request, **kwargs):
    return HttpResponse("stub")
