from datetime import datetime, time, timedelta
from decimal import Decimal, ROUND_HALF_UP
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.db import models, transaction, IntegrityError
from django.contrib.auth.models import AbstractUser, UserManager
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.conf import settings
from django.utils import timezone
from django.utils.crypto import get_random_string
from django.core.validators import MinValueValidator, MaxValueValidator
import uuid


class CustomUserManager(UserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('The Email field must be set')
        
        email = self.normalize_email(email)
        extra_fields.setdefault('is_staff', False)
        extra_fields.setdefault('is_superuser', False)
        
        user = self.model(email=email, **extra_fields)
        
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
            
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')

        return self.create_user(email, password, **extra_fields)


class CustomUser(AbstractUser):
    username = models.CharField(max_length=150, unique=False, blank=True, null=True)
    email = models.EmailField(unique=True)

    # Legacy Privy-specific field — kept for existing users.
    # New code should use external_id + auth_provider instead.
    privy_id = models.CharField(max_length=255, unique=True, null=True, blank=True)

    # Provider-agnostic identity fields.
    AUTH_PROVIDER_CHOICES = [
        ("workos", "WorkOS"),
        ("privy", "Privy"),
        ("web3auth", "Web3Auth"),
        ("guest", "Guest (ticket checkout, no login)"),
    ]
    auth_provider = models.CharField(
        max_length=50,
        choices=AUTH_PROVIDER_CHOICES,
        default="workos",
        blank=True,
    )
    external_id = models.CharField(max_length=255, unique=True, null=True, blank=True)

    # WorkOS user id ("user_01H..."). The canonical identity key: every
    # authenticated request resolves to a user through this column, so it is
    # indexed and unique. Null only for legacy rows that have not signed in
    # since the cutover.
    workos_id = models.CharField(
        max_length=255, unique=True, null=True, blank=True, db_index=True
    )

    # True once WorkOS confirms the address. Co-host invites are claimed by
    # email, so an unverified address must never be allowed to claim one.
    email_verified = models.BooleanField(default=False)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    objects = CustomUserManager()

    def save(self, *args, **kwargs):
        if not self.username:
            self.username = self.email
        super().save(*args, **kwargs)

    def __str__(self):
        return self.email


class UserProfile(models.Model):
    """
    Extended profile for every user. Auto-created via post_save signal.
    Keeps identity (CustomUser) separate from display/social data.
    """
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile',
        primary_key=True,
    )
    # Self-reported at onboarding ("Discover and Attend Events" vs "Host
    # Event"). Blank for accounts created before this field existed, or that
    # never finished onboarding — do not assume blank means attendee.
    ROLE_CHOICES = [
        ('attendee', 'Attendee'),
        ('organizer', 'Organizer'),
    ]
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, blank=True, db_index=True)
    # On the Byro newsletter (the Zoho Campaigns Newsletter list). New accounts start subscribed;
    # they can opt out in settings or from any email. Changing it syncs to Zoho.
    newsletter_subscribed = models.BooleanField(default=True)

    # How merch buyers receive their order. Pickup is always on, and merch cannot take payment until the
    # organiser says where to collect. Delivery is optional, with an area and a fee that goes to the organiser.
    pickup_address = models.CharField(max_length=255, blank=True)
    pickup_instructions = models.CharField(max_length=300, blank=True)
    # When the pickup address last changed and what it was, so a buyer who ordered earlier can be told.
    pickup_previous_address = models.CharField(max_length=255, blank=True)
    pickup_changed_at = models.DateTimeField(null=True, blank=True)
    delivery_enabled = models.BooleanField(default=False)
    delivery_area = models.CharField(max_length=120, blank=True)
    delivery_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    # Public identity
    display_name = models.CharField(max_length=100, blank=True)
    # Unique handle used in public URLs: /u/<handle>
    handle = models.SlugField(max_length=50, unique=True, null=True, blank=True)
    bio = models.TextField(max_length=500, blank=True)
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    cover_image = models.ImageField(upload_to='covers/', null=True, blank=True)
    location = models.CharField(max_length=100, blank=True)
    website = models.URLField(blank=True)

    # Social links (store handles/usernames, not full URLs, for flexibility)
    twitter = models.CharField(max_length=100, blank=True)
    instagram = models.CharField(max_length=100, blank=True)
    linkedin = models.CharField(max_length=100, blank=True)
    telegram = models.CharField(max_length=100, blank=True)
    whatsapp = models.CharField(max_length=100, blank=True)  # a group or chat link, e.g. chat.whatsapp.com/XXXX
    # Set by Byro admins: stops this organiser sending community messages (Dashboard > Messages).
    messaging_blocked = models.BooleanField(default=False)
    # Set by Byro admins. Hidden: left out of the communities directory (the page still works by link).
    # Verified: Byro has checked this organiser is who they say; shown as a badge.
    hidden_from_directory = models.BooleanField(default=False)
    verified = models.BooleanField(default=False)
    # Set by Byro owners: this organiser's own service fee rate (0.03 = 3%). Empty = the platform default.
    fee_rate_override = models.DecimalField(max_digits=5, decimal_places=4, null=True, blank=True)
    # Notification kinds this person turned off in Settings (bell kinds, plus 'milestone_email').
    muted_notifications = models.JSONField(default=list, blank=True)
    # How this organiser wants ticket sale and merch order emails: every one, a daily summary, or none.
    EMAIL_MODES = [('every', 'Every one'), ('daily', 'Daily summary'), ('off', 'Off')]
    # Settings > Privacy and Account. list_in_directory is the person's own choice; hidden_from_directory
    # stays Byro's moderation switch, so turning this back on never undoes an admin hiding a community.
    list_in_directory = models.BooleanField(default=True)
    show_passport = models.BooleanField(default=True)
    TIME_ZONES = [('Africa/Lagos', 'Lagos (WAT, UTC+1)'), ('Africa/Accra', 'Accra (GMT)'),
                  ('Africa/Nairobi', 'Nairobi (EAT, UTC+3)'), ('Europe/London', 'London (GMT/BST)')]
    timezone = models.CharField(max_length=40, choices=TIME_ZONES, default='Africa/Lagos')
    # The last day (in their own time zone) this person was sent the daily sales summary, so it goes once a day.
    last_sales_summary_on = models.DateField(null=True, blank=True)
    sale_email_mode = models.CharField(max_length=10, choices=EMAIL_MODES, default='every')
    merch_email_mode = models.CharField(max_length=10, choices=EMAIL_MODES, default='every')
    # What kind of community this is, shown beside the location on the community page.
    CATEGORY_CHOICES = [
        ('tech', 'Tech'), ('music', 'Music'), ('fitness', 'Fitness'),
        ('faith', 'Faith'), ('food', 'Food'), ('art_culture', 'Art and culture'),
    ]
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, blank=True)

    # Saved bank details for payout pre-fill
    bank_name = models.CharField(max_length=100, blank=True, default="")
    account_number = models.CharField(max_length=20, blank=True, default="")
    account_name = models.CharField(max_length=100, blank=True, default="")

    # Flag used by frontend to redirect new users to profile setup
    is_complete = models.BooleanField(default=False)

    # Whether this organiser's community/profile is publicly listed
    # (shown on /u/<handle> and any public directory). Asked at onboarding.
    is_public = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile({self.user.email})"


