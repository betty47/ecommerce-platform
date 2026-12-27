from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import OneTimeToken, User


class RegistrationSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    password_confirm = serializers.CharField(write_only=True)
    first_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True)

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError({"password_confirm": "Passwords do not match."})
        validate_password(attrs["password"])
        email = User.objects.normalize_email_address(attrs["email"])
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError({"email": "Unable to register with this email."})
        attrs["email"] = email
        return attrs

    def create(self, validated_data):
        validated_data.pop("password_confirm")
        password = validated_data.pop("password")
        return User.objects.create_user(password=password, **validated_data)


class EmailLoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        email = User.objects.normalize_email_address(attrs["email"])
        password = attrs.get("password")
        user = authenticate(email=email, password=password)
        if user is None or not user.is_active:
            raise serializers.ValidationError("Unable to log in with these credentials.")
        refresh = RefreshToken.for_user(user)
        token = refresh.access_token
        token["email"] = user.email
        return {
            "access": str(token),
            "refresh": str(refresh),
        }


class VerifyEmailSerializer(serializers.Serializer):
    token = serializers.CharField(write_only=True)

    def validate_token(self, token):
        hashed = OneTimeToken.hash_token(token)
        record = (
            OneTimeToken.objects.select_related("user")
            .filter(token_hash=hashed, purpose=OneTimeToken.Purpose.EMAIL_VERIFICATION)
            .first()
        )
        if not record or not record.is_usable():
            raise serializers.ValidationError("Verification token is invalid or expired.")
        return record


class ResendVerificationSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ResetPasswordSerializer(serializers.Serializer):
    token = serializers.CharField(write_only=True)
    password = serializers.CharField(write_only=True)
    password_confirm = serializers.CharField(write_only=True)

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError({"password_confirm": "Passwords do not match."})
        validate_password(attrs["password"])
        hashed = OneTimeToken.hash_token(attrs["token"])
        record = (
            OneTimeToken.objects.select_related("user")
            .filter(token_hash=hashed, purpose=OneTimeToken.Purpose.PASSWORD_RESET)
            .first()
        )
        if not record or not record.is_usable():
            raise serializers.ValidationError({"token": "Reset token is invalid or expired."})
        attrs["record"] = record
        return attrs


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    password = serializers.CharField(write_only=True)
    password_confirm = serializers.CharField(write_only=True)

    def validate(self, attrs):
        user = self.context["request"].user
        if not user.check_password(attrs["current_password"]):
            raise serializers.ValidationError(
                {"current_password": "Current password is incorrect."}
            )
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError({"password_confirm": "Passwords do not match."})
        validate_password(attrs["password"], user)
        return attrs
