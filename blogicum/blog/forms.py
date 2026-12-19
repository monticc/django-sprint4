from django import forms
from django.contrib.auth import get_user_model
from django.utils import timezone

from .models import Comment, Post

User = get_user_model()


class PublicationDateForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if 'pub_date' in self.fields:
            self.fields['pub_date'].required = False

    def clean_pub_date(self):
        date = self.cleaned_data['pub_date']
        # Правка текста не должна поднимать старый пост в ленте.
        if self.instance.pk and date:
            original = self.instance.pub_date
            if date == original or date == original.replace(microsecond=0):
                return original
            # Поле datetime-local отображает дату с точностью до минуты.
            widget = self.fields['pub_date'].widget
            if (getattr(widget, 'input_type', None) == 'datetime-local'
                    and date == original.replace(second=0, microsecond=0)):
                return original
        now = timezone.now()
        return date if date and date > now else now


class PostForm(PublicationDateForm):
    class Meta:
        model = Post
        fields = ('title', 'text', 'pub_date', 'location', 'category', 'image')
        widgets = {
            'pub_date': forms.DateTimeInput(
                format='%Y-%m-%dT%H:%M',
                attrs={'type': 'datetime-local'},
            ),
        }


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ('text',)


class ProfileEditForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'username', 'email')
