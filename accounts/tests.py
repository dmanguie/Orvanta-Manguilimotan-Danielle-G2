from django.test import TestCase, Client, override_settings
from django.urls import reverse
from .models import User


class AccountAndErrorPageTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username='owner_acc',
            email='owner_acc@example.com',
            password='Password123!',
            role=User.OWNER,
            business_name='Owner Studio',
        )
        self.staff = User.objects.create_user(
            username='staff_acc',
            email='staff_acc@example.com',
            password='Password123!',
            role=User.STAFF,
            business_name='Owner Studio',
        )
        self.client = Client()

    def test_login_redirects_by_role(self):
        res_owner = self.client.post(reverse('login'), {
            'username': 'owner_acc',
            'password': 'Password123!',
        })
        self.assertRedirects(res_owner, reverse('owner_dashboard'))
        self.client.logout()

        res_staff = self.client.post(reverse('login'), {
            'username': 'staff_acc',
            'password': 'Password123!',
        })
        self.assertRedirects(res_staff, reverse('staff_dashboard'))

    def test_staff_blocked_from_owner_dashboard(self):
        self.client.login(username='staff_acc', password='Password123!')
        res = self.client.get(reverse('owner_dashboard'))
        self.assertEqual(res.status_code, 403)

    @override_settings(DEBUG=False, ALLOWED_HOSTS=['testserver', 'localhost', '127.0.0.1'])
    def test_custom_404_page_when_debug_false(self):
        res = self.client.get('/this-route-does-not-exist-12345/')
        self.assertEqual(res.status_code, 404)
        self.assertContains(res, 'Page Not Found', status_code=404)
