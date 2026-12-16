import pytest
from django.urls import reverse

from links.models import Link, Tag


@pytest.mark.django_db
def test_saves_link_with_note_and_normalized_tags(client):
    response = client.post(
        reverse("link-list"),
        {
            "title": "Useful article",
            "url": "https://example.com/article",
            "note": "Read the second section",
            "tag_names": " Django, research, django ",
        },
    )

    link = Link.objects.get()
    assert response.status_code == 302
    assert link.status == Link.Status.UNREAD
    assert link.owner is None
    assert link.note == "Read the second section"
    assert list(link.tags.values_list("name", flat=True)) == ["django", "research"]


@pytest.mark.django_db
def test_rejects_tag_longer_than_model_limit(client):
    response = client.post(
        reverse("link-list"),
        {
            "title": "Useful article",
            "url": "https://example.com/article",
            "tag_names": "x" * 51,
        },
    )

    assert response.status_code == 200
    assert not Link.objects.exists()
    assert b"Tags must be 50 characters or fewer" in response.content


@pytest.mark.django_db
def test_search_matches_notes_and_tags(client):
    link = Link.objects.create(
        title="A page", url="https://example.com/page", note="Keep this for later"
    )
    link.tags.add(Tag.objects.create(name="garden"))
    Link.objects.create(title="Another page", url="https://example.com/other")

    response = client.get(reverse("link-list"), {"q": "garden"})

    assert response.status_code == 200
    assert list(response.context["links"]) == [link]
    note_search = client.get(reverse("link-list"), {"q": "Keep this for later"})
    assert list(note_search.context["links"]) == [link]


@pytest.mark.django_db
def test_status_filter_and_htmx_status_update(client):
    link = Link.objects.create(title="A page", url="https://example.com/page")

    filtered = client.get(reverse("link-list"), {"status": Link.Status.UNREAD})
    assert list(filtered.context["links"]) == [link]

    response = client.post(
        reverse("link-status", args=[link.pk]),
        {"new_status": Link.Status.READ, "status": Link.Status.UNREAD},
        HTTP_HX_REQUEST="true",
    )

    assert response.status_code == 200
    assert b"No links match" in response.content
    link.refresh_from_db()
    assert link.status == Link.Status.READ


@pytest.mark.django_db
def test_status_update_rejects_invalid_values(client):
    link = Link.objects.create(title="A page", url="https://example.com/page")

    response = client.post(
        reverse("link-status", args=[link.pk]), {"new_status": "invalid"}
    )

    assert response.status_code == 400
    link.refresh_from_db()
    assert link.status == Link.Status.UNREAD


@pytest.mark.django_db
def test_edit_updates_link_fields_and_replaces_tags(client):
    link = Link.objects.create(title="A page", url="https://example.com/page")
    link.tags.add(Tag.objects.create(name="old"))

    response = client.post(
        reverse("link-edit", args=[link.pk]),
        {
            "title": "Updated page",
            "url": "https://example.com/updated",
            "note": "Updated note",
            "tag_names": "new",
        },
    )

    assert response.status_code == 302
    link.refresh_from_db()
    assert link.title == "Updated page"
    assert link.note == "Updated note"
    assert list(link.tags.values_list("name", flat=True)) == ["new"]


@pytest.mark.django_db
def test_htmx_delete_removes_link(client):
    link = Link.objects.create(title="A page", url="https://example.com/page")

    response = client.post(
        reverse("link-delete", args=[link.pk]),
        {"status": ""},
        HTTP_HX_REQUEST="true",
    )

    assert response.status_code == 200
    assert b"Your next good read starts here" in response.content
    assert not Link.objects.filter(pk=link.pk).exists()
