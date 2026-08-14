from django.shortcuts import render, get_object_or_404
from django.db.models import Q

from handbook.models import HandbookPage

def handbook_home(request):
    query = request.GET.get("q", "")

    pages = HandbookPage.objects.filter(
        live=True
    )

    if query:
        pages = pages.filter(
            Q(title__icontains=query) |
            Q(body__icontains=query)
        )

    pages = pages.order_by("title")

    return render(
        request,
        "handbook/home.html",
        {
            "pages": pages,
            "query": query,
        },
    )
    
def handbook_page(request, slug):
    page = get_object_or_404(
        HandbookPage,
        slug=slug,
        live=True,
    )

    return render(
        request,
        "handbook/page.html",
        {"page": page}
    )    