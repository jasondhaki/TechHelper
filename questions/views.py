from django.http import HttpResponse


def question_list(request, **kwargs):
    return HttpResponse("stub")


def create(request, **kwargs):
    return HttpResponse("stub")


def detail(request, **kwargs):
    return HttpResponse("stub")


def edit(request, **kwargs):
    return HttpResponse("stub")


def delete(request, **kwargs):
    return HttpResponse("stub")


def solve(request, **kwargs):
    return HttpResponse("stub")


def solution_edit(request, **kwargs):
    return HttpResponse("stub")


def solution_delete(request, **kwargs):
    return HttpResponse("stub")


def accept(request, **kwargs):
    return HttpResponse("stub")
