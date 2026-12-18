from django.db import IntegrityError, transaction
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from accounts.authentication import start_session
from accounts.views import CredentialView, PrivateView, AuthThrottle, validated, tokens
from subscriptions.permissions import VerifiedCustomer
from .services import issue, redeem
from .serializers import Phone, Proof


class ChallengeView(CredentialView):
    change = False

    def post(self, request):
        phone = validated(Phone, request)["phone"]
        try:
            key = issue(phone, request.user if self.change else None)
        except IntegrityError:
            raise ValidationError("Please request another code.")
        return Response({"challenge_id": key, "expires_in": 300}, status=202)


class VerifyView(CredentialView):
    change = False

    def post(self, request):
        data = validated(Proof, request)
        try:
            with transaction.atomic():
                user = redeem(**data, owner=request.user if self.change else None)
                if user:
                    return tokens(start_session(user))
        except IntegrityError:
            pass
        raise ValidationError("Verification failed. Check the code or request another.")


class ChangeContact(PrivateView):
    permission_classes = [VerifiedCustomer]
    throttle_classes = [AuthThrottle]
    change = True

    def post(self, request, step):
        if step == "challenges":
            return ChallengeView.post(self, request)
        return VerifyView.post(self, request)