class PrivyUser(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,  
        on_delete=models.CASCADE, 
        related_name='privy_profile'
    )
    privy_id = models.CharField(max_length=255, unique=True)
    email = models.EmailField(null=True, blank=True)
    wallet_address = models.CharField(max_length=255, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_login = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.email or self.wallet_address or self.privy_id or str(self.user_id)


class Payment(models.Model):
    """Track all payments for event registrations"""
    PAYMENT_STATUS = [
        ('pending', 'Pending'),
        ('successful', 'Successful'),
        ('failed', 'Failed'),
        ('abandoned', 'Abandoned'),
    ]
    
    PAYMENT_CHANNEL = [
        ('card', 'Card'),
        ('bank', 'Bank'),
        ('ussd', 'USSD'),
        ('qr', 'QR'),
        ('mobile_money', 'Mobile Money'),
        ('bank_transfer', 'Bank Transfer'),
        ('crypto', 'Crypto'),
    ]
    PROVIDER_PAYSTACK = 'paystack'
    PROVIDER_BACHS = 'bachs'
    PROVIDER_CHOICES = [(PROVIDER_PAYSTACK, 'Paystack'), (PROVIDER_BACHS, 'Bachs')]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.ForeignKey('Event', on_delete=models.CASCADE, related_name='payments')
    tier = models.ForeignKey(
        'TicketTier',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='payments',
    )
    promo_code = models.ForeignKey(
        'PromoCode',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='payments',
    )
    # Customer details
    customer_email = models.EmailField()
    customer_name = models.CharField(max_length=255)
    
    # Payment details
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default='NGN')
    # Byro's service fee rate charged on this order (0.05 = 5%). Kept so later fee changes never alter old orders.
    fee_rate = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.05'))
    
    # Which processor took this order. Verification and refunds always go back to it.
    provider = models.CharField(max_length=20, choices=PROVIDER_CHOICES, default=PROVIDER_BACHS)

    # Paystack fields. paystack_reference is Byro's own order reference (EVT-...), used for
    # every provider: Bachs gets it as the checkout session's `reference`.
    paystack_reference = models.CharField(max_length=255, unique=True)
    paystack_access_code = models.CharField(max_length=255, blank=True, null=True)
    paystack_authorization_url = models.URLField(blank=True, null=True)

    # Bachs fields
    bachs_checkout_id = models.CharField(max_length=64, blank=True, default='', db_index=True)
    bachs_charge_id = models.CharField(max_length=64, blank=True, default='')
    # What the processor really charged, for reconciling Byro's revenue. Bachs only for now.
    # amount_paid is what the buyer was charged (our amount plus the processor's fee when the buyer bears it).
    processor_fee = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    
    # Transaction details
    status = models.CharField(max_length=20, choices=PAYMENT_STATUS, default='pending')
    channel = models.CharField(max_length=20, choices=PAYMENT_CHANNEL, blank=True, null=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    # When the "finish my order" email went out for an unfinished checkout. At most one per payment.
    reminder_sent_at = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['paystack_reference']),
            models.Index(fields=['status', '-created_at']),
        ]
    
    def __str__(self):
        return f"Payment {self.paystack_reference} - {self.status}"





class Refund(models.Model):
    """
    Money returned to a buyer because their event was cancelled.

    One per payment. The amount is the ticket price the buyer paid, after any
    promo discount. Byro's service fee and the payment processor's charge are
    never refunded (see bryo/refunds.py for the arithmetic).
    """
    STATUS_AWAITING = 'awaiting'          # recorded when the event was cancelled; waits for a Byro admin to send it
    STATUS_PENDING = 'pending'            # approved by an admin, queued to send to Paystack
    STATUS_SUBMITTING = 'submitting'      # being sent right now
    STATUS_PROCESSING = 'processing'      # Paystack accepted it and is returning the money
    STATUS_PROCESSED = 'processed'        # the money has gone back
    STATUS_FAILED = 'failed'              # Paystack could not refund it
    STATUS_NEEDS_ATTENTION = 'needs_attention'  # needs a person (Paystack or us)
    STATUS_CHOICES = [
        (STATUS_AWAITING, 'Awaiting approval'),
        (STATUS_PENDING, 'Pending'),
        (STATUS_SUBMITTING, 'Submitting'),
        (STATUS_PROCESSING, 'Processing'),
        (STATUS_PROCESSED, 'Processed'),
        (STATUS_FAILED, 'Failed'),
        (STATUS_NEEDS_ATTENTION, 'Needs attention'),
    ]

    payment = models.OneToOneField('Payment', on_delete=models.CASCADE, related_name='refund')
    # Set when Byro support refunds one order (the event itself is not cancelled). Shown to the buyer.
    reason = models.CharField(max_length=300, blank=True, default='')
    event = models.ForeignKey('Event', on_delete=models.CASCADE, related_name='refunds')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default='NGN')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_AWAITING)
    paystack_refund_id = models.CharField(max_length=64, blank=True, default='')
    bachs_refund_id = models.CharField(max_length=64, blank=True, default='')
    failure_reason = models.CharField(max_length=500, blank=True, default='')
    attempts = models.PositiveIntegerField(default=0)
    last_attempt_at = models.DateTimeField(null=True, blank=True)
    arranged_notified_at = models.DateTimeField(null=True, blank=True)  # told: the event is cancelled and a refund is being arranged
    notified_at = models.DateTimeField(null=True, blank=True)           # told: the refund has been sent
    processed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['created_at']
        indexes = [models.Index(fields=['event', 'status'])]

    def __str__(self):
        return f"Refund {self.amount} for {self.payment.paystack_reference} - {self.status}"


class WaitList(models.Model):
    email = models.EmailField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)




