from django.db import transaction
from django.utils import timezone
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle

from accounts.permissions import IsSeller
from accounts.views import PrivateView, validated
from catalog.public import paginate
from stores.selectors import published, visible_stores
from subscriptions.permissions import VerifiedCustomer
from .models import Comment, Inquiry, Message, Report
from .selectors import threads, visible_comments
from .serializers import ReadInput, CommentInput, CommentOutput, MessageInput, MessageOutput, ReportInput, ThreadOutput


class WriteLimit(SimpleRateThrottle):
    rate = "12/min"

    def get_cache_key(self, request, view):
        if request.method == "POST":
            return f"engagement:{request.user.pk}"


def public_items():
    return published().filter(store__in=visible_stores())


class CustomerWrite(PrivateView):
    permission_classes = [VerifiedCustomer]
    throttle_classes = [WriteLimit]


class Comments(CustomerWrite):
    def get_permissions(self):
        return [AllowAny()] if self.request.method in ("GET", "HEAD") else super().get_permissions()

    def get(self, request, pk):
        product = get_object_or_404(public_items(), pk=pk)
        rows = visible_comments().filter(product=product).select_related("author").order_by("-created_at", "id")
        return paginate(request, rows, CommentOutput)

    def post(self, request, pk):
        product = get_object_or_404(public_items().exclude(store__owner=request.user), pk=pk)
        comment = Comment.objects.create(product=product, author=request.user, **validated(CommentInput, request))
        return Response(CommentOutput(comment).data, status=201)


class Flag(CustomerWrite):
    @transaction.atomic
    def post(self, request, pk):
        comment = get_object_or_404(visible_comments().select_for_update().filter(product__in=public_items())
                                    .exclude(author=request.user), pk=pk)
        Report.objects.get_or_create(comment=comment, author=request.user, defaults=validated(ReportInput, request))
        return Response(status=204)


class Start(CustomerWrite):
    @transaction.atomic
    def post(self, request, pk):
        product = get_object_or_404(public_items().exclude(store__owner=request.user), pk=pk)
        data = validated(MessageInput, request)
        thread = Inquiry.objects.create(author=request.user, product=product)
        Message.objects.create(inquiry=thread, author=request.user, **data)
        return Response(ThreadOutput(threads(request.user).get(pk=thread.pk)).data, status=201)


class Inbox(PrivateView):
    side = "customer"

    def get_permissions(self):
        return [IsSeller() if self.side == "seller" else VerifiedCustomer()]

    def get(self, request):
        return paginate(request, threads(request.user, self.side), ThreadOutput)


class Conversation(PrivateView):
    def get(self, request, pk):
        thread = get_object_or_404(threads(request.user), pk=pk)
        return Response({**ThreadOutput(thread).data, "messages": MessageOutput(thread.messages.all(), many=True).data})


class MarkRead(PrivateView):
    def post(self, request, pk):
        thread = get_object_or_404(threads(request.user), pk=pk)
        last = get_object_or_404(thread.messages, pk=validated(ReadInput, request)["through"])
        thread.messages.exclude(author=request.user).filter(
            read_at=None, created_at__lte=last.created_at
        ).update(read_at=timezone.now())
        return Response(status=204)


class Reply(PrivateView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [WriteLimit]

    @transaction.atomic
    def post(self, request, pk):
        thread = get_object_or_404(threads(request.user).select_for_update(of=("self",)), pk=pk)
        if not thread.can_reply:
            raise PermissionDenied("This listing is unavailable. The conversation is read-only.")
        message = Message.objects.create(inquiry=thread, author=request.user, **validated(MessageInput, request))
        thread.save(update_fields=["updated_at"])
        return Response(MessageOutput(message).data, status=201)
