from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, render

from .models import Listing


def listing_list(request):
    listings = Listing.objects.open()
    kind = request.GET.get("kind")
    if kind in Listing.Kind.values:
        listings = listings.filter(kind=kind)
    else:
        kind = ""  # an unknown filter shows everything
    page_obj = Paginator(listings, 20).get_page(request.GET.get("page"))
    context = {"page_obj": page_obj, "kind": kind, "kinds": Listing.Kind.choices}
    return render(request, "listings/list.html", context)


def detail(request, pk):
    # Starting from open() makes a closed or expired listing a 404.
    listing = get_object_or_404(Listing.objects.open(), pk=pk)
    return render(request, "listings/detail.html", {"listing": listing})
