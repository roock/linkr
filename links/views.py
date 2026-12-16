from django.contrib import messages
from django.db.models import Q
from django.http import HttpResponseBadRequest, HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, redirect, render

from .forms import LinkForm
from .models import Link


def _filtered_links(query, status):
    links = Link.objects.prefetch_related("tags")
    if query:
        links = links.filter(
            Q(title__icontains=query)
            | Q(url__icontains=query)
            | Q(note__icontains=query)
            | Q(tags__name__icontains=query)
        ).distinct()
    if status in Link.Status.values:
        links = links.filter(status=status)
    return links


def link_list(request):
    form = LinkForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Link saved to your reading list.")
        return redirect("link-list")

    query = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    links = _filtered_links(query, status)

    if request.htmx:
        return render(
            request,
            "links/_link_results.html",
            {"links": links, "query": query, "status": status},
        )

    return render(
        request,
        "links/list.html",
        {
            "form": form,
            "links": links,
            "query": query,
            "status": status,
            "total_count": Link.objects.count(),
            "unread_count": Link.objects.filter(status=Link.Status.UNREAD).count(),
        },
    )


def edit_link(request, pk):
    link = get_object_or_404(Link, pk=pk)
    form = LinkForm(request.POST or None, instance=link)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Your saved link was updated.")
        return redirect("link-list")
    return render(request, "links/edit.html", {"form": form, "link": link})


def update_status(request, pk):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    link = get_object_or_404(Link, pk=pk)
    status = request.POST.get("new_status")
    if status not in Link.Status.values:
        return HttpResponseBadRequest("Invalid link status.")
    link.status = status
    link.save(update_fields=["status", "updated_at"])
    if request.htmx:
        query = request.POST.get("q", "").strip()
        selected_status = request.POST.get("status", "")
        return render(
            request,
            "links/_link_results.html",
            {
                "links": _filtered_links(query, selected_status),
                "query": query,
                "status": selected_status,
            },
        )
    return redirect("link-list")


def delete_link(request, pk):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    link = get_object_or_404(Link, pk=pk)
    link.delete()
    if request.htmx:
        query = request.POST.get("q", "").strip()
        status = request.POST.get("status", "")
        return render(
            request,
            "links/_link_results.html",
            {"links": _filtered_links(query, status), "query": query, "status": status},
        )
    messages.success(request, "Link removed from your reading list.")
    return redirect("link-list")
