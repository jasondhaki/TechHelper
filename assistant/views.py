from django.http import HttpResponse


def session_list(request, **kwargs):
    return HttpResponse("stub")


def chat(request, **kwargs):
    return HttpResponse("stub")


def end(request, **kwargs):
    return HttpResponse("stub")