class Event(models.Model):
    EVENT_VISIBILITY_CHOICES = [
        ('public', 'Public'),
        ('private', 'Private'),
    ]
    
    # The "Create event" category picker sends one of these values directly
    # (its display labels differ from these — e.g. it shows "Concerts" for
    # `entertainment`, "Sports" for `fitness`, "Nightlife" for `art_culture`,
    # and "Conferences" for `conference`). Keep this list as the single
    # source of truth; a category the picker doesn't (yet) offer a button
    # for can still be set here without introducing a duplicate slug.
    CATEGORY_CHOICES = [
        ('entertainment', 'Entertainment'),
        ('fitness', 'Fitness'),
        ('art_culture', 'Art & Culture'),
        ('nightlife', 'Nightlife'),
        ('conference', 'Conference'),
        ('web3_crypto', 'Web3 & Crypto'),
        ('technology', 'Technology'),
        ('other', 'Other'),
    ]

    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=50, unique=True, blank=True, null=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='owned_events',
        null=True, blank=True,
        help_text="The user who created and owns this event"
    )
    
    # New: Category field for filtering
    category = models.CharField(
        max_length=20, 
        choices=CATEGORY_CHOICES, 
        default='other',
        db_index=True,  # Add index for faster searches
        help_text="Event category for filtering"
    )
    
    # Set by Byro admins: shown first on the landing page and Discover until this time.
    featured_until = models.DateTimeField(null=True, blank=True, db_index=True)
    # Set by Byro admins: the processor for this event's new paid orders. Blank follows the platform setting.
    payment_provider = models.CharField(max_length=10, blank=True, default='')

    day = models.DateField()
    time_from = models.TimeField()
    time_to = models.TimeField()
    location = models.CharField(max_length=255)
    # When on, the address (and online link) is shown only to people holding a ticket, the
    # organiser, accepted co-hosts and staff. Everyone else sees that it is shared after they book.
    address_private = models.BooleanField(default=False)
    description = models.TextField()
    virtual_link = models.URLField(blank=True, null=True)
    ticket_price = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        default=0.00
    )
    # Overall limit on seats for the event (its venue). Empty means unlimited.
    # Tiers can have their own limits inside this one; a purchase must fit both.
    capacity = models.IntegerField(blank=False, null=True)
    # Most tickets one buyer can get in a single order, for an event with NO tiers.
    # When an event has tiers, each tier sets its own limit (TicketTier.max_tickets_per_person).
    max_tickets_per_person = models.PositiveSmallIntegerField(
        default=5, validators=[MinValueValidator(1), MaxValueValidator(10)]
    )
    transferable = models.BooleanField(default=False)
    show_remaining_count = models.BooleanField(
        default=False,
        help_text="If enabled, expose remaining ticket counts to attendees"
    )
    # When on, ticket checkout shows a phone number box. Buyers can always leave it empty.
    # db_default lets the previous release keep creating events while a deploy rolls out.
    collect_phone = models.BooleanField(default=False, db_default=False)
    pass_fee_to_attendee = models.BooleanField(
        default=True,
        help_text="If enabled, Byro's service fee is added to the attendee's ticket price. If disabled, the fee is deducted from the organizer's payout instead."
    )
    event_image = models.ImageField(
        upload_to='event_images/', 
        null=True, 
        blank=True
    )
    visibility = models.CharField(max_length=10, choices=EVENT_VISIBILITY_CHOICES, default='public')
    timezone = models.CharField(
        max_length=50, 
        default='GMT+0:00 Lagos'
    )
    hosted_by = models.CharField(max_length=200, default='Byro africa')
    is_active = models.BooleanField(default=True)
    # A draft is visible only to its host and co-hosts, and cannot sell tickets.
    # Distinct from visibility='private', which is unlisted but still purchasable
    # by anyone holding the link.
    is_draft = models.BooleanField(default=False)
    # Set by Byro admins: the event stays up and existing tickets work, but no new tickets can be bought.
    sales_closed = models.BooleanField(default=False)
    # Set when the organiser cancels the event. Cancelling voids every ticket
    # and refunds paid ones (see bryo/refunds.py). It is the only moment Byro
    # refunds anyone: buyers cannot ask for refunds.
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancel_reason = models.CharField(max_length=500, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Reminder/notification bookkeeping — set by the send_event_reminders
    # management command and the ticket-sales milestone check, so re-runs
    # don't re-send the same email.
    # Set once followers have been emailed about this event, so a later edit or
    # re-publish never emails them twice.
    followers_notified_at = models.DateTimeField(null=True, blank=True)
    reminder_sent_at = models.DateTimeField(
        null=True, blank=True,
        help_text="When the 24h-before attendee/organizer reminder was sent"
    )
    # Set once the morning-after 'Thanks for coming' emails have gone out (send_event_reminders).
    thanks_sent_at = models.DateTimeField(null=True, blank=True)
    milestones_notified = models.JSONField(
        default=list, blank=True,
        help_text="Ticket-sold milestone thresholds already emailed to the organizer"
    )

    def save(self, *args, **kwargs):
        if self.slug:
            super().save(*args, **kwargs)
            return

        # Slug is unique at the DB level, so retry on collision instead of
        # relying on a check-then-set exists() call, which races under
        # concurrent creates and can let two events land on the same slug.
        attempts = 10
        for attempt in range(attempts):
            self.slug = get_random_string(6)
            try:
                with transaction.atomic():
                    super().save(*args, **kwargs)
                return
            except IntegrityError:
                if attempt == attempts - 1:
                    raise
    
    def is_cohost(self, user):
        """
        True only for an *accepted* co-host.

        Pending invites carry user=NULL so they could not match a real user
        anyway, but the status filter is stated explicitly here so that a future
        code path which attaches a user without accepting cannot quietly grant
        edit rights. Every co-host access check goes through this method.
        """
        if user is None or not user.is_authenticated:
            return False
        return self.cohosts.filter(
            user=user, status=EventCoHost.STATUS_ACCEPTED
        ).exists()

    def cohost_role(self, user):
        """The accepted co-host's role ('manager' or 'checkin'), else None."""
        if user is None or not user.is_authenticated:
            return None
        grant = self.cohosts.filter(
            user=user, status=EventCoHost.STATUS_ACCEPTED
        ).only('role').first()
        return grant.role if grant else None

    def can_manage(self, user):
        """Owner, or a co-host with the manager role: edit the event, tickets, discounts."""
        if user is None or not user.is_authenticated:
            return False
        return self.owner == user or self.cohost_role(user) == EventCoHost.ROLE_MANAGER

    def can_check_in(self, user):
        """Owner or any accepted co-host: see the guest list and check people in."""
        return self.is_owner_or_cohost(user)

    def sold_seats(self):
        """Seats taken: one ticket row per attendee, paid or free."""
        return self.tickets.filter(payment_status__in=['paid', 'free']).count()

    def effective_capacity(self):
        """
        The number of seats that can be sold, or None when unlimited.
        The event's own limit wins; otherwise, when tiers exist and every one of
        them has a limit, the total of those limits. Any unlimited tier (or no
        limits at all) means unlimited.
        """
        if self.capacity:
            return self.capacity
        caps = [t.capacity for t in self.tiers.all()]  # .all() so a prefetched list is reused
        if caps and all(c is not None for c in caps):
            return sum(caps)
        return None

    def ends_at(self):
        """
        When the event is over, in its own timezone. Same rule as the event page (frontend/src/lib/eventStatus.ts):
        no end time means the end of the start day, and an end time before the start time means the next morning.
        """
        try:
            zone = ZoneInfo(self.timezone or 'Africa/Lagos')
        except (ZoneInfoNotFoundError, ValueError, OSError):  # an old text label such as "GMT+0:00 Lagos"
            zone = ZoneInfo('Africa/Lagos')
        end = datetime.combine(self.day, self.time_to or time(23, 59, 59), tzinfo=zone)
        if self.time_from and self.time_to and self.time_to < self.time_from:
            end += timedelta(days=1)
        return end

    def has_ended(self):
        return bool(self.day) and timezone.now() > self.ends_at()

    def is_sold_out(self):
        """True once no more tickets can be bought: the event is full, or every tier is."""
        cap = self.effective_capacity()
        if cap is not None and self.sold_seats() >= cap:
            return True
        tiers = list(self.tiers.all())
        return bool(tiers) and all(t.capacity is not None and t.remaining() == 0 for t in tiers)

    def is_owner_or_cohost(self, user):
        """Check if user is owner or co-host of this event"""
        if not user.is_authenticated:
            return False
        if self.owner == user:
            return True
        return self.is_cohost(user)
    
    
    def where_to_go(self):
        """The venue, the joining link, or both, for a ticket holder's calendar."""
        return ' · '.join(filter(None, [self.location, self.virtual_link]))

    def can_see_address(self, user):
        """Whether `user` may see where this event is. Always true unless the organiser made it private."""
        return not self.address_private or self.has_ticket_access(user)

    def costs_money(self):
        """Whether any ticket for this event has a price."""
        return bool(self.ticket_price and self.ticket_price > 0) or any(t.price > 0 for t in self.tiers.all())

    def can_see_link(self, user):
        """Whether `user` may see the joining link. Paid events keep it for ticket holders even when the organiser
        hasn't made it private, since the link is what people are paying for."""
        return not (self.address_private or self.costs_money()) or self.has_ticket_access(user)

    def has_ticket_access(self, user):
        """Whether `user` holds a ticket, or is the organiser, an accepted co-host or staff."""
        if user is None or not getattr(user, 'is_authenticated', False):
            return False
        if user.is_staff or user.is_superuser or self.owner_id == user.pk or self.is_cohost(user):
            return True
        return self.tickets.filter(payment_status__in=['paid', 'free']).filter(
            models.Q(user=user) | models.Q(current_owner_email__iexact=user.email)
        ).exists()

    def get_user_role(self, user):
        """
        Determine user's role for this event
        Returns dict with role info and permissions
        
        Handles:
        - Anonymous users (None or not authenticated)
        - Event owner
        - Co-hosts
        - Regular authenticated users
        """
        # Handle anonymous/unauthenticated users
        if user is None or not user.is_authenticated:
            return {
                'role': 'guest',
                'is_owner': False,
                'is_cohost': False,
                'can_edit': False,
                'can_delete': False,
                'can_manage_cohosts': False,
                'can_check_in': False,
                'can_register': True,
            }
        
        # Check if user is the owner
        if self.owner == user:
            return {
                'role': 'owner',
                'is_owner': True,
                'is_cohost': False,
                'can_edit': True,
                'can_delete': True,
                'can_manage_cohosts': True,
                'can_check_in': True,
                'can_register': True,
            }
        
        # Check if user is a co-host
        cohost_role = self.cohost_role(user)
        if cohost_role:
            return {
                'role': 'cohost',
                'cohost_role': cohost_role,
                'is_owner': False,
                'is_cohost': True,
                'can_edit': cohost_role == EventCoHost.ROLE_MANAGER,
                'can_delete': False,
                'can_manage_cohosts': False,
                'can_check_in': True,
                'can_register': True,
            }
        
        return {
            'role': 'user',
            'is_owner': False,
            'is_cohost': False,
            'can_edit': False,
            'can_delete': False,
            'can_manage_cohosts': False,
            'can_check_in': False,
            'can_register': True,
        }
    class Meta:
        db_table = 'bryo_event'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['category', '-created_at']),  
            models.Index(fields=['is_active', '-created_at']), 
        ]

    def __str__(self):
        return f"{self.name} - {self.owner.email if self.owner else 'No owner'}"


class TeamMember(models.Model):
    """
    Someone an organiser has on their whole team (Settings > Team).

    The team is the source for the Team page; access itself is still the per-event
    EventCoHost grants, which are created for every one of the organiser's events (and for each new
    event). So every permission check keeps working unchanged. The role is a co-host (manager) or
    door staff (check-in only). The owner is the organiser, not a row here.
    """
    STATUS_PENDING = 'pending'
    STATUS_ACCEPTED = 'accepted'

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='team_members')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                             related_name='team_memberships')
    invited_email = models.EmailField(db_index=True)  # kept lower case
    role = models.CharField(max_length=20, choices=[('manager', 'Co-host'), ('checkin', 'Door staff')], default='manager')
    status = models.CharField(max_length=20, default=STATUS_PENDING, db_index=True)
    added_at = models.DateTimeField(auto_now_add=True)
    accepted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['added_at']
        constraints = [models.UniqueConstraint(fields=['owner', 'invited_email'], name='unique_team_member')]

    def __str__(self):
        return f"{self.invited_email} on {self.owner_id}'s team ({self.role})"


