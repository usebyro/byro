from rest_framework import serializers
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from django.utils.text import slugify
from django.db.models import Max
from .models import (
    Payment, WaitList, Ticket, Event, EventCoHost,
    TicketTransfer, Payment, UserProfile, EventFormQuestion, EventFormAnswer,
    TicketTier, PayoutRequest, PromoCode, MerchItem, MerchPhoto,
)
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.conf import settings
import logging
import re
import uuid
from .community import event_host_name, host_name_for_new_event

User = get_user_model()
logger = logging.getLogger(__name__)


class WaitListSerializer(serializers.Serializer):
    """Serializer for Wait Links"""
    email=serializers.CharField(required=True)

class WaitListSerializer(serializers.ModelSerializer):
    """Serializer for Wait List"""
    class Meta:
        model = WaitList
        fields = ['email']
        extra_kwargs = {
            'email': {'required': True}
        }


# ---------------------------------------------------------------------------
# User Profile
# ---------------------------------------------------------------------------

class UserProfileSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source='user.email', read_only=True)
    auth_provider = serializers.CharField(source='user.auth_provider', read_only=True)
    avatar_url = serializers.SerializerMethodField()
    followers_count = serializers.SerializerMethodField()
    following_count = serializers.SerializerMethodField()
    is_following = serializers.SerializerMethodField()
    cover_image_url = serializers.SerializerMethodField()

    class Meta:
        model = UserProfile
        fields = [
            'email', 'auth_provider', 'role', 'newsletter_subscribed',
            'display_name', 'handle', 'bio',
            'avatar', 'avatar_url',
            'cover_image', 'cover_image_url',
            'location', 'website',
            'twitter', 'instagram', 'linkedin', 'telegram', 'whatsapp', 'category',
            'is_complete', 'is_public', 'verified',
            'followers_count', 'following_count', 'is_following',
            'created_at', 'updated_at',
        ]
        read_only_fields = [
            'email', 'auth_provider', 'avatar_url', 'cover_image_url', 'created_at', 'updated_at',
            'followers_count', 'following_count', 'is_following', 'verified',
        ]
        extra_kwargs = {
            'avatar': {'write_only': True, 'required': False},
            'cover_image': {'write_only': True, 'required': False},
        }

    def get_avatar_url(self, obj):
        if obj.avatar:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.avatar.url)
        return None

    def get_followers_count(self, obj):
        return obj.user.follower_links.count()

    def get_following_count(self, obj):
        return obj.user.following_links.count()

    def get_is_following(self, obj):
        """Whether the viewer follows this profile. Always False when signed out."""
        request = self.context.get('request')
        user = getattr(request, 'user', None)
        if not user or not user.is_authenticated:
            return False
        return obj.user.follower_links.filter(follower=user).exists()

    def get_cover_image_url(self, obj):
        if obj.cover_image:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.cover_image.url)
        return None

    def validate_handle(self, value):
        # The handle is the page's address (/u/<handle>), so an update can't clear it.
        # Updates that don't mention the handle are unaffected.
        value = (value or '').strip()
        if not value:
            raise serializers.ValidationError("Choose a username for your page.")
        # Allow letters, numbers, underscores, hyphens
        if not re.match(r'^[a-zA-Z0-9_-]+$', value):
            raise serializers.ValidationError(
                "Handle can only contain letters, numbers, underscores and hyphens."
            )
        # Uniqueness (exclude current user)
        qs = UserProfile.objects.filter(handle=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("This handle is already taken.")
        return value

    def validate_bio(self, value):
        # Partial updates that don't touch the bio are fine; clearing or blanking it is not.
        value = (value or '').strip()
        if not value:
            raise serializers.ValidationError("Add a short bio so people know what you host.")
        return value

    def update(self, instance, validated_data):
        # Auto-mark profile complete when display_name is set
        if validated_data.get('display_name') and not instance.is_complete:
            validated_data['is_complete'] = True
        return super().update(instance, validated_data)


# ---------------------------------------------------------------------------
# Event Form Questions
# ---------------------------------------------------------------------------

CHOICE_TYPES = ('select', 'radio', 'checkbox')
MAX_OPTIONS = 20


class EventFormQuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = EventFormQuestion
        fields = ['id', 'question', 'question_type', 'options', 'required', 'order']
        read_only_fields = ['id']

    def validate_question(self, value):
        value = (value or '').strip()
        if not value:
            raise serializers.ValidationError("Write the question.")
        return value

    def validate(self, attrs):
        qtype = attrs.get('question_type', getattr(self.instance, 'question_type', 'text'))
        options = attrs.get('options', getattr(self.instance, 'options', []))
        if qtype == 'yesno':
            attrs['options'] = ['Yes', 'No']
        elif qtype in CHOICE_TYPES:
            cleaned = []
            for opt in options or []:
                opt = str(opt).strip()[:100]
                if opt and opt not in cleaned:
                    cleaned.append(opt)
            if len(cleaned) < 2:
                raise serializers.ValidationError({'options': "Add at least two choices."})
            if len(cleaned) > MAX_OPTIONS:
                raise serializers.ValidationError({'options': f"Up to {MAX_OPTIONS} choices."})
            attrs['options'] = cleaned
        else:
            attrs['options'] = []
        return attrs


class EventFormAnswerSerializer(serializers.ModelSerializer):
    question_text = serializers.CharField(source='question.question', read_only=True)

    class Meta:
        model = EventFormAnswer
        fields = ['id', 'question', 'question_text', 'answer']
        read_only_fields = ['id', 'question_text']




class TicketTierSerializer(serializers.ModelSerializer):
    remaining = serializers.SerializerMethodField()
    sold = serializers.SerializerMethodField()

    def validate(self, attrs):
        # The smallest order can't be bigger than the largest one.
        inst = self.instance
        minimum = attrs.get('min_tickets_per_person', inst.min_tickets_per_person if inst else 1)
        maximum = attrs['max_tickets_per_person'] if 'max_tickets_per_person' in attrs else (
            inst.max_tickets_per_person if inst else 5
        )
        if maximum is not None and minimum > maximum:
            raise serializers.ValidationError({
                'min_tickets_per_person': "The minimum can't be more than the maximum."
            })
        return attrs

    class Meta:
        model = TicketTier
        fields = ['id', 'name', 'description', 'price', 'capacity', 'admits_count', 'min_tickets_per_person', 'max_tickets_per_person', 'order', 'remaining', 'sold']
        read_only_fields = ['id']

    def get_remaining(self, obj):
        request = self.context.get('request')
        event = obj.event
        # Only expose remaining counts when the organiser has opted in
        if request is not None and not event.show_remaining_count:
            if not (request.user.is_authenticated and event.is_owner_or_cohost(request.user)):
                return None
        return obj.remaining()

    def get_sold(self, obj):
        request = self.context.get('request')
        event = obj.event
        if request is not None and not event.show_remaining_count:
            if not (request.user.is_authenticated and event.is_owner_or_cohost(request.user)):
                return None
        return obj.sold_count()

    def validate_capacity(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("Capacity cannot be negative.")
        return value

    def validate_price(self, value):
        if value < 0:
            raise serializers.ValidationError("Price cannot be negative.")
        return value

    def validate_admits_count(self, value):
        if value is None or value < 1:
            raise serializers.ValidationError("A ticket must admit at least 1 person.")
        return value


class PromoCodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = PromoCode
        fields = [
            'id', 'code', 'discount_type', 'amount',
            'max_redemptions', 'redeemed_count', 'active', 'expires_at', 'created_at',
        ]
        read_only_fields = ['id', 'redeemed_count', 'created_at']

    def validate_code(self, value):
        value = value.strip().upper()
        # Renaming a code must not collide with another code on the same event. (A new code's event is only
        # known at save time, where the unique constraint catches it.)
        if self.instance is not None and PromoCode.objects.filter(
            event=self.instance.event, code=value,
        ).exclude(pk=self.instance.pk).exists():
            raise serializers.ValidationError(f"You already have a code called {value}.")
        return value

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Amount must be greater than 0.")
        return value

    def validate(self, data):
        discount_type = data.get('discount_type', getattr(self.instance, 'discount_type', None))
        amount = data.get('amount', getattr(self.instance, 'amount', None))
        if discount_type == PromoCode.DISCOUNT_PERCENTAGE and amount is not None and amount > 100:
            raise serializers.ValidationError({'amount': 'A percentage discount cannot exceed 100.'})
        # Raising the limit is fine. Lowering it below what has already been used would leave a code that
        # looks used up but whose count no longer matches its limit.
        limit = data.get('max_redemptions')
        if self.instance is not None and limit is not None and limit < self.instance.redeemed_count:
            used = self.instance.redeemed_count
            raise serializers.ValidationError({
                'max_redemptions': f"{used} {'person has' if used == 1 else 'people have'} already used this code, so the limit can't be lower than {used}."
            })
        return data


class MerchItemSerializer(serializers.ModelSerializer):
    """
    An item can have up to MAX_PHOTOS photos, shown as a slideshow; the first is the cover.
    Write (multipart): new_photos (repeat the field for several files), remove_photos (ids),
    photo_order (ids, first = cover). The old single `image` field still works and adds a photo.
    """
    MAX_PHOTOS = 6
    MAX_PHOTO_BYTES = 5 * 1024 * 1024

    image_url = serializers.SerializerMethodField()
    photos = serializers.SerializerMethodField()
    new_photos = serializers.ListField(child=serializers.ImageField(), write_only=True, required=False)
    remove_photos = serializers.ListField(child=serializers.IntegerField(), write_only=True, required=False)
    photo_order = serializers.ListField(child=serializers.IntegerField(), write_only=True, required=False)

    class Meta:
        model = MerchItem
        fields = [
            'id', 'name', 'description', 'price', 'image', 'image_url', 'photos',
            'new_photos', 'remove_photos', 'photo_order',
            'purchase_link', 'stock', 'options', 'is_active', 'removed_by_admin', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'removed_by_admin', 'created_at', 'updated_at']
        extra_kwargs = {'image': {'write_only': True}}

    def _url(self, field):
        request = self.context.get('request')
        return request.build_absolute_uri(field.url) if request else field.url

    def get_photos(self, obj):
        return [{'id': p.pk, 'url': self._url(p.image)} for p in obj.photos.all()]

    def get_image_url(self, obj):
        first = next(iter(obj.photos.all()), None)
        if first:
            return self._url(first.image)
        return self._url(obj.image) if obj.image else None

    def validate_new_photos(self, files):
        for f in files:
            if f.size > self.MAX_PHOTO_BYTES:
                raise serializers.ValidationError("Each photo must be 5MB or smaller.")
        return files

    def validate(self, attrs):
        adding = len(attrs.get('new_photos') or []) + (1 if attrs.get('image') else 0)
        current = self.instance.photos.count() if self.instance else 0
        removing = len(set(attrs.get('remove_photos') or []))
        if current - removing + adding > self.MAX_PHOTOS:
            raise serializers.ValidationError({'new_photos': f"Up to {self.MAX_PHOTOS} photos per item."})
        return attrs

    def _apply_photos(self, item, new_photos, remove_ids, order):
        # The list view prefetches photos; drop that cache so we read what's really there.
        getattr(item, '_prefetched_objects_cache', {}).pop('photos', None)
        if remove_ids:
            item.photos.filter(pk__in=remove_ids).delete()
        start = (item.photos.aggregate(m=Max('position'))['m'] or 0) + 1 if item.photos.exists() else 0
        for i, f in enumerate(new_photos):
            MerchPhoto.objects.create(item=item, image=f, position=start + i)
        if order:
            rank = {pk: i for i, pk in enumerate(order)}
            photos = list(item.photos.all())
            photos.sort(key=lambda p: (rank.get(p.pk, len(rank)), p.position, p.pk))
            for i, p in enumerate(photos):
                if p.position != i:
                    p.position = i
                    p.save(update_fields=['position'])
        # Mirror the cover into `image` for anything that still reads it.
        getattr(item, '_prefetched_objects_cache', {}).pop('photos', None)
        cover = item.photos.first()
        cover_name = cover.image.name if cover else ''
        if (item.image.name or '') != cover_name:
            item.image = cover_name or None
            item.save(update_fields=['image'])

    def _pop_photo_fields(self, validated_data):
        new_photos = list(validated_data.pop('new_photos', []) or [])
        legacy = validated_data.pop('image', None)
        if legacy:
            new_photos.insert(0, legacy)
        return new_photos, validated_data.pop('remove_photos', []) or [], validated_data.pop('photo_order', []) or []

    def create(self, validated_data):
        new_photos, remove_ids, order = self._pop_photo_fields(validated_data)
        item = super().create(validated_data)
        self._apply_photos(item, new_photos, remove_ids, order)
        return item

    def update(self, instance, validated_data):
        new_photos, remove_ids, order = self._pop_photo_fields(validated_data)
        item = super().update(instance, validated_data)
        self._apply_photos(item, new_photos, remove_ids, order)
        return item

    def validate_price(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("Price can't be negative.")
        return value

    def validate_stock(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("Stock can't be negative.")
        return value


class EventCoHostSerializer(serializers.ModelSerializer):
    """
    Serializer for co-host information.

    A pending invite has no user row yet, so email/name fall back to the
    address the organiser invited.
    """
    email = serializers.SerializerMethodField()
    name = serializers.SerializerMethodField()

    class Meta:
        model = EventCoHost
        fields = ['id', 'email', 'name', 'status', 'role', 'added_at', 'accepted_at']
        read_only_fields = ['id', 'status', 'role', 'added_at', 'accepted_at']

    def get_email(self, obj):
        return obj.user.email if obj.user else obj.invited_email

    def get_name(self, obj):
        if not obj.user:
            return obj.invited_email
        profile = getattr(obj.user, 'profile', None)
        display_name = profile.display_name if profile else ''
        return display_name or obj.user.get_full_name() or obj.user.email


MAX_IMAGE_BYTES = 5 * 1024 * 1024
ALLOWED_IMAGE_FORMATS = {'JPEG', 'PNG', 'WEBP', 'GIF'}


def clean_image_upload(upload):
    """
    Accept an uploaded picture only if it really is one: a JPEG, PNG, WebP or GIF of at most 5MB.
    Assigning an upload straight to a model field skips Django's image check, so anything (a web page, a
    script, a huge file) would be stored and served under the picture's name. Raises ValidationError.
    """
    if upload.size > MAX_IMAGE_BYTES:
        raise serializers.ValidationError('Pictures must be 5MB or smaller.')
    try:
        checked = serializers.ImageField().run_validation(upload)   # opens it with Pillow; refuses non-images
    except DjangoValidationError as e:
        raise serializers.ValidationError(list(e.messages))
    image = getattr(checked, 'image', None)
    if image is None or (image.format or '').upper() not in ALLOWED_IMAGE_FORMATS:
        raise serializers.ValidationError('Use a JPEG, PNG, WebP or GIF picture.')
    checked.seek(0)
    # Store it under a name we choose, with the extension of what it really is, so a picture can't be
    # saved as "x.html" and served as a web page.
    checked.name = f"{uuid.uuid4().hex}.{ {'JPEG': 'jpg', 'PNG': 'png', 'WEBP': 'webp', 'GIF': 'gif'}[image.format.upper()] }"
    return checked


class EventSerializer(serializers.ModelSerializer):
    owner_email = serializers.EmailField(source='owner.email', read_only=True)
    owner_handle = serializers.SerializerMethodField()
    owner_name = serializers.SerializerMethodField()
    is_sold_out = serializers.SerializerMethodField()
    owner_events_count = serializers.SerializerMethodField()
    cohosts = EventCoHostSerializer(many=True, read_only=True)

    # Role information for the current user
    role = serializers.SerializerMethodField()

    # Category display name
    category_display = serializers.CharField(source='get_category_display', read_only=True)

    # Event image URL
    event_image_url = serializers.SerializerMethodField()

    # Ticket tiers (read-only here; managed via the dedicated tiers endpoints)
    tiers = TicketTierSerializer(many=True, read_only=True)

    # Optional fields that may not be sent by the client
    capacity = serializers.IntegerField(required=False, allow_null=True, min_value=1)
    location = serializers.CharField(required=False, allow_blank=True, max_length=255)
    description = serializers.CharField(required=False, allow_blank=True)

    def validate_event_image(self, value):
        return clean_image_upload(value) if value else value

    class Meta:
        model = Event
        fields = [
            'id', 'slug', 'name', 'owner', 'owner_email', 'owner_handle', 'owner_name', 'owner_events_count',
            'category', 'category_display',
            'day', 'time_from', 'time_to', 'location', 'address_private', 'description',
            'virtual_link', 'ticket_price', 'capacity', 'transferable',
            'show_remaining_count', 'collect_phone', 'pass_fee_to_attendee', 'max_tickets_per_person', 'is_sold_out',
            'event_image', 'event_image_url', 'visibility', 'timezone', 'hosted_by',
            'is_active', 'is_draft', 'sales_closed', 'cancelled_at', 'cancel_reason', 'created_at', 'updated_at',
            'cohosts', 'role', 'tiers',
        ]
        # cancelled_at/cancel_reason are set only by the cancel endpoint, never by editing an event.
        read_only_fields = ['id', 'slug', 'owner', 'is_active', 'is_sold_out', 'sales_closed', 'cancelled_at', 'cancel_reason', 'created_at', 'updated_at']

    def get_is_sold_out(self, obj):
        return obj.is_sold_out()

    def validate_capacity(self, value):
        if value is None:
            return value
        if value < 1:
            raise serializers.ValidationError("Capacity must be at least 1, or leave it empty for unlimited.")
        if self.instance is not None:
            sold = self.instance.sold_seats()
            if value < sold:
                raise serializers.ValidationError(
                    f"{sold} ticket{'s' if sold != 1 else ''} already sold, so capacity can't be lower than {sold}."
                )
        return value

    def get_owner_handle(self, obj):
        """Public handle for the owner's profile (/u/<handle>), if they have one."""
        if not obj.owner:
            return None
        profile = getattr(obj.owner, 'profile', None)
        return profile.handle if profile else None

    def get_owner_name(self, obj):
        """The organiser's public display name, for "follow {name}" and similar. Never an email address."""
        return event_host_name(obj)

    def _once(self, name, key, work):
        """Work something out once per response instead of once per event in the list."""
        known = self.context.setdefault(f'_{name}', {})
        if key not in known:
            known[key] = work()
        return known[key]

    def get_owner_events_count(self, obj):
        """Number of active events this owner has hosted, for the public 'Organised by' card."""
        if not obj.owner:
            return 0
        return self._once('owner_events', obj.owner_id, lambda: Event.objects.filter(
            owner=obj.owner, is_active=True, is_draft=False).count())

    def get_role(self, obj):
        """
        Get user's role for this event
        Safely handles both authenticated and anonymous users
        """
        request = self.context.get('request')
        
        if request is None:
            user = None
        else:
            user = request.user if hasattr(request, 'user') else None
        
        return obj.get_user_role(user)
    
    def get_event_image_url(self, obj):
        """Get full URL for event image"""
        if obj.event_image:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.event_image.url)
        return None
    
    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['hosted_by'] = event_host_name(instance)
        from .pricing import default_fee_rate
        # Same rule as fee_rate_for (the organiser's own deal, else the default), read from the loaded profile.
        profile = getattr(instance.owner, 'profile', None) if instance.owner_id else None
        own_rate = profile.fee_rate_override if profile else None
        data['fee_rate'] = str(own_rate if own_rate is not None else self._once('default_fee', None, default_fee_rate))
        # Which processor takes new paid orders, so the cart can estimate the right processing fee.
        from .views import _current_provider
        data['payment_provider'] = instance.payment_provider or self._once('provider', None, _current_provider)
        until = getattr(instance, 'featured_until', None)
        data['is_featured'] = bool(until and until > timezone.now())

        # Email addresses are private. The organiser, their accepted co-hosts and staff see them;
        # everyone else (including signed-out visitors) gets a blank owner email and no co-host list.
        # `owner_name` and `owner_handle` are what public pages should show.
        role = data.get('role') or {}
        request = self.context.get('request')
        user = getattr(request, 'user', None)
        is_staff = bool(user and user.is_authenticated and (user.is_staff or user.is_superuser))
        if not (role.get('is_owner') or role.get('is_cohost') or is_staff):
            data['owner_email'] = None
            data['cohosts'] = []

        # A private address is for ticket holders and the team only. Everyone else gets a flag
        # to show "shared after you get your ticket" instead of the venue and any online link.
        # An event that is only online has no venue to hide, so it gets `link_hidden` alone.
        data['address_hidden'] = False
        data['link_hidden'] = False
        if instance.virtual_link and not instance.can_see_link(user):
            data['virtual_link'] = None
            data['link_hidden'] = True
        if instance.address_private and not instance.can_see_address(user):
            data['location'] = ''
            data['address_hidden'] = bool(instance.location) or not instance.virtual_link
        return data

    def create(self, validated_data):
        """Set the owner when creating an event"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            validated_data['owner'] = request.user
            # Set hosted_by if not provided
            if 'hosted_by' not in validated_data:
                name = host_name_for_new_event(request.user)
                if name:  # otherwise the model default stands; an email address is never used
                    validated_data['hosted_by'] = name
        return super().create(validated_data)


class TicketSerializer(serializers.ModelSerializer):
    event_name = serializers.CharField(source='event.name', read_only=True)
    event_slug = serializers.CharField(source='event.slug', read_only=True)
    event_date = serializers.DateField(source='event.day', read_only=True)
    event_time = serializers.TimeField(source='event.time_from', read_only=True)
    event_location = serializers.CharField(source='event.location', read_only=True)
    event_virtual_link = serializers.CharField(source='event.virtual_link', read_only=True)
    event_address_private = serializers.BooleanField(source='event.address_private', read_only=True)
    event_image_url = serializers.SerializerMethodField()
    transferable = serializers.BooleanField(source='event.transferable', read_only=True)
    form_answers = EventFormAnswerSerializer(many=True, read_only=True)
    tier_name = serializers.CharField(source='tier.name', read_only=True, default=None)
    tier_price = serializers.DecimalField(source='tier.price', max_digits=10, decimal_places=2, read_only=True, default=None)
    event_hosted_by = serializers.SerializerMethodField()
    ticket_price = serializers.SerializerMethodField()
    price_paid = serializers.SerializerMethodField()
    event_cancelled_at = serializers.DateTimeField(source='event.cancelled_at', read_only=True)
    event_cancel_reason = serializers.CharField(source='event.cancel_reason', read_only=True)
    event_category = serializers.CharField(source='event.category', read_only=True)
    refund = serializers.SerializerMethodField()
    stamp_id = serializers.SerializerMethodField()

    class Meta:
        model = Ticket
        fields = [
            'ticket_id', 'event_cancelled_at', 'event_cancel_reason', 'refund', 'event', 'event_name', 'event_slug', 'event_hosted_by', 'ticket_price', 'price_paid',
            'event_date', 'event_time', 'event_location', 'event_virtual_link', 'event_address_private', 'event_image_url',
            'tier', 'tier_name', 'tier_price',
            'original_owner_name', 'original_owner_email',
            'current_owner_name', 'current_owner_email',
            'is_transferred', 'payment_status',
            'checked_in', 'checked_in_at', 'qr_token',
            'created_at', 'transferable',
            'form_answers', 'event_category', 'stamp_id',
        ]
        read_only_fields = [
            'ticket_id', 'is_transferred', 'created_at',
            'checked_in', 'checked_in_at', 'qr_token',
            'event_name', 'event_slug', 'event_date', 'event_time',
            'event_location', 'event_virtual_link', 'event_address_private', 'event_image_url', 'tier_name', 'tier_price',
            'event_hosted_by', 'ticket_price', 'price_paid',
        ]

    def get_stamp_id(self, obj):
        """The holder's stamp for this event once they're checked in: the same one their passport shows
        (the first, if they held several tickets), so it looks the same in both places."""
        if not obj.checked_in:
            return None
        from .models import Stamp
        return (
            Stamp.objects.filter(event_id=obj.event_id, email__iexact=obj.current_owner_email or '')
            .order_by('created_at').values_list('pk', flat=True).first()
        )

    def get_refund(self, obj):
        """What the buyer is getting back, once the event this ticket was for is cancelled."""
        refund = getattr(obj.payment, 'refund', None) if obj.payment_id else None
        if refund is None:
            return None
        # The money is the buyer's. Someone who was given a ticket sees the cancellation, not the refund.
        if obj.current_owner_email.strip().lower() != obj.payment.customer_email.strip().lower():
            return None
        return {'amount': refund.amount, 'status': refund.status}

    def get_event_image_url(self, obj):
        if obj.event.event_image:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.event.event_image.url)
        return None

    def get_event_hosted_by(self, obj):
        return event_host_name(obj.event)

    def get_ticket_price(self, obj):
        """What this ticket cost: its tier's price, else the event's flat price."""
        price = obj.tier.price if obj.tier_id else obj.event.ticket_price
        return str(price)

    def get_price_paid(self, obj):
        """What the buyer actually paid for this ticket, after any discount code. ticket_price stays the listed price."""
        from .refunds import ticket_price_paid
        return str(ticket_price_paid(obj))

class TicketTransferSerializer(serializers.ModelSerializer):
    ticket_details = TicketSerializer(source='ticket', read_only=True)
    transfer_link = serializers.SerializerMethodField()
    
    class Meta:
        model = TicketTransfer
        fields = [
            'id', 'ticket', 'ticket_details',  # Include both ticket and ticket_details
            'from_user_name', 'from_user_email',
            'to_user_name', 'to_user_email',
            'transfer_key', 'is_accepted', 'transfer_link'
        ]
        read_only_fields = ['transfer_key', 'is_accepted', 'ticket']  # Make ticket read-only
        extra_kwargs = {
            'ticket': {'required': False}  # Not required in input
        }

    def get_transfer_link(self, obj):
        request = self.context.get('request')
        if request:
            return request.build_absolute_uri(
                reverse('accept-transfer', kwargs={'transfer_key': str(obj.transfer_key)})
            )
        return None
    
    def create(self, validated_data):
        # Check if ticket is transferable
        ticket = validated_data['ticket']
        if not ticket.event.transferable:
            raise serializers.ValidationError("The organiser has turned off ticket transfers for this event.")
        
        # Create transfer
        transfer = super().create(validated_data)
        
        # Best-effort: the sender also gets the link back to share themselves.
        from .emails import format_event_date, format_event_time, ticket_transfer_email
        from .mailer import send_email
        event = ticket.event
        try:
            email_data = ticket_transfer_email(
                sender_name=transfer.from_user_name,
                recipient_name=transfer.to_user_name,
                event_name=event.name,
                date=format_event_date(event.day),
                time=format_event_time(event.time_from),
                location=event.location or '',
                accept_url=self.get_transfer_link(transfer),
            )
            send_email(transfer.to_user_email, email_data['subject'], email_data['html'], email_data['text'])
        except Exception:
            logger.exception("Couldn't send ticket transfer email for transfer %s", transfer.pk)
        
        return transfer



class PaymentSerializer(serializers.ModelSerializer):
    """Serializer for Payment model"""
    event = EventSerializer(read_only=True)
    event_slug = serializers.CharField(write_only=True, required=False)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    channel_display = serializers.CharField(source='get_channel_display', read_only=True)
    
    class Meta:
        model = Payment
        fields = [
            'id',
            'event',
            'event_slug',
            'customer_email',
            'customer_name',
            'amount',
            'currency',
            'provider',
            'paystack_reference',
            'paystack_access_code',
            'paystack_authorization_url',
            'status',
            'status_display',
            'channel',
            'channel_display',
            'paid_at',
            'metadata',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'provider',
            'paystack_reference',
            'paystack_access_code',
            'paystack_authorization_url',
            'status',
            'channel',
            'paid_at',
            'created_at',
            'updated_at',
        ]




class PaymentInitializeSerializer(serializers.Serializer):
    """Serializer for payment initialization request"""
    event_slug = serializers.CharField(max_length=50)
    customer_email = serializers.EmailField()
    customer_name = serializers.CharField(max_length=255)
    quantity = serializers.IntegerField(min_value=1, default=1)
    tier_id = serializers.IntegerField(required=False, allow_null=True)
    
    def validate_event_slug(self, value):
        """Validate that event exists and is active"""
        try:
            event = Event.objects.get(slug=value, is_active=True)
            return value
        except Event.DoesNotExist:
            raise serializers.ValidationError("Event not found or is not active")


class PaymentVerifySerializer(serializers.Serializer):
    """Serializer for payment verification response"""
    status = serializers.CharField()
    message = serializers.CharField()
    tickets = TicketSerializer(many=True, required=False)
    payment = PaymentSerializer(required=False)


class PayoutRequestSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source='user.email', read_only=True)
    event_name = serializers.CharField(source='event.name', read_only=True, default=None)
    reference = serializers.CharField(read_only=True)

    class Meta:
        model = PayoutRequest
        fields = [
            'id', 'reference', 'user_email', 'event', 'event_name', 'amount', 'currency',
            'method', 'bank_name', 'account_number', 'account_name',
            'wallet_address', 'wallet_type', 'status', 'hold_reason', 'requested_at', 'processed_at',
        ]
        read_only_fields = ['id', 'user_email', 'event_name', 'status', 'hold_reason', 'requested_at', 'processed_at']

    def validate_account_number(self, value):
        value = (value or '').strip()
        if value and not re.fullmatch(r'\d{10}', value):
            raise serializers.ValidationError('A bank account number is 10 digits.')
        return value

    def validate_wallet_address(self, value):
        value = (value or '').strip()
        if value and not re.fullmatch(r'[A-Za-z0-9]{26,100}', value):
            raise serializers.ValidationError('That does not look like a wallet address. Copy it again and check it.')
        return value

    def validate_amount(self, value):
        # A zero or negative amount would be added to the balance instead of taken from it.
        if value is None or value <= 0:
            raise serializers.ValidationError('Enter an amount greater than zero.')
        return value

    def validate(self, attrs):
        method = attrs.get('method')
        if method == 'bank':
            missing = [f for f in ('bank_name', 'account_number', 'account_name') if not attrs.get(f)]
            if missing:
                raise serializers.ValidationError(
                    {f: 'This field is required for bank payouts.' for f in missing}
                )
        elif method == 'wallet':
            if not attrs.get('wallet_address'):
                raise serializers.ValidationError(
                    {'wallet_address': 'This field is required for wallet payouts.'}
                )
        return attrs