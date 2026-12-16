from django import forms

from .models import Link, Tag


class LinkForm(forms.ModelForm):
    tag_names = forms.CharField(
        label="Tags",
        required=False,
        help_text="Separate tags with commas.",
        widget=forms.TextInput(attrs={"placeholder": "design, research, read later"}),
    )

    class Meta:
        model = Link
        fields = ["title", "url", "note"]
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "A useful article"}),
            "url": forms.URLInput(attrs={"placeholder": "https://example.com"}),
            "note": forms.Textarea(
                attrs={
                    "placeholder": "Why did you save this?",
                    "rows": 3,
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields["tag_names"].initial = ", ".join(
                self.instance.tags.values_list("name", flat=True)
            )

    def clean_tag_names(self):
        names = []
        seen = set()
        for value in self.cleaned_data["tag_names"].split(","):
            name = value.strip().casefold()
            if not name or name in seen:
                continue
            if len(name) > 50:
                raise forms.ValidationError("Tags must be 50 characters or fewer.")
            seen.add(name)
            names.append(name)
        return names

    def save(self, commit=True):
        link = super().save(commit=commit)
        if commit:
            self._save_tags()
        else:
            self.save_m2m = self._save_tags
        return link

    def _save_tags(self):
        self.instance.tags.set(
            [
                Tag.objects.get_or_create(name=name)[0]
                for name in self.cleaned_data["tag_names"]
            ]
        )
