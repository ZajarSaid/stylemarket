from django.shortcuts import get_object_or_404
from rest_framework.response import Response

from accounts.serializers import Input
from accounts.views import validated
from stores.views import SellerView, page
from . import selectors, services
from .models import Category, Collection
from .serializers import (
    Availability, CategoryOutput, CollectionInput, CollectionOutput, ProductInput, ProductOutput,
)


def changes(serializer, request):
    data = serializer(data=request.data, partial=True)
    data.is_valid(raise_exception=True)
    return data.validated_data


class Categories(SellerView):
    def get(self, request):
        return page(request, Category.objects.order_by("name"), CategoryOutput)


class Products(SellerView):
    def get(self, request):
        base = selectors.seller_products(self.store)
        response = page(request, selectors.filtered(base, request.query_params), ProductOutput)
        response.data["summary"] = selectors.summary(base)
        return response

    def post(self, request):
        product = services.save_product(self.store, validated(ProductInput, request))
        return Response(ProductOutput(product).data, status=201)


class Detail(SellerView):
    def get(self, request, pk):
        return Response(ProductOutput(services.current_product(self.store, pk)).data)

    def patch(self, request, pk):
        product = services.save_product(self.store, changes(ProductInput, request), pk)
        return Response(ProductOutput(product).data)

    def delete(self, request, pk):
        services.transition(self.store, pk, "delete")
        return Response(status=204)


class Transition(SellerView):
    def post(self, request, pk, action):
        validated(Input, request)
        return Response(ProductOutput(services.transition(self.store, pk, action)).data)


class Option(SellerView):
    def patch(self, request, pk, variant_id):
        product = services.set_availability(self.store, pk, variant_id, **validated(Availability, request))
        return Response(ProductOutput(product).data)


class Collections(SellerView):
    def get(self, request):
        rows = Collection.objects.filter(store=self.store).prefetch_related("items").order_by("name")
        return page(request, rows, CollectionOutput)

    def post(self, request):
        obj = services.save_collection(self.store, validated(CollectionInput, request))
        return Response(CollectionOutput(obj).data, status=201)


class CollectionDetail(SellerView):
    def patch(self, request, pk):
        obj = services.save_collection(self.store, changes(CollectionInput, request), pk)
        return Response(CollectionOutput(obj).data)
