from django.contrib import admin
from django.contrib.auth.admin import GroupAdmin, UserAdmin
from django.contrib.auth.models import Group
from django.urls import reverse
from django.utils.html import format_html

from .constants import POSTS_PER_PAGE
from .forms import PublicationDateForm
from .models import Category, Comment, Location, Post, User

admin.site.empty_value_display = 'Не задано'


class PaginationMixin:
    list_per_page = POSTS_PER_PAGE
    list_max_show_all = POSTS_PER_PAGE


admin.site.unregister((User, Group))


@admin.register(User)
class BlogUserAdmin(PaginationMixin, UserAdmin):
    pass


@admin.register(Group)
class BlogGroupAdmin(PaginationMixin, GroupAdmin):
    pass


class PublishedAdmin(PaginationMixin, admin.ModelAdmin):
    actions = ('hide', 'publish')
    list_editable = ('is_published',)
    list_filter = ('is_published',)

    @admin.action(description='Скрыть выбранное', permissions=['change'])
    def hide(self, request, queryset):
        count = queryset.update(is_published=False)
        self.message_user(request, f'Скрыто записей — {count}')

    @admin.action(description='Опубликовать выбранные записи',
                  permissions=['change'])
    def publish(self, request, queryset):
        count = queryset.update(is_published=True)
        self.message_user(request, f'Опубликовано записей — {count}')


@admin.register(Category)
class CategoryAdmin(PublishedAdmin):
    list_display = ('title', 'slug', 'is_published', 'created_at')
    search_fields = ('title', 'slug')


@admin.register(Location)
class LocationAdmin(PublishedAdmin):
    list_display = ('name', 'is_published', 'created_at')
    search_fields = ('name',)


def post_link(post):
    url = reverse('blog:post_detail', args=(post.pk,))
    return format_html('<a href="{}">На сайте</a>', url)


@admin.register(Post)
class PostAdmin(PublishedAdmin):
    form = PublicationDateForm
    list_display = (
        'title', 'pub_date', 'author', 'category', 'location',
        'is_published', 'publication',
    )
    list_editable = ('is_published', 'category', 'location')
    search_fields = ('title', 'text')
    list_filter = ('category', 'location', 'is_published')

    @admin.display(description='Публикация')
    def publication(self, obj):
        return post_link(obj)


@admin.register(Comment)
class CommentAdmin(PaginationMixin, admin.ModelAdmin):
    list_display = ('text', 'publication', 'author', 'created_at')
    list_select_related = ('post', 'author')
    search_fields = ('text', 'post__title')

    @admin.display(description='Публикация', ordering='post__title')
    def publication(self, obj):
        url = reverse('admin:blog_post_change', args=(obj.post_id,))
        return format_html(
            '<a href="{}">{}</a> · {}', url, obj.post, post_link(obj.post),
        )
