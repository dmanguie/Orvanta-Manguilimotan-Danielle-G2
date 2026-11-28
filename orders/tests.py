"""
PD3 – Hardening Test Suite for the Orders core feature.
Covers: valid input, invalid input, login required, blocked access
to another user's record, status workflow, role restrictions,
delete confirmation, and total recalculation.

Run with: python manage.py test
"""

from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from accounts.models import User
from customers.models import Customer
from .models import Order, OrderItem, OrderType, OrderStatusHistory


class OrderCoreFeatureTests(TestCase):
    """Core order management tests – PD3 hardening."""

    def setUp(self):
        self.owner = User.objects.create_user(
            username='owner_user',
            email='owner@test.com',
            password='Password123!',
            role=User.OWNER,
            business_name='Orvanta Test Business'
        )
        self.staff = User.objects.create_user(
            username='staff_user',
            email='staff@test.com',
            password='Password123!',
            role=User.STAFF,
            business_name='Orvanta Test Business'
        )
        self.other_owner = User.objects.create_user(
            username='other_user',
            email='other@test.com',
            password='Password123!',
            role=User.OWNER,
            business_name='Other Store'
        )
        self.customer = Customer.objects.create(
            user=self.owner,
            full_name='Juan Dela Cruz',
            email='juan@example.com',
            phone='09181234567'
        )
        self.order_type = OrderType.objects.create(
            user=self.owner,
            type_name='Custom Furniture',
            description='Handmade wooden pieces'
        )
        self.client = Client()

    # ------------------------------------------------------------------ #
    # 1. Valid input – order creation with items and total calculation     #
    # ------------------------------------------------------------------ #
    def test_order_creation_with_items_and_total_calculation(self):
        """TC-01: Creating an order with 2 line items produces the correct
        total and auto-generates an order number."""
        self.client.login(username='owner_user', password='Password123!')
        response = self.client.post(reverse('order_create'), {
            'customer': self.customer.pk,
            'order_type': self.order_type.pk,
            'title': 'Solid Mahogany Dining Table',
            'description': '6-seater dining table with varnished mahogany finish',
            'order_date': '2026-11-16',
            'deadline': '2026-11-30',
            'fulfillment_date': '2026-11-28',
            'notes': 'Deliver to Cebu City warehouse',
            'items-TOTAL_FORMS': '2',
            'items-INITIAL_FORMS': '0',
            'items-MIN_NUM_FORMS': '0',
            'items-MAX_NUM_FORMS': '1000',
            'items-0-item_description': 'Mahogany Dining Table',
            'items-0-quantity': '1',
            'items-0-unit_price': '25000.00',
            'items-1-item_description': 'Matching Dining Chair',
            'items-1-quantity': '6',
            'items-1-unit_price': '2500.00',
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Order.objects.count(), 1)
        order = Order.objects.first()
        self.assertEqual(order.user, self.owner)
        self.assertTrue(order.order_no.startswith('ORD-2026-'))
        self.assertEqual(order.items.count(), 2)
        # 25,000 + (6 * 2,500) = 40,000
        self.assertEqual(order.total_amount, Decimal('40000.00'))
        # Initial status history created
        self.assertEqual(order.status_history.count(), 1)
        self.assertEqual(order.status_history.first().new_status, Order.PENDING)

    # ------------------------------------------------------------------ #
    # 2. Invalid input – deadline before order date                       #
    # ------------------------------------------------------------------ #
    def test_order_validation_deadline_cannot_be_before_order_date(self):
        """TC-02: A deadline earlier than the order date must be rejected
        server-side, keeping the order count at zero."""
        self.client.login(username='owner_user', password='Password123!')
        response = self.client.post(reverse('order_create'), {
            'customer': self.customer.pk,
            'order_type': self.order_type.pk,
            'title': 'Invalid Date Order',
            'order_date': '2026-11-16',
            'deadline': '2026-11-10',  # Before order date!
            'items-TOTAL_FORMS': '1',
            'items-INITIAL_FORMS': '0',
            'items-MIN_NUM_FORMS': '0',
            'items-MAX_NUM_FORMS': '1000',
            'items-0-item_description': 'Item 1',
            'items-0-quantity': '1',
            'items-0-unit_price': '100.00',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Deadline cannot be earlier than the order date')
        self.assertEqual(Order.objects.count(), 0)

    # ------------------------------------------------------------------ #
    # 3. Invalid input – order with no items is rejected                  #
    # ------------------------------------------------------------------ #
    def test_order_creation_requires_at_least_one_item(self):
        """TC-03: Submitting an order form with no line items must fail
        server-side validation (BR-21)."""
        self.client.login(username='owner_user', password='Password123!')
        response = self.client.post(reverse('order_create'), {
            'customer': self.customer.pk,
            'order_type': self.order_type.pk,
            'title': 'No Items Order',
            'order_date': '2026-11-16',
            'items-TOTAL_FORMS': '1',
            'items-INITIAL_FORMS': '0',
            'items-MIN_NUM_FORMS': '0',
            'items-MAX_NUM_FORMS': '1000',
            'items-0-item_description': '',
            'items-0-quantity': '',
            'items-0-unit_price': '',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Order.objects.count(), 0)

    # ------------------------------------------------------------------ #
    # 4. Login required – unauthenticated access redirects to login       #
    # ------------------------------------------------------------------ #
    def test_order_list_requires_login(self):
        """TC-04: An unauthenticated GET to the order list must redirect
        to the login page."""
        response = self.client.get(reverse('order_list'))
        self.assertNotEqual(response.status_code, 200)
        self.assertIn(response.status_code, [301, 302])
        self.assertIn('/login', response['Location'])

    def test_order_create_requires_login(self):
        """TC-05: An unauthenticated POST to order_create must redirect
        to login without creating any record."""
        response = self.client.post(reverse('order_create'), {
            'customer': self.customer.pk,
            'order_type': self.order_type.pk,
            'title': 'Sneaky Order',
            'order_date': '2026-11-16',
            'items-TOTAL_FORMS': '1',
            'items-INITIAL_FORMS': '0',
            'items-MIN_NUM_FORMS': '0',
            'items-MAX_NUM_FORMS': '1000',
            'items-0-item_description': 'Item',
            'items-0-quantity': '1',
            'items-0-unit_price': '100',
        })
        self.assertIn(response.status_code, [301, 302])
        self.assertEqual(Order.objects.count(), 0)

    # ------------------------------------------------------------------ #
    # 5. Blocked access – another user cannot view or edit another's order#
    # ------------------------------------------------------------------ #
    def test_user_data_isolation(self):
        """TC-06: A logged-in user must not see or access another user's
        order – the list excludes it and the detail returns 404."""
        order = Order.objects.create(
            user=self.owner,
            customer=self.customer,
            order_type=self.order_type,
            title='Confidential Order',
            order_date=timezone.now().date(),
        )
        self.client.login(username='other_user', password='Password123!')
        list_response = self.client.get(reverse('order_list'))
        self.assertNotContains(list_response, 'Confidential Order')

        # Direct access to other user's order yields 404
        detail_response = self.client.get(reverse('order_detail', args=[order.pk]))
        self.assertEqual(detail_response.status_code, 404)

    def test_other_user_cannot_edit_order(self):
        """TC-07: A POST to edit another user's order must return 404,
        leaving the record unchanged."""
        order = Order.objects.create(
            user=self.owner,
            customer=self.customer,
            order_type=self.order_type,
            title='Original Title',
            order_date=timezone.now().date(),
        )
        self.client.login(username='other_user', password='Password123!')
        response = self.client.post(reverse('order_edit', args=[order.pk]), {
            'customer': self.customer.pk,
            'order_type': self.order_type.pk,
            'title': 'Hijacked Title',
            'order_date': '2026-11-16',
            'items-TOTAL_FORMS': '1',
            'items-INITIAL_FORMS': '0',
            'items-MIN_NUM_FORMS': '0',
            'items-MAX_NUM_FORMS': '1000',
            'items-0-item_description': 'Fake Item',
            'items-0-quantity': '1',
            'items-0-unit_price': '500',
        })
        self.assertEqual(response.status_code, 404)
        order.refresh_from_db()
        self.assertEqual(order.title, 'Original Title')

    # ------------------------------------------------------------------ #
    # 6. Status workflow and audit history                                 #
    # ------------------------------------------------------------------ #
    def test_order_status_workflow_and_audit_history(self):
        """TC-08: Updating an order's status must persist the change and
        create an audit log entry with correct old/new values."""
        order = Order.objects.create(
            user=self.owner,
            customer=self.customer,
            order_type=self.order_type,
            title='Office Desk',
            order_date=timezone.now().date(),
            status=Order.PENDING
        )
        self.client.login(username='owner_user', password='Password123!')
        response = self.client.post(reverse('order_status_update', args=[order.pk]), {
            'new_status': Order.IN_PROGRESS,
            'remarks': 'Materials sourced, starting assembly',
        })
        self.assertEqual(response.status_code, 302)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.IN_PROGRESS)
        self.assertEqual(order.status_history.count(), 1)
        history_entry = order.status_history.first()
        self.assertEqual(history_entry.old_status, Order.PENDING)
        self.assertEqual(history_entry.new_status, Order.IN_PROGRESS)
        self.assertEqual(history_entry.remarks, 'Materials sourced, starting assembly')

    # ------------------------------------------------------------------ #
    # 7. Role-based access control – staff cannot delete                  #
    # ------------------------------------------------------------------ #
    def test_staff_cannot_delete_order(self):
        """TC-09: A staff user attempting to hard-delete an order must be
        blocked; the record must still exist afterwards."""
        order = Order.objects.create(
            user=self.staff,
            customer=self.customer,
            order_type=self.order_type,
            title='Staff Order',
            order_date=timezone.now().date(),
        )
        self.client.login(username='staff_user', password='Password123!')
        response = self.client.post(reverse('order_delete', args=[order.pk]), {'action': 'delete'})
        self.assertEqual(response.status_code, 302)
        # Order should not be deleted because user is staff
        self.assertTrue(Order.objects.filter(pk=order.pk).exists())

    # ------------------------------------------------------------------ #
    # 8. Invalid input – negative unit price                              #
    # ------------------------------------------------------------------ #
    def test_order_item_negative_price_rejected(self):
        """TC-10: An order item with a negative unit price must be
        rejected by server-side validation."""
        self.client.login(username='owner_user', password='Password123!')
        response = self.client.post(reverse('order_create'), {
            'customer': self.customer.pk,
            'order_type': self.order_type.pk,
            'title': 'Negative Price Test',
            'order_date': '2026-11-16',
            'items-TOTAL_FORMS': '1',
            'items-INITIAL_FORMS': '0',
            'items-MIN_NUM_FORMS': '0',
            'items-MAX_NUM_FORMS': '1000',
            'items-0-item_description': 'Bad Item',
            'items-0-quantity': '1',
            'items-0-unit_price': '-100.00',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Order.objects.count(), 0)

    # ------------------------------------------------------------------ #
    # 9. Valid input – status unchanged does not create history entry     #
    # ------------------------------------------------------------------ #
    def test_status_update_same_status_creates_no_history(self):
        """TC-11: Posting the same status must not add an audit log entry."""
        order = Order.objects.create(
            user=self.owner,
            customer=self.customer,
            order_type=self.order_type,
            title='Status No-op Test',
            order_date=timezone.now().date(),
            status=Order.PENDING
        )
        self.client.login(username='owner_user', password='Password123!')
        self.client.post(reverse('order_status_update', args=[order.pk]), {
            'new_status': Order.PENDING,
            'remarks': '',
        })
        self.assertEqual(order.status_history.count(), 0)

    # ------------------------------------------------------------------ #
    # 10. Delete confirmation page (GET) is accessible by order owner     #
    # ------------------------------------------------------------------ #
    def test_order_delete_confirmation_page_accessible_to_owner(self):
        """TC-12: A GET to the delete confirmation URL must render the
        confirmation template for the order's owner."""
        order = Order.objects.create(
            user=self.owner,
            customer=self.customer,
            order_type=self.order_type,
            title='Delete Confirm Test',
            order_date=timezone.now().date(),
        )
        self.client.login(username='owner_user', password='Password123!')
        response = self.client.get(reverse('order_delete', args=[order.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Delete Confirm Test')

    # ------------------------------------------------------------------ #
    # 11. Owner can hard-delete their own order                           #
    # ------------------------------------------------------------------ #
    def test_owner_can_delete_own_order(self):
        """TC-13: An owner POSTing action=delete on their own order must
        permanently remove the record."""
        order = Order.objects.create(
            user=self.owner,
            customer=self.customer,
            order_type=self.order_type,
            title='Deletable Order',
            order_date=timezone.now().date(),
        )
        self.client.login(username='owner_user', password='Password123!')
        response = self.client.post(reverse('order_delete', args=[order.pk]), {'action': 'delete'})
        self.assertRedirects(response, reverse('order_list'))
        self.assertFalse(Order.objects.filter(pk=order.pk).exists())