class EventCoHost(models.Model):
    """
    Event co-host grant.

    A row can exist before its person does: organisers invite by email, and the
    invitee may never have signed in. Those rows are `pending` with a null
    `user`, and are claimed at sign-in once WorkOS has verified the address.

    A pending row grants nothing — every access check filters on
    status=ACCEPTED. See Event.get_user_role and the permission classes.
    """
    STATUS_PENDING = 'pending'
    STATUS_ACCEPTED = 'accepted'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_ACCEPTED, 'Accepted'),
    ]

    # What an accepted co-host may do. Managers can run the event (edit it,
    # tickets, discounts, guest list, check-in). Check-in staff can only see
    # the guest list and check people in. Only the owner can delete the event,
    # manage co-hosts, or receive revenue.
    ROLE_MANAGER = 'manager'
    ROLE_CHECKIN = 'checkin'
    ROLE_CHOICES = [
        (ROLE_MANAGER, 'Manager'),
        (ROLE_CHECKIN, 'Check-in only'),
    ]

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='cohosts')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='cohosted_events',
        null=True,
        blank=True,
    )
    # The address the organiser invited. Kept even after the invite is claimed,
    # so the grant remains auditable.
    invited_email = models.EmailField(blank=True, default='', db_index=True)
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=STATUS_ACCEPTED, db_index=True
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_MANAGER)
    added_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='added_cohosts'
    )
    added_at = models.DateTimeField(auto_now_add=True)
    accepted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-added_at']
        constraints = [
            # One grant per person per event, once they exist.
            models.UniqueConstraint(
                fields=['event', 'user'],
                condition=models.Q(user__isnull=False),
                name='unique_cohost_per_event',
            ),
            # And one outstanding invite per address per event.
            models.UniqueConstraint(
                fields=['event', 'invited_email'],
                condition=models.Q(user__isnull=True),
                name='unique_pending_cohost_invite_per_event',
            ),
        ]

    def __str__(self):
        who = self.user.email if self.user else f"{self.invited_email} (pending)"
        return f"{who} - Co-host of {self.event.name}"



class NewsletterSignup(models.Model):
    """
    Someone who asked for the Byro newsletter and has not confirmed yet.

    The link goes to the address they typed, so opening it proves it is theirs. Only then are they
    added to the Zoho Campaigns Newsletter list. A row exists per confirmation email sent.
    """
    email = models.EmailField(db_index=True)
    first_name = models.CharField(max_length=100, blank=True, default='')
    last_name = models.CharField(max_length=100, blank=True, default='')
    token = models.CharField(max_length=64, unique=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    confirmed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Newsletter signup {self.email}"

    @property
    def state(self):
        if self.confirmed_at:
            return 'confirmed'
        if self.expires_at <= timezone.now():
            return 'expired'
        return 'live'


class EmailChange(models.Model):
    """
    A staff-requested change of the email on someone's account, waiting for the new address to confirm.

    The link goes to the NEW address, so opening it proves the person owns it. Nothing changes
    until then. Live while unconfirmed, unrevoked and unexpired; a newer request for the same
    account revokes the older one.
    """
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='email_changes')
    old_email = models.EmailField()
    new_email = models.EmailField()
    token = models.CharField(max_length=64, unique=True, db_index=True)
    reason = models.CharField(max_length=255, blank=True, default='')
    requested_by_email = models.EmailField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Email change {self.old_email} -> {self.new_email}"

    @property
    def state(self):
        if self.confirmed_at:
            return 'confirmed'
        if self.revoked_at:
            return 'revoked'
        if self.expires_at <= timezone.now():
            return 'expired'
        return 'live'


class EventClaim(models.Model):
    """
    A pitched event waiting for its organiser.

    Byro staff build a draft event, then send the organiser a link carrying
    `token`. Nothing changes on the event until that person signs in and claims
    it, which makes them the owner. The link is the credential, so the address
    they sign in with need not match `email`; who claimed it is recorded.

    A claim is live while it is unclaimed, unrevoked and unexpired. Sending a
    new one for the same event revokes the old one.
    """
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='claims')
    email = models.EmailField()
    token = models.CharField(max_length=64, unique=True, db_index=True)
    created_by_email = models.EmailField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)
    claimed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='claimed_events',
    )
    claimed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Claim of {self.event.name} for {self.email}"

    @property
    def state(self):
        if self.claimed_at:
            return 'claimed'
        if self.revoked_at:
            return 'revoked'
        if self.expires_at <= timezone.now():
            return 'expired'
        return 'live'


class EventFormQuestion(models.Model):
    """
    Custom registration questions that an organiser adds to their event.
    e.g. "What is your shirt size?", "Which session will you attend?"
    """
    QUESTION_TYPES = [
        ('text', 'Short Text'),
        ('textarea', 'Long Text'),
        ('select', 'Dropdown'),
        ('checkbox', 'Checkbox (multiple)'),
        ('radio', 'Radio (single)'),
        ('yesno', 'Yes or no'),
    ]

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='form_questions')
    question = models.CharField(max_length=255)
    question_type = models.CharField(max_length=20, choices=QUESTION_TYPES, default='text')
    # For select/checkbox/radio — store list of option strings as JSON
    options = models.JSONField(default=list, blank=True)
    required = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.event.name} — {self.question}"


class TicketTier(models.Model):
    """
    A priced/capacity tier for an event (e.g. "General Admission", "VIP").
    Events with no tiers fall back to Event.ticket_price / Event.capacity.
    """
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='tiers')
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    # Short note from the organiser shown to buyers under the tier name.
    description = models.CharField(max_length=200, blank=True, default='')
    # Total tickets available for this tier. Null = unlimited.
    capacity = models.PositiveIntegerField(null=True, blank=True)
    # People admitted per ticket in this tier (e.g. a "Group of 4" = 4).
    # Each admitted person still becomes a separate Ticket row (own QR).
    admits_count = models.PositiveIntegerField(default=1)
    # Fewest tickets one buyer must take of THIS tier in one order. 2 with a
    # maximum of 2 makes a couples ticket that can only be bought as a pair.
    min_tickets_per_person = models.PositiveSmallIntegerField(
        default=1, validators=[MinValueValidator(1), MaxValueValidator(10)],
    )
    # Most tickets one buyer can get of THIS tier in a single order (1 to 10).
    # Empty means no per-order limit for the tier (its capacity still applies).
    # Defaults to 5 so existing tiers keep the cap the checkout used to enforce.
    max_tickets_per_person = models.PositiveSmallIntegerField(
        null=True, blank=True, default=5,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
    )
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order', 'created_at']

    def sold_count(self):
        return self.tickets.filter(payment_status__in=['paid', 'free']).count()

    def remaining(self):
        if self.capacity is None:
            return None
        return max(self.capacity - self.sold_count(), 0)

    def __str__(self):
        return f"{self.event.name} - {self.name}"


class PromoCode(models.Model):
    """A discount code an organiser can hand out for one event."""

    DISCOUNT_FIXED = 'fixed'
    DISCOUNT_PERCENTAGE = 'percentage'
    DISCOUNT_TYPES = [
        (DISCOUNT_FIXED, 'Fixed amount (NGN)'),
        (DISCOUNT_PERCENTAGE, 'Percentage'),
    ]

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='promo_codes')
    code = models.CharField(max_length=32)
    discount_type = models.CharField(max_length=10, choices=DISCOUNT_TYPES, default=DISCOUNT_FIXED)
    # NGN amount for `fixed`, or 0-100 for `percentage`.
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    max_redemptions = models.PositiveIntegerField(
        null=True, blank=True, help_text="Blank = unlimited"
    )
    redeemed_count = models.PositiveIntegerField(default=0)
    active = models.BooleanField(default=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('event', 'code')
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        self.code = self.code.strip().upper()
        super().save(*args, **kwargs)

    def is_valid(self):
        if not self.active:
            return False
        if self.expires_at and timezone.now() > self.expires_at:
            return False
        if self.max_redemptions is not None and self.redeemed_count >= self.max_redemptions:
            return False
        return True

    def compute_discount(self, subtotal):
        """Discount in NGN for a given subtotal, never more than the subtotal itself."""
        subtotal = Decimal(str(subtotal))
        if self.discount_type == self.DISCOUNT_PERCENTAGE:
            discount = subtotal * self.amount / Decimal('100')
        else:
            discount = self.amount
        discount = discount.quantize(Decimal('1'), rounding=ROUND_HALF_UP)
        return min(discount, subtotal)

    def __str__(self):
        return f"{self.code} ({self.event.slug})"


class MerchItem(models.Model):
    """
    A merch item an organiser lists on their public community page
    (/u/<handle>). Byro doesn't take payment for these yet — `purchase_link`
    points buyers to wherever the organiser actually sells it (a form, DM,
    external store, etc).
    """
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='merch_items',
    )
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    image = models.ImageField(upload_to='merch/', null=True, blank=True)
    purchase_link = models.URLField(blank=True, help_text="Where buyers go to purchase this item")
    stock = models.PositiveIntegerField(null=True, blank=True, help_text="Blank = unlimited")
    # What a buyer picks between, for example sizes ["S", "M", "L"] or colours. Empty = nothing to pick.
    options = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True, help_text="Shown on the public profile when on")
    # Set by Byro admins. A removed item never shows publicly, whatever the organiser sets.
    removed_by_admin = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} ({self.owner_id})"


