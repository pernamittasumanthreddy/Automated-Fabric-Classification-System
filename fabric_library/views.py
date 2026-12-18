from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from fabric_library.models import FabricCategory


@login_required
def library_list_view(request):
    query = request.GET.get("q", "").strip()
    support_filter = request.GET.get("support", "all").strip()
    weave_filter = request.GET.get("weave", "").strip()

    categories = FabricCategory.objects.all()
    if query:
        categories = categories.filter(
            Q(name__icontains=query)
            | Q(description__icontains=query)
            | Q(weave_type__icontains=query)
            | Q(fiber_origin__icontains=query)
            | Q(typical_applications__icontains=query)
        )
    if support_filter == "supported":
        categories = categories.filter(is_supported_by_model=True)
    elif support_filter == "catalog":
        categories = categories.filter(is_supported_by_model=False)
    if weave_filter:
        categories = categories.filter(weave_type__icontains=weave_filter)

    return render(
        request,
        "fabric_library/library_list.html",
        {
            "categories": categories,
            "query": query,
            "support_filter": support_filter,
            "weave_filter": weave_filter,
            "total_count": FabricCategory.objects.count(),
            "supported_count": FabricCategory.objects.filter(is_supported_by_model=True).count(),
            "nav_section": "library",
        },
    )


@login_required
def library_detail_view(request, slug: str):
    category = get_object_or_404(FabricCategory, slug=slug)
    related_categories = FabricCategory.objects.exclude(pk=category.pk)[:4]
    return render(
        request,
        "fabric_library/library_detail.html",
        {
            "category": category,
            "related_categories": related_categories,
            "nav_section": "library",
        },
    )
