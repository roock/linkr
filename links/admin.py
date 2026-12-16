from django.contrib import admin

from .models import Link, Tag


@admin.register(Link)
class LinkAdmin(admin.ModelAdmin):
    list_display = ["title", "url", "status", "created_at"]
    list_filter = ["status", "tags"]
    search_fields = ["title", "url", "note"]
    filter_horizontal = ["tags"]


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    search_fields = ["name"]