class MerchPhoto(models.Model):
    """
    One photo of a merch item; an item can have several, shown as a slideshow.
    The first (lowest position) is the cover and is mirrored into MerchItem.image,
    so anything that reads `image` keeps working.
    """
    item = models.ForeignKey(MerchItem, on_delete=models.CASCADE, related_name='photos')
    image = models.ImageField(upload_to='merch/')
    position = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['position', 'id']

    def __str__(self):
        return f"Photo {self.position} of merch {self.item_id}"


class MerchOrder(models.Model):
    """
    One merch purchase, paid through Paystack and fulfilled by the organiser by pickup or delivery.

    Money: the buyer pays items + delivery fee (+ Paystack's own charge). Byro's fee comes off the items,
    so the organiser earns `earnings` = items - Byro fee + delivery fee. Those earnings reach the
    organiser's withdrawable balance only once the order is complete and its safety window has passed
    (see bryo/merch.py): `release_at` is that moment, and stays empty until the order is far enough along.
    """
    FULFIL_PICKUP = 'pickup'
    FULFIL_DELIVERY = 'delivery'
    FULFIL_CHOICES = [(FULFIL_PICKUP, 'Pickup'), (FULFIL_DELIVERY, 'Delivery')]

    PENDING = 'pending'          # created, waiting for the buyer to pay (stock is held for a few minutes)
    FAILED = 'failed'            # the payment did not go through
    PAID = 'paid'                # paid; the organiser has not started
    PACKED = 'packed'            # delivery: packed
    SHIPPED = 'shipped'          # delivery: on its way
    DELIVERED = 'delivered'      # delivery: done
    READY = 'ready'              # pickup: waiting to be collected
    PICKED_UP = 'picked_up'      # pickup: done
    CANCELLED = 'cancelled'      # cancelled; refund not needed or not started
    REFUND_PROCESSING = 'refund_processing'  # cancelled, and the money is on its way back to the buyer
    REFUNDED = 'refunded'        # the money went back
    STATUS_CHOICES = [
        (PENDING, 'Awaiting payment'), (FAILED, 'Payment failed'), (PAID, 'Paid'), (PACKED, 'Packed'),
        (SHIPPED, 'Shipped'), (DELIVERED, 'Delivered'), (READY, 'Ready for pickup'), (PICKED_UP, 'Picked up'),
        (CANCELLED, 'Cancelled'), (REFUND_PROCESSING, 'Refund on its way'), (REFUNDED, 'Refunded'),
    ]

    seller = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='merch_orders_received')
    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='merch_orders',
    )
    buyer_name = models.CharField(max_length=255)
    buyer_email = models.EmailField()
    buyer_phone = models.CharField(max_length=40, blank=True)
    buyer_note = models.CharField(max_length=300, blank=True)

    fulfilment = models.CharField(max_length=10, choices=FULFIL_CHOICES)
    delivery_address = models.TextField(blank=True)
    delivery_area = models.CharField(max_length=120, blank=True)  # the area the seller covered when this was ordered
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=PENDING, db_index=True)

    # Money, all in naira. `amount` is what we ask Paystack for (items + delivery); Paystack adds its charge on top.
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    delivery_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    fee_rate = models.DecimalField(max_digits=5, decimal_places=4)
    service_fee = models.DecimalField(max_digits=10, decimal_places=2)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default='NGN')

    paystack_reference = models.CharField(max_length=255, unique=True)
    paystack_access_code = models.CharField(max_length=255, blank=True)
    channel = models.CharField(max_length=20, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    # How the buyer looks the order up without an account, and the short code they show at pickup.
    access_token = models.CharField(max_length=64, unique=True)
    pickup_code = models.CharField(max_length=6)  # 6 digits for new orders; older ones have 4
    ref_code = models.CharField(max_length=12, unique=True, null=True, blank=True, editable=False)   # BY-K7M4QX, what people see and quote
    code_verified = models.BooleanField(default=False)  # the organiser confirmed the buyer's code at pickup
    code_attempts = models.PositiveSmallIntegerField(default=0)  # wrong codes entered; the code stops being accepted after a few

    courier = models.CharField(max_length=120, blank=True)
    tracking = models.CharField(max_length=120, blank=True)
    packed_at = models.DateTimeField(null=True, blank=True)
    ready_at = models.DateTimeField(null=True, blank=True)
    shipped_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    picked_up_at = models.DateTimeField(null=True, blank=True)

    # When the earnings can be withdrawn. Empty until the order is ready or shipped.
    release_at = models.DateTimeField(null=True, blank=True)
    reminded_at = models.DateTimeField(null=True, blank=True)  # told the organiser an unstarted order is waiting
    released_notified_at = models.DateTimeField(null=True, blank=True)  # told the organiser the money is now available

    # A buyer's reported problem puts the earnings on hold until Byro decides.
    report_reason = models.CharField(max_length=20, blank=True)
    report_note = models.CharField(max_length=500, blank=True)
    reported_at = models.DateTimeField(null=True, blank=True)
    report_resolved_at = models.DateTimeField(null=True, blank=True)
    report_outcome = models.CharField(max_length=20, blank=True)  # 'release' or 'refund'

    cancel_reason = models.CharField(max_length=300, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    refund_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    paystack_refund_id = models.CharField(max_length=64, blank=True)
    refund_failure = models.CharField(max_length=500, blank=True)
    refunded_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['seller', 'status'])]

    # Letters and digits that are hard to mix up when read out: no 0/O, 1/I/L.
    REF_ALPHABET = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789'

    @classmethod
    def new_ref_code(cls):
        import secrets
        while True:
            code = 'BY-' + ''.join(secrets.choice(cls.REF_ALPHABET) for _ in range(6))
            if not cls.objects.filter(ref_code=code).exists():
                return code

    def save(self, *args, **kwargs):
        if not self.ref_code:
            self.ref_code = self.new_ref_code()
        super().save(*args, **kwargs)

    @property
    def ref(self):
        return self.ref_code or f"BY-{self.pk:04d}"

    @property
    def is_pickup(self):
        return self.fulfilment == self.FULFIL_PICKUP

    @property
    def on_hold(self):
        return self.reported_at is not None and self.report_resolved_at is None

    @property
    def earnings(self):
        """What the organiser earns from this order: items less Byro's fee, plus the delivery fee."""
        return self.subtotal - self.service_fee + self.delivery_fee

    def __str__(self):
        return f"{self.ref} ({self.status})"


class MerchOrderItem(models.Model):
    order = models.ForeignKey(MerchOrder, on_delete=models.CASCADE, related_name='lines')
    item = models.ForeignKey('MerchItem', on_delete=models.SET_NULL, null=True, blank=True, related_name='order_lines')
    name = models.CharField(max_length=120)       # kept as bought, so edits or deletes never rewrite history
    option = models.CharField(max_length=60, blank=True)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)

    @property
    def total(self):
        return self.unit_price * self.quantity

    def __str__(self):
        return f"{self.name} x{self.quantity}"


class Ticket(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='tickets')
    ticket_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    tier = models.ForeignKey(
        TicketTier,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tickets',
        help_text="Null = event has no tiers (legacy flat pricing)",
    )
    # The payment that produced this ticket. A single payment can cover
    # several tickets (quantity > 1), so this is a plain FK, not 1-to-1.
    payment = models.ForeignKey(
        'Payment',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tickets_purchased',
    )

    # The buyer ticked the marketing box at checkout while signed out (a guest registration).
    # Only these buyers are ever sent to the Zoho Attendees list (tagged guest); zoho_synced_at says it was done.
    marketing_consent = models.BooleanField(default=False)
    zoho_synced_at = models.DateTimeField(null=True, blank=True)

    # Link to authenticated user account (null = guest registration)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tickets',
    )

    original_owner_name = models.CharField(max_length=255)
    original_owner_email = models.EmailField()
    current_owner_name = models.CharField(max_length=255)
    current_owner_email = models.EmailField()
    # The phone number the buyer gave at checkout, kept on the seat the buyer holds (not on seats bought for others).
    phone = models.CharField(max_length=40, blank=True)
    is_transferred = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    transferred_at = models.DateTimeField(null=True, blank=True)
    payment_status = models.CharField(
        max_length=20,
        choices=[
            ('free', 'Free'),
            ('pending', 'Payment Pending'),
            ('paid', 'Paid'),
            ('failed', 'Payment Failed'),
            # The event was cancelled. 'refunded' tickets were paid for (the
            # money's progress lives on the payment's Refund); 'cancelled'
            # tickets were free or unpaid.
            ('refunded', 'Refunded (event cancelled)'),
            ('cancelled', 'Cancelled (event cancelled)'),
        ],
        default='free',
    )
    # When the holder was told the event was cancelled (so nobody is emailed twice).
    cancellation_notified_at = models.DateTimeField(null=True, blank=True)

    # Check-in
    checked_in = models.BooleanField(default=False)
    checked_in_at = models.DateTimeField(null=True, blank=True)
    # UUID embedded in QR code; scanned at the door to trigger check-in.
    # null=True only exists to satisfy the migration for existing rows;
    # new rows always get a uuid4 via the pre-save signal in apps.py.
    qr_token = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, null=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Ticket {self.ticket_id} - {self.payment_status}"


class EventFormAnswer(models.Model):
    """Stores an attendee's answer to one EventFormQuestion."""
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name='form_answers')
    question = models.ForeignKey(EventFormQuestion, on_delete=models.CASCADE)
    answer = models.JSONField()  # string for text/textarea, list for checkbox, etc.

    class Meta:
        unique_together = ('ticket', 'question')

    def __str__(self):
        return f"Answer by {self.ticket.current_owner_email} — {self.question.question}"





class TicketTransfer(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name='transfers')
    from_user_name = models.CharField(max_length=255, null=True, blank=True)
    from_user_email = models.EmailField(null=True, blank=True)
    to_user_name = models.CharField(max_length=255)
    to_user_email = models.EmailField()
    transferred_at = models.DateTimeField(auto_now_add=True)
    transfer_key = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    is_accepted = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['-transferred_at']

    def __str__(self):
        return f"Transfer {self.transfer_key} - {self.ticket.event.name}"


class PayoutRequest(models.Model):
    METHOD_CHOICES = [('bank', 'Bank Transfer'), ('wallet', 'Crypto Wallet')]
    STATUS_CHOICES = [('pending', 'Pending'), ('on_hold', 'On hold'), ('processed', 'Processed'), ('rejected', 'Rejected')]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='payout_requests'
    )
    event = models.ForeignKey(
        Event, on_delete=models.SET_NULL, null=True, blank=True, related_name='payout_requests'
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default='NGN')
    method = models.CharField(max_length=10, choices=METHOD_CHOICES)

    # Bank fields
    bank_name = models.CharField(max_length=100, blank=True)
    account_number = models.CharField(max_length=20, blank=True)
    account_name = models.CharField(max_length=100, blank=True)

    # Wallet fields
    wallet_address = models.CharField(max_length=255, blank=True)
    wallet_type = models.CharField(max_length=50, blank=True)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    requested_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    # Why Byro is holding this payout (verification, a dispute...). Shown to the organiser.
    hold_reason = models.CharField(max_length=500, blank=True, default='')

    class Meta:
        ordering = ['-requested_at']
        constraints = [
            # A zero or negative payout would raise the balance instead of lowering it.
            models.CheckConstraint(condition=models.Q(amount__gt=0), name='payout_amount_positive'),
        ]

    @property
    def reference(self):
        """Shown to organisers and in emails, e.g. BYR-PO-000007. Derived from the id, so no stored field."""
        return f"BYR-PO-{self.pk:06d}"

    def __str__(self):
        return f"PayoutRequest #{self.pk} — {self.user.email} — {self.status}"


class Follow(models.Model):
    """A user following an organiser's community page (/u/<handle>)."""
    follower = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='following_links',
    )
    following = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='follower_links',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['follower', 'following'], name='unique_follow'),
            models.CheckConstraint(condition=~models.Q(follower=models.F('following')), name='no_self_follow'),
        ]
        indexes = [models.Index(fields=['following', '-created_at'])]

    def __str__(self):
        return f"{self.follower_id} follows {self.following_id}"


class Stamp(models.Model):
    """Proof someone showed up: created the first time a ticket is scanned at the door."""
    ticket = models.OneToOneField(Ticket, on_delete=models.CASCADE, related_name='stamp')
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='stamps')
    # The organiser, kept here so community stats don't have to join through the event.
    organizer = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='stamps_given',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='stamps',
    )
    email = models.EmailField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    # Set the first time the holder shares this stamp: the unguessable part of its public link (/s/<token>).
    share_token = models.CharField(max_length=32, unique=True, null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['organizer', 'email'])]

    def __str__(self):
        return f"{self.email} @ {self.event_id}"


class Message(models.Model):
    """An email an organiser sent to part of their community (Dashboard > Messages)."""
    KIND_ANNOUNCE = 'announce'   # news; goes to followers, who can unfollow
    KIND_UPDATE = 'update'       # venue or time changes; goes to an event's ticket holders
    KIND_CHOICES = [(KIND_ANNOUNCE, 'Announcement'), (KIND_UPDATE, 'Event update')]
    AUDIENCE_CHOICES = [
        ('followers', 'All followers'),
        ('members', 'Members'),
        ('regulars', 'Regulars'),
        ('event', 'Ticket holders'),
    ]
    STATUS_CHOICES = [
        ('scheduled', 'Scheduled'), ('sending', 'Sending'), ('sent', 'Sent'),
        ('failed', 'Failed'), ('cancelled', 'Cancelled'),
    ]

    organizer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='messages_sent')
    kind = models.CharField(max_length=10, choices=KIND_CHOICES)
    audience = models.CharField(max_length=10, choices=AUDIENCE_CHOICES)
    event = models.ForeignKey('Event', null=True, blank=True, on_delete=models.SET_NULL, related_name='messages')
    subject = models.CharField(max_length=200)
    body = models.TextField(max_length=5000)
    attach_event = models.BooleanField(default=False)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='sending')
    recipients_count = models.PositiveIntegerField(default=0)
    sent_count = models.PositiveIntegerField(default=0)
    failed_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    # When a scheduled message should go out. Empty for messages sent straight away.
    scheduled_for = models.DateTimeField(null=True, blank=True, db_index=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['organizer', '-created_at'])]

    def __str__(self):
        return f"{self.get_kind_display()} from {self.organizer_id}: {self.subject}"


