from datetime import timedelta

from django.contrib import admin
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Category, Comment, Location, Post, User


class ReviewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_superuser(username='editor')
        cls.reader = User.objects.create_user(username='reader')
        cls.category = Category.objects.create(title='Книги', slug='books')
        cls.post = Post.objects.create(
            author=cls.author, category=cls.category, title='Роман',
            text='Начало', pub_date=timezone.now() - timedelta(days=1),
        )

    def setUp(self):
        self.client.force_login(self.author)
        self.data = {'title': 'Новое', 'text': 'Текст',
                     'category': self.category.pk}

    def test_publication_dates(self):
        start = timezone.now()
        future = (start + timedelta(days=2)).replace(second=0, microsecond=0)
        dates = ('', '2001-01-01T10:00', future.strftime('%Y-%m-%dT%H:%M'))
        for date in dates:
            with self.subTest(date=date):
                response = self.client.post(
                    reverse('blog:create_post'), dict(self.data, pub_date=date)
                )
                self.assertEqual(response.status_code, 302)
                actual = Post.objects.latest('pk').pub_date
                if date.startswith('2001') or not date:
                    self.assertTrue(start <= actual <= timezone.now())
                else:
                    self.assertEqual(actual, future)

    def test_edit_preserves_date(self):
        original = self.post.pub_date
        self.client.post(
            reverse('blog:edit_post', args=[self.post.pk]),
            dict(self.data, pub_date=original.strftime('%Y-%m-%dT%H:%M')),
        )
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, 'Новое')
        self.assertEqual(self.post.pub_date, original)

    def test_comment_endpoint(self):
        url = reverse('blog:add_comment', args=[self.post.pk])
        self.client.logout()
        data = {'text': 'Ответ'}
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.client.force_login(self.reader)
        self.assertEqual(self.client.get(url).status_code, 405)
        for obj, field, value in (
            (self.post, 'is_published', False),
            (self.category, 'is_published', False),
            (self.post, 'pub_date', timezone.now() + timedelta(days=1)),
        ):
            original = getattr(obj, field)
            setattr(obj, field, value)
            obj.save()
            self.assertEqual(self.client.post(url, data).status_code, 404)
            setattr(obj, field, original)
            obj.save()
        self.assertFalse(Comment.objects.exists())
        self.client.post(url, data)
        self.assertEqual(Comment.objects.get().author, self.reader)

    def test_admin_pagination(self):
        for model_admin in admin.site._registry.values():
            self.assertEqual(model_admin.list_per_page, 10)
        Location.objects.bulk_create(
            [Location(name=str(i)) for i in range(11)]
        )
        url = reverse('admin:blog_location_changelist')
        for page, size in [(1, 10), (2, 1)]:
            response = self.client.get(url, {'p': page})
            self.assertEqual(len(response.context['cl'].result_list), size)

    def test_admin_hide(self):
        location = Location.objects.create(name='А')
        for obj in (self.post, self.category, location):
            url = reverse(f'admin:blog_{obj._meta.model_name}_changelist')
            data = {'action': 'hide', '_selected_action': obj.pk}
            self.client.post(url, data)
            obj.refresh_from_db()
            self.assertFalse(obj.is_published)

    def test_admin_links(self):
        Comment.objects.create(author=self.reader, post=self.post, text='Да')
        url = reverse('admin:blog_comment_changelist')
        response = self.client.get(url)
        for name in ('admin:blog_post_change', 'blog:post_detail'):
            self.assertContains(response, reverse(name, args=[self.post.pk]))

    def test_admin_publication_date(self):
        start = timezone.now()
        url = reverse('admin:blog_post_add')
        data = dict(self.data, author=self.author.pk, is_published='on',
                    pub_date_0='2001-01-01', pub_date_1='10:00:00')
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 302)
        self.assertGreaterEqual(Post.objects.latest('pk').pub_date, start)
