from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .forms import NoteForm
from .models import Note


@login_required
def note_list(request):
    notes = Note.objects.filter(owner=request.user)
    page_obj = Paginator(notes, 20).get_page(request.GET.get("page"))
    return render(request, "notes/list.html", {"page_obj": page_obj})


@login_required
def create(request):
    form = NoteForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        note = form.save(commit=False)
        note.owner = request.user
        note.save()
        messages.success(request, "Note saved.")
        return redirect("notes:list")
    return render(request, "notes/form.html", {"form": form})


@login_required
def edit(request, pk):
    # Looking up by owner makes someone else's note a 404, so its existence stays private.
    note = get_object_or_404(Note, pk=pk, owner=request.user)
    form = NoteForm(request.POST or None, instance=note)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Note saved.")
        return redirect("notes:list")
    return render(request, "notes/form.html", {"form": form, "note": note})


@login_required
def delete(request, pk):
    note = get_object_or_404(Note, pk=pk, owner=request.user)
    if request.method == "POST":
        note.delete()
        messages.success(request, "Note deleted.")
        return redirect("notes:list")
    context = {"heading": "Delete this note?", "cancel_url": reverse("notes:edit", args=[note.pk])}
    return render(request, "confirm_delete.html", context)
