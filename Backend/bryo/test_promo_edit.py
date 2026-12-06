"""Organisers can edit a discount code after creating it, e.g. raise how many times it can be used."""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from .models import PromoCode
from .test_payments import make_event

User = get_user_model()


class EditPromoCodeTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(email='owner@example.com')
        self.event = make_event(self.owner, ticket_price=Decimal('5000.00'), capacity=100)
        self.promo = PromoCode.objects.create(
            event=self.event, code='EARLY', discount_type='percentage', amount=Decimal('10'),
            max_redemptions=5, redeemed_count=3,
        )
        self.client = APIClient()
        self.client.force_authenticate(self.owner)
        self.url = f'/api/events/{self.event.slug}/promo-codes/{self.promo.pk}/'

    def test_the_limit_can_be_raised(self):
        res = self.client.patch(self.url, {'max_redemptions': 50}, format='json')
        self.assertEqual(res.status_code, 200)
        self.promo.refresh_from_db()
        self.assertEqual(self.promo.max_redemptions, 50)
        self.assertEqual(self.promo.redeemed_count, 3, 'editing never resets the count')

    def test_the_limit_can_be_removed(self):
        res = self.client.patch(self.url, {'max_redemptions': None}, format='json')
        self.assertEqual(res.status_code, 200)
        self.promo.refresh_from_db()
        self.assertIsNone(self.promo.max_redemptions)

    def test_the_limit_cannot_go_below_what_was_already_used(self):
        res = self.client.patch(self.url, {'max_redemptions': 2}, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertIn('already used this code', str(res.json()))
        self.promo.refresh_from_db()
        self.assertEqual(self.promo.max_redemptions, 5)

    def test_the_limit_can_equal_what_was_used(self):
        self.assertEqual(self.client.patch(self.url, {'max_redemptions': 3}, format='json').status_code, 200)

    def test_the_code_and_discount_can_be_changed(self):
        res = self.client.patch(
            self.url, {'code': ' spring ', 'discount_type': 'fixed', 'amount': '1500'}, format='json',
        )
        self.assertEqual(res.status_code, 200)
        self.promo.refresh_from_db()
        self.assertEqual((self.promo.code, self.promo.discount_type, self.promo.amount), ('SPRING', 'fixed', Decimal('1500')))

    def test_renaming_to_another_codes_name_is_refused(self):
        PromoCode.objects.create(event=self.event, code='TAKEN', amount=Decimal('5'))
        res = self.client.patch(self.url, {'code': 'taken'}, format='json')
        self.assertEqual(res.status_code, 400)
        self.promo.refresh_from_db()
        self.assertEqual(self.promo.code, 'EARLY')

    def test_someone_else_cannot_edit_it(self):
        self.client.force_authenticate(User.objects.create_user(email='stranger@example.com'))
        self.assertEqual(self.client.patch(self.url, {'max_redemptions': 99}, format='json').status_code, 403)
