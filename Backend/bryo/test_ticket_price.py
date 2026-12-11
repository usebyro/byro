"""What a ticket shows as its price: what was paid for it, after any discount code."""
from decimal import Decimal

from django.contrib.auth import get_user_model

from .refunds import ticket_price_paid
from .serializers import TicketSerializer
from .test_payments import PaymentTestBase, make_event
from .test_refunds import paid_order

User = get_user_model()


class TicketPricePaidTests(PaymentTestBase):

    def order(self, subtotal, discount=None, seats=2):
        event = make_event(self.owner, ticket_price=Decimal('5000'))
        meta = {'discount_amount': str(discount)} if discount is not None else {}
        payment = paid_order(event, subtotal=subtotal, fee='0.00', seats=seats, metadata=meta)
        return payment.tickets_purchased.order_by('pk')

    def test_a_full_price_ticket_costs_its_listed_price(self):
        for t in self.order('10000.00'):
            self.assertEqual(ticket_price_paid(t), Decimal('5000.00'))

    def test_a_discount_code_is_shared_across_the_orders_tickets(self):
        tickets = self.order('8000.00', discount='2000.00')          # 2 x 5,000 listed, 20% off
        self.assertEqual([ticket_price_paid(t) for t in tickets], [Decimal('4000.00')] * 2)

    def test_a_code_that_makes_it_free_shows_zero(self):
        for t in self.order('0.00', discount='10000.00'):
            self.assertEqual(ticket_price_paid(t), Decimal('0.00'))

    def test_a_ticket_with_no_order_costs_its_listed_price(self):
        t = self.order('10000.00')[0]
        t.payment = None
        self.assertEqual(ticket_price_paid(t), Decimal('5000.00'))

    def test_the_ticket_api_gives_both_the_listed_price_and_what_was_paid(self):
        t = self.order('8000.00', discount='2000.00')[0]
        data = TicketSerializer(t).data
        self.assertEqual(Decimal(data['ticket_price']), Decimal('5000'))
        self.assertEqual(Decimal(data['price_paid']), Decimal('4000.00'))