class Report(models.Model):
    """Someone flagged an event or a community page as a problem. Byro admins review these."""
    REASON_CHOICES = [
        ('scam', 'Scam or fraud'),
        ('misleading', 'Misleading or fake'),
        ('inappropriate', 'Offensive or inappropriate'),
        ('safety', 'Safety concern'),
        ('spam', 'Spam'),
        ('other', 'Something else'),
    ]
    STATUS_OPEN = 'open'
    STATUS_RESOLVED = 'resolved'
    STATUS_DISMISSED = 'dismissed'
    STATUS_CHOICES = [(STATUS_OPEN, 'Open'), (STATUS_RESOLVED, 'Action taken'), (STATUS_DISMISSED, 'No action needed')]

    target_type = models.CharField(max_length=10, choices=[('event', 'Event'), ('community', 'Community')])
    event = models.ForeignKey('Event', null=True, blank=True, on_delete=models.CASCADE, related_name='reports')
    community = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE,
                                  related_name='reports_against')
    reason = models.CharField(max_length=20, choices=REASON_CHOICES)
    details = models.TextField(max_length=2000, blank=True)
    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                 related_name='reports_made')
    reporter_email = models.EmailField(blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_OPEN, db_index=True)
    resolution_note = models.CharField(max_length=500, blank=True)
    resolved_by_email = models.EmailField(blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Report {self.pk}: {self.target_type} ({self.reason})"


class PlatformSettings(models.Model):
    """Settings Byro owners change from the admin. There is one row (pk=1); use PlatformSettings.get()."""
    PROVIDER_CHOICES = [('', 'Server setting (PAYMENT_PROVIDER)'), ('paystack', 'Paystack'), ('bachs', 'Bachs')]

    default_fee_rate = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.05'))
    # Which processor takes NEW paid ticket orders. Blank = settings.PAYMENT_PROVIDER decides.
    # Orders already taken keep their own provider (Payment.provider) whatever this says.
    payment_provider = models.CharField(max_length=20, choices=PROVIDER_CHOICES, blank=True, default='')
    # While Paystack takes new orders, buyers with these emails (one per line) pay through Bachs,
    # so the team can try Bachs on the live site. Added to settings.BACHS_TEST_EMAILS.
    bachs_test_emails = models.TextField(blank=True, default='')
    updated_by_email = models.EmailField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    @classmethod
    def get(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def bachs_test_email_list(self):
        return [e for e in (self.bachs_test_emails or '').split() if e]

    def __str__(self):
        return f"Platform settings (fee {self.default_fee_rate})"


class SupportRequest(models.Model):
    """
    Someone asking Byro for help, received from tawk.to (a live chat, or an offline ticket left when nobody
    was online). Replies happen in tawk.to; Byro's admin tracks them and looks up the person's orders.
    """
    SOURCE_CHAT = 'tawk_chat'
    SOURCE_TICKET = 'tawk_ticket'
    SOURCE_CHOICES = [(SOURCE_CHAT, 'Live chat'), (SOURCE_TICKET, 'Offline message')]
    STATUS_OPEN = 'open'
    STATUS_DONE = 'done'
    STATUS_CHOICES = [(STATUS_OPEN, 'Open'), (STATUS_DONE, 'Done')]

    source = models.CharField(max_length=12, choices=SOURCE_CHOICES)
    external_id = models.CharField(max_length=100)          # tawk.to chat id or ticket id
    reference = models.CharField(max_length=40, blank=True)  # the ticket number people see, e.g. "1042"
    name = models.CharField(max_length=200, blank=True)
    email = models.EmailField(blank=True, db_index=True)
    subject = models.CharField(max_length=300, blank=True)
    message = models.TextField(blank=True)                  # the first thing they said
    transcript = models.JSONField(default=list, blank=True)  # [{who: 'visitor'|'agent'|'system', name, text, time}]
    location = models.CharField(max_length=120, blank=True)
    page = models.CharField(max_length=500, blank=True)      # where they were on the site
    status = models.CharField(max_length=6, choices=STATUS_CHOICES, default=STATUS_OPEN, db_index=True)
    assigned_to_email = models.EmailField(blank=True)
    closed_by_email = models.EmailField(blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [models.UniqueConstraint(fields=['source', 'external_id'], name='unique_support_request')]

    def __str__(self):
        return f"{self.get_source_display()} from {self.email or self.name or 'visitor'}"


class AdminMember(models.Model):
    """Who may use the admin panel, and what they may do there.

    Matched to a signed-in user by email (WorkOS has verified it). Roles are
    ordered: viewer < admin < owner.
    """

    ROLE_VIEWER = 'viewer'
    ROLE_ADMIN = 'admin'
    ROLE_OWNER = 'owner'
    ROLE_CHOICES = [
        (ROLE_VIEWER, 'Viewer — read only'),
        (ROLE_ADMIN, 'Admin — moderate events and users, process payouts'),
        (ROLE_OWNER, 'Owner — everything, incl. deletes, roles and team'),
    ]
    ROLE_RANK = {ROLE_VIEWER: 1, ROLE_ADMIN: 2, ROLE_OWNER: 3}

    email = models.EmailField(unique=True)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default=ROLE_VIEWER)
    added_by_email = models.EmailField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def save(self, *args, **kwargs):
        self.email = (self.email or '').strip().lower()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.email} ({self.role})"


class AdminAction(models.Model):
    """Audit trail for platform-admin actions (suspend/delete event, user status, payouts)."""

    ACTION_EVENT_SUSPENDED = 'event.suspended'
    ACTION_EVENT_REACTIVATED = 'event.reactivated'
    ACTION_EVENT_DELETED = 'event.deleted'
    ACTION_EVENT_VISIBILITY = 'event.visibility_changed'
    ACTION_EVENT_CANCELLED = 'event.cancelled'
    ACTION_EVENT_SALES_CLOSED = 'event.sales_closed'
    ACTION_EVENT_SALES_REOPENED = 'event.sales_reopened'
    ACTION_EVENT_TO_DRAFT = 'event.moved_to_draft'
    ACTION_EVENT_EDITED = 'event.edited'
    ACTION_EVENT_COHOST_ADDED = 'event.cohost_added'
    ACTION_EVENT_CLAIM_SENT = 'event.claim_sent'
    ACTION_EVENT_CLAIM_REVOKED = 'event.claim_revoked'
    ACTION_EVENT_CLAIMED = 'event.claimed'
    ACTION_USER_SUSPENDED = 'user.suspended'
    ACTION_USER_REACTIVATED = 'user.reactivated'
    ACTION_USER_ROLE_CHANGED = 'user.role_changed'
    ACTION_USER_DELETED = 'user.deleted'
    ACTION_USER_EMAIL_CHANGE_SENT = 'user.email_change_sent'
    ACTION_USER_EMAIL_CHANGED = 'user.email_changed'
    ACTION_PAYOUT_PROCESSED = 'payout.processed'
    ACTION_PAYOUT_REJECTED = 'payout.rejected'
    ACTION_PAYOUT_DELETED = 'payout.deleted'
    ACTION_PAYOUT_HELD = 'payout.held'
    ACTION_PAYOUT_RELEASED = 'payout.released'
    ACTION_REFUNDS_SENT = 'refunds.sent'
    ACTION_REFUNDS_RETRIED = 'refunds.retried'
    ACTION_TEAM_ADDED = 'team.added'
    ACTION_TEAM_ROLE_CHANGED = 'team.role_changed'
    ACTION_TEAM_REMOVED = 'team.removed'
    ACTION_MESSAGE_CANCELLED = 'message.cancelled'
    ACTION_TICKET_RESENT = 'ticket.resent'
    ACTION_TICKET_VOIDED = 'ticket.voided'
    ACTION_TICKET_EMAIL_CHANGED = 'ticket.email_changed'
    ACTION_TICKET_CHECKED_IN = 'ticket.checked_in'
    ACTION_TICKET_CHECKIN_UNDONE = 'ticket.checkin_undone'
    ACTION_ORDER_REFUNDED = 'order.refunded'
    ACTION_ORDER_FULFILLED = 'order.fulfilled'
    ACTION_PROMO_DISABLED = 'promo.disabled'
    ACTION_PROMO_ENABLED = 'promo.enabled'
    ACTION_COMMUNITY_HIDDEN = 'community.hidden'
    ACTION_COMMUNITY_SHOWN = 'community.shown'
    ACTION_COMMUNITY_VERIFIED = 'community.verified'
    ACTION_COMMUNITY_UNVERIFIED = 'community.unverified'
    ACTION_MERCH_REMOVED = 'merch.removed'
    ACTION_MERCH_RESTORED = 'merch.restored'
    ACTION_REPORT_CLOSED = 'report.closed'
    ACTION_EVENT_FEATURED = 'event.featured'
    ACTION_EVENT_UNFEATURED = 'event.unfeatured'
    ACTION_EXPORT_DOWNLOADED = 'export.downloaded'
    ACTION_FEE_DEFAULT_CHANGED = 'fee.default_changed'
    ACTION_FEE_OVERRIDE_CHANGED = 'fee.organiser_changed'
    ACTION_PAYMENT_PROVIDER_CHANGED = 'payment.provider_changed'
    ACTION_BACHS_TEST_EMAILS_CHANGED = 'payment.test_emails_changed'
    ACTION_EVENT_PROVIDER_CHANGED = 'event.payment_provider_changed'
    ACTION_REQUEST_CLOSED = 'request.closed'
    ACTION_MESSAGING_BLOCKED = 'user.messaging_blocked'
    ACTION_MESSAGING_UNBLOCKED = 'user.messaging_unblocked'

    ACTION_CHOICES = [
        (ACTION_EVENT_SUSPENDED, 'Event suspended'),
        (ACTION_EVENT_REACTIVATED, 'Event reactivated'),
        (ACTION_EVENT_DELETED, 'Event deleted'),
        (ACTION_EVENT_VISIBILITY, 'Event made public or private'),
        (ACTION_EVENT_CANCELLED, 'Event cancelled by Byro'),
        (ACTION_EVENT_SALES_CLOSED, 'Ticket sales closed by Byro'),
        (ACTION_EVENT_SALES_REOPENED, 'Ticket sales reopened by Byro'),
        (ACTION_EVENT_TO_DRAFT, 'Event moved back to draft by Byro'),
        (ACTION_EVENT_EDITED, 'Event details edited by Byro'),
        (ACTION_EVENT_COHOST_ADDED, 'Co-host added by Byro'),
        (ACTION_EVENT_CLAIM_SENT, 'Event sent to an organiser to claim'),
        (ACTION_EVENT_CLAIM_REVOKED, 'Event claim link revoked'),
        (ACTION_EVENT_CLAIMED, 'Event claimed by an organiser'),
        (ACTION_USER_SUSPENDED, 'User suspended'),
        (ACTION_USER_REACTIVATED, 'User reactivated'),
        (ACTION_USER_ROLE_CHANGED, 'User role changed'),
        (ACTION_USER_DELETED, 'Account deleted (anonymised)'),
        (ACTION_USER_EMAIL_CHANGE_SENT, 'Account email change requested'),
        (ACTION_USER_EMAIL_CHANGED, 'Account email changed'),
        (ACTION_PAYOUT_PROCESSED, 'Payout processed'),
        (ACTION_PAYOUT_REJECTED, 'Payout rejected'),
        (ACTION_PAYOUT_DELETED, 'Payout deleted'),
        (ACTION_PAYOUT_HELD, 'Payout put on hold'),
        (ACTION_PAYOUT_RELEASED, 'Payout released from hold'),
        (ACTION_REFUNDS_SENT, 'Refunds sent'),
        (ACTION_REFUNDS_RETRIED, 'Refunds retried'),
        (ACTION_TEAM_ADDED, 'Team member added'),
        (ACTION_TEAM_ROLE_CHANGED, 'Team role changed'),
        (ACTION_TEAM_REMOVED, 'Team member removed'),
        (ACTION_MESSAGE_CANCELLED, 'Scheduled message cancelled'),
        (ACTION_TICKET_RESENT, 'Ticket email resent'),
        (ACTION_TICKET_VOIDED, 'Ticket voided by support'),
        (ACTION_TICKET_EMAIL_CHANGED, 'Ticket email changed by support'),
        (ACTION_TICKET_CHECKED_IN, 'Ticket checked in by support'),
        (ACTION_TICKET_CHECKIN_UNDONE, 'Check-in undone by support'),
        (ACTION_ORDER_REFUNDED, 'Order refunded by support'),
        (ACTION_ORDER_FULFILLED, 'Tickets issued by support after the payment provider confirmed'),
        (ACTION_PROMO_DISABLED, 'Promo code switched off'),
        (ACTION_PROMO_ENABLED, 'Promo code switched back on'),
        (ACTION_COMMUNITY_HIDDEN, 'Community hidden from the directory'),
        (ACTION_COMMUNITY_SHOWN, 'Community shown in the directory again'),
        (ACTION_COMMUNITY_VERIFIED, 'Community verified'),
        (ACTION_COMMUNITY_UNVERIFIED, 'Community verification removed'),
        (ACTION_MERCH_REMOVED, 'Merch item removed'),
        (ACTION_MERCH_RESTORED, 'Merch item restored'),
        (ACTION_REPORT_CLOSED, 'Report closed'),
        (ACTION_EVENT_FEATURED, 'Event featured'),
        (ACTION_EVENT_UNFEATURED, 'Event no longer featured'),
        (ACTION_EXPORT_DOWNLOADED, 'Data exported'),
        (ACTION_FEE_DEFAULT_CHANGED, 'Default service fee changed'),
        (ACTION_FEE_OVERRIDE_CHANGED, 'Organiser service fee changed'),
        (ACTION_PAYMENT_PROVIDER_CHANGED, 'Payment provider for new orders changed'),
        (ACTION_BACHS_TEST_EMAILS_CHANGED, 'Bachs test emails changed'),
        (ACTION_EVENT_PROVIDER_CHANGED, 'Payment provider for an event changed'),
        (ACTION_REQUEST_CLOSED, 'Support request marked done'),
        (ACTION_MESSAGING_BLOCKED, 'Organiser blocked from messaging'),
        (ACTION_MESSAGING_UNBLOCKED, 'Organiser allowed to message again'),
    ]

    action = models.CharField(max_length=32, choices=ACTION_CHOICES, db_index=True)
    target_type = models.CharField(max_length=16)  # event | user | payout | member
    target_id = models.CharField(max_length=64)
    target_label = models.CharField(max_length=255, blank=True)
    detail = models.CharField(max_length=255, blank=True)
    actor_email = models.EmailField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['target_type', 'target_id', '-created_at'])]

    def __str__(self):
        return f"{self.action} {self.target_type}:{self.target_id}"


