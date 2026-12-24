"""
Short-lived shared answers for signed-out visitors.

When an event is announced, thousands of people ask for the same few pages at once. Each answer is worked out
once and reused for a few seconds. Signed-in people always get a fresh answer, because theirs includes their
role and private details. Checkout never reads from here: seats and prices are always checked live.
"""
import hashlib

from django.core.cache import caches

PUBLIC_CACHE_SECONDS = 15


def is_signed_out(request):
    return not request.user.is_authenticated and 'HTTP_AUTHORIZATION' not in request.META


def shared_answer(request, name, build):
    """The stored answer called `name`, or build() (stored for next time). Signed-in requests always build."""
    if not is_signed_out(request):
        return build()
    # Image links are built from the address the request came in on, so that is part of the key.
    key = hashlib.sha256(f'{request.scheme}:{request.get_host()}:{name}'.encode()).hexdigest()
    data = caches['public'].get(key)
    if data is None:
        data = build()
        caches['public'].set(key, data, PUBLIC_CACHE_SECONDS)
    return data
