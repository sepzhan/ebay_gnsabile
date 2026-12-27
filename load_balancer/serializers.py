author__ = 'cwang14'

from rest_framework import serializers


class CertNameSerializer(serializers.Serializer):
    hostname = serializers.CharField()
    cert_name = serializers.CharField()
    partition = serializers.CharField()


class SSLProfileSerializer(serializers.Serializer):
    hostname = serializers.CharField()
    cert_name = serializers.CharField()
    new_cert_name = serializers.CharField()
    partition = serializers.CharField()


class ImportCertSerializer(serializers.Serializer):
    hostname = serializers.CharField()
    new_cert_name = serializers.CharField()
    cert_content = serializers.CharField()


class SaveConfigSerializer(serializers.Serializer):
    hostname = serializers.CharField()


class ImportPrivateKeySerializer(serializers.Serializer):
    dest_host = serializers.CharField()
    key_name = serializers.CharField()
    src_host = serializers.CharField()


class CertInfoSerializer(serializers.Serializer):
    hostname = serializers.CharField()
    cert_name = serializers.CharField()
    common_name = serializers.CharField()
    country = serializers.CharField(allow_blank=True)
    subject_alternative_name = serializers.CharField(allow_blank=True)
    organization = serializers.CharField(allow_blank=True)
    city = serializers.CharField(allow_blank=True)
    ou = serializers.CharField(allow_blank=True)
    state = serializers.CharField(allow_blank=True)
    email_address = serializers.CharField(allow_blank=True)


class ActivationCertSerializer(serializers.Serializer):
    hostname = serializers.CharField()
    ssl_profile = serializers.CharField()
    cert_key_chain = serializers.CharField()
    new_cert_name = serializers.CharField()
    new_key_name = serializers.CharField()
