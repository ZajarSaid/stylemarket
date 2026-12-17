from django.http import FileResponse
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied
from rest_framework.pagination import PageNumberPagination
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response

from accounts.permissions import IsSeller
from accounts.views import PrivateView, validated
from . import services
from .media import clean_photo
from .models import Application, Media, Store
from .serializers import Apply, ApplicationOutput, Decision, StoreEdit, StoreOutput, PhotoInput


def page(request, queryset, serializer):
    pages = PageNumberPagination()
    rows = pages.paginate_queryset(queryset, request)
    return pages.get_paginated_response(serializer(rows, many=True).data)


class ApplyView(PrivateView):
    def post(self, request):
        application = services.submit(request.user, **validated(Apply, request))
        return Response(ApplicationOutput(application).data, status=201)


class MyApplication(PrivateView):
    def get(self, request):
        latest = Application.objects.filter(user=request.user).order_by("-submitted_at").first()
        return Response(ApplicationOutput(latest).data) if latest else Response(status=204)


class Applications(PrivateView):
    def get(self, request):
        if not request.user.has_perm("stores.review_application"):
            raise PermissionDenied()
        rows = Application.objects.filter(state="pending").order_by("submitted_at")
        return page(request, rows, ApplicationOutput)


class Review(PrivateView):
    def post(self, request, pk):
        result = services.decide(request.user, pk, **validated(Decision, request))
        return Response(ApplicationOutput(result).data)


class SellerView(PrivateView):
    permission_classes = [IsSeller]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        self.store = get_object_or_404(Store, owner=request.user, active=True)


class Profile(SellerView):
    def get(self, request):
        return Response(StoreOutput(self.store).data)

    def patch(self, request):
        serializer = StoreEdit(self.store, data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(StoreOutput(serializer.save()).data)


class Upload(SellerView):
    parser_classes = [MultiPartParser]

    def post(self, request):
        data = validated(PhotoInput, request)
        media = Media.objects.create(store=self.store, file=clean_photo(data["file"]), alt=data["alt"])
        return Response({"id": media.pk, "alt": media.alt, "url": f"/api/v1/seller/media/{media.pk}/"},
                        status=201)


class Photo(SellerView):
    def get(self, request, pk):
        media = get_object_or_404(Media, store=self.store, pk=pk)
        return FileResponse(media.file.open("rb"), content_type="image/jpeg")
