from rest_framework import serializers
from accounts.serializers import Input


class Phone(Input):
    phone = serializers.RegexField(r"^\+255[67][0-9]{8}\Z", max_length=13)


class Proof(Input):
    challenge_id = serializers.UUIDField()
    code = serializers.RegexField(r"^[0-9]{6}\Z")