class ActivityLog(models.Model):
    """What users did: a trail of meaningful actions, not every request.

    Separate from AdminAction, which is staff accountability. Rows keep the
    actor's email so they survive account deletion, and are pruned after a
    retention window (see the `prune_activity` command).
    """

    ACTION_CHOICES = [
        ('auth.sign_in', 'Signed in'),
        ('event.created', 'Event created'),
        ('event.updated', 'Event edited'),
        ('event.deleted', 'Event deleted'),
        ('ticket.purchased', 'Tickets purchased'),
        ('ticket.claimed', 'Free tickets claimed'),
        ('ticket.transfer_started', 'Ticket transfer started'),
        ('ticket.transfer_completed', 'Ticket transfer accepted'),
        ('ticket.checked_in', 'Attendee checked in'),
        ('payout.requested', 'Payout requested'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='activity',
    )
    actor_email = models.EmailField(blank=True, db_index=True)
    action = models.CharField(max_length=32, choices=ACTION_CHOICES, db_index=True)
    target_type = models.CharField(max_length=16, blank=True)  # event | ticket | payout
    target_id = models.CharField(max_length=64, blank=True)
    target_label = models.CharField(max_length=255, blank=True)
    detail = models.CharField(max_length=1000, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['target_type', 'target_id', '-created_at'])]

    def __str__(self):
        return f"{self.actor_email or 'anonymous'} {self.action}"


# ---------------------------------------------------------------------------
# Signals
# ---------------------------------------------------------------------------

@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_user_profile(sender, instance, created, **kwargs):
    """Auto-create a UserProfile the first time a user record is saved."""
    if created:
        UserProfile.objects.get_or_create(user=instance)


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def tell_admins_about_new_user(sender, instance, created, **kwargs):
    """A pop-up in the admin panel when a real person signs up (not a guest checkout)."""
    if not created or getattr(instance, 'auth_provider', '') == 'guest' or not instance.email:
        return
    from django.db import transaction
    from .notifications import notify_admins
    email = instance.email
    transaction.on_commit(lambda: notify_admins('new_user', 'New user', body=email, link='/users'))


class Notification(models.Model):
    """One item in a person's in-app notification bell.

    `audience` says which bell it belongs to: an organiser's dashboard or the
    admin panel. The same person can be both, and each sees only their own.
    `link` is a path inside that area (e.g. /dashboard/payouts, or /payouts in the admin).
    """

    AUDIENCE_ORGANISER = 'organiser'
    AUDIENCE_ADMIN = 'admin'

    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    audience = models.CharField(max_length=12, default=AUDIENCE_ORGANISER)
    kind = models.CharField(max_length=32)
    title = models.CharField(max_length=140)
    body = models.CharField(max_length=255, blank=True)
    link = models.CharField(max_length=255, blank=True)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']
        indexes = [models.Index(fields=['recipient', 'audience', 'read_at', '-created_at'])]

    def __str__(self):
        return f"{self.kind} for {self.recipient_id}"


class PushSubscription(models.Model):
    """One browser or phone that asked for push notifications (Web Push).

    `audience` matches Notification.audience: a device signed up from the admin gets the admin
    team's notifications. The endpoint is unique per browser; when the push service says it's
    gone (404/410) the row is deleted.
    """

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='push_subscriptions')
    audience = models.CharField(max_length=12, default=Notification.AUDIENCE_ADMIN)
    endpoint = models.URLField(max_length=1000, unique=True)
    p256dh = models.CharField(max_length=200)
    auth = models.CharField(max_length=100)
    user_agent = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=['user', 'audience'])]

    def __str__(self):
        return f"push for {self.user_id} ({self.audience})"
