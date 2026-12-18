from django.db.models import Exists, OuterRef, Q, Subquery

from accounts.permissions import roles
from stores.selectors import published, visible_stores
from .models import Comment, Inquiry, Message


def visible_comments():
    return Comment.objects.filter(state="visible", author__is_active=True)


def threads(user, side=None):
    assigned = roles(user)
    scope = Q(pk__in=[])
    if side != "seller" and "customer" in assigned and user.contact_set.filter(retired_at=None).exists():
        scope |= Q(author=user)
    if side != "customer" and "seller" in assigned:
        scope |= Q(product__store__owner=user)
    last = Message.objects.filter(inquiry_id=OuterRef("pk")).order_by("-created_at", "-id")
    return Inquiry.objects.filter(scope, product__store__in=visible_stores(),
                                  author__is_active=True).select_related("product__store").annotate(
        can_reply=Exists(published().filter(pk=OuterRef("product_id"))),
        unread=Exists(last.exclude(author=user).filter(read_at=None)),
        last_author=Subquery(last.values("author_id")[:1]),
    ).order_by("-updated_at", "id")
