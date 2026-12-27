# Create your views here.
import logging

from django.conf import settings
from drf_yasg.utils import swagger_auto_schema
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from load_balancer import serializers
from utils.parsers.bigip_client_ssl_cmd import format_key_name
from .tasks import (
    activation_cert__trigger,
    check_if_cert_in_use__trigger,
    generate_csr_and_pk__trigger,
    import_cert__trigger,
    import_private_key__trigger,
    retrieve_cert_info__trigger,
    retrieve_serial_number__trigger,
    retrieve_infos_for_activation_cert__trigger,
    save_config__trigger
)

logger = logging.getLogger(__name__)


class LBCertViewSet(viewsets.GenericViewSet):
    @swagger_auto_schema(method='post',
                         request_body=serializers.CertNameSerializer)
    @action(detail=False, methods=['post'])
    def retrieve_serial_number(self, request):
        serializer = serializers.CertNameSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        partition = serializer.validated_data['partition']
        cmd = (f'tmsh list sys file ssl-cert /{partition}/'
               f'{serializer.validated_data["cert_name"]} serial-number')
        kwargs = {
            "source": serializer.validated_data['hostname'],
            "cmd": cmd
        }
        task = retrieve_serial_number__trigger.apply_async(kwargs=kwargs)
        return Response({'task_id': task.id})
        # rest = retrieve_serial_number(**kwargs)
        # return Response(rest)

    @swagger_auto_schema(method='post',
                         request_body=serializers.CertNameSerializer)
    @action(detail=False, methods=['post'])
    def retrieve_cert_info(self, request):
        serializer = serializers.CertNameSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        partition = serializer.validated_data['partition']
        cmd = f'tmsh list sys crypto cert /{partition}/{serializer.validated_data["cert_name"]}'
        kwargs = {
            "source": serializer.validated_data['hostname'],
            "cmd": cmd
        }
        task = retrieve_cert_info__trigger.apply_async(kwargs=kwargs)
        return Response({'task_id': task.id})

    @swagger_auto_schema(method='post',
                         request_body=serializers.CertNameSerializer)
    @action(detail=False, methods=['post'])
    def check_if_cert_in_use(self, request):
        serializer = serializers.CertNameSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        partition = serializer.validated_data['partition']
        cmd = f'tmsh list ltm profile client-ssl /\*/*'
        kwargs = {
            "source": serializer.validated_data['hostname'],
            "cmd": cmd,
            "cert_name": serializer.validated_data['cert_name'],
            "partition": partition,
        }
        task = check_if_cert_in_use__trigger.apply_async(kwargs=kwargs)
        return Response({'task_id': task.id})

    @swagger_auto_schema(method='post',
                         request_body=serializers.CertInfoSerializer)
    @action(detail=False, methods=['post'])
    def generate_csr_and_pk(self, request):
        serializer = serializers.CertInfoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        validated_data = serializer.validated_data
        new_key_name = format_key_name(validated_data["cert_name"])
        cmd = f'tmsh create sys crypto key {new_key_name} gen-csr ' \
              f'common-name "{validated_data["common_name"]}" '
        cmd += f'country "{validated_data["country"]}" ' if validated_data.get("country") != "" else ""
        cmd += f'subject-alternative-name "{validated_data["subject_alternative_name"]}" ' if validated_data.get("subject_alternative_name") != "" else ""
        cmd += f'organization "{validated_data["organization"]}" ' if validated_data.get("organization") != "" else ""
        cmd += f'city "{validated_data["city"]}" ' if validated_data.get("city") != "" else ""
        cmd += f'ou "{validated_data["ou"]}" ' if validated_data.get("ou") != "" else ""
        cmd += f'state "{validated_data["state"]}" ' if validated_data.get("state") != "" else ""
        cmd += f'email-address "{validated_data["email_address"]}" ' if validated_data.get("email_address") != "" else ""

        logger.info(f'generate csr to device: {serializer.validated_data["hostname"]} '
                    f'by command: {cmd}')
        kwargs = {
            "source": serializer.validated_data['hostname'],
            "cmd": cmd
        }
        task = generate_csr_and_pk__trigger.apply_async(kwargs=kwargs)
        return Response({'task_id': task.id})

    @swagger_auto_schema(method='post',
                         request_body=serializers.ImportCertSerializer)
    @action(detail=False, methods=['post'])
    def import_cert(self, request):
        serializer = serializers.ImportCertSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        kwargs = {
            "source": serializer.validated_data['hostname'],
            "name": serializer.validated_data['new_cert_name'],
            "cert_content": serializer.validated_data['cert_content']
        }
        task = import_cert__trigger.apply_async(kwargs=kwargs)
        return Response({'task_id': task.id})

    @swagger_auto_schema(method='post',
                         request_body=serializers.SaveConfigSerializer)
    @action(detail=False, methods=['post'])
    def save_config(self, request):
        serializer = serializers.SaveConfigSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cmd = 'tmsh save sys config'
        logger.info(f'generate csr to device: {serializer.validated_data["hostname"]} '
                    f'by command: {cmd}')
        kwargs = {
            "source": serializer.validated_data['hostname'],
            "cmd": cmd
        }
        task = save_config__trigger.apply_async(kwargs=kwargs)
        return Response({'task_id': task.id})

    @swagger_auto_schema(method='post',
                         request_body=serializers.ImportPrivateKeySerializer)
    @action(detail=False, methods=['post'])
    def import_private_key(self, request):
        serializer = serializers.ImportPrivateKeySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        kwargs = {
            "source": serializer.validated_data['src_host'],
            "key_name": serializer.validated_data['key_name'],
            "dest_host": serializer.validated_data['dest_host']
        }
        task = import_private_key__trigger.apply_async(kwargs=kwargs)
        return Response({'task_id': task.id})

    @swagger_auto_schema(method="post",
                         request_body=serializers.SSLProfileSerializer)
    @action(detail=False, methods=["post"])
    def retrieve_infos_for_activation_cert(self, request):
        serializer = serializers.SSLProfileSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_cert_name = serializer.validated_data["new_cert_name"]
        new_key_name = format_key_name(new_cert_name)
        cmd = f"tmsh list ltm profile client-ssl /\*/* one-line"
        logger.info(f"retrieve ssl profile and cert-key-chain: {serializer.validated_data['hostname']}, "
                    f"by command: {cmd}")
        kwargs = {
            "source": serializer.validated_data["hostname"],
            "cert_name": serializer.validated_data["cert_name"],
            "new_cert_name": new_cert_name,
            "new_key_name": new_key_name,
            "partition": serializer.validated_data["partition"],
            "cmd": cmd
        }
        task = retrieve_infos_for_activation_cert__trigger.apply_async(kwargs=kwargs)
        return Response({"task_id": task.id})

    @swagger_auto_schema(method="post",
                         request_body=serializers.ActivationCertSerializer)
    @action(detail=False, methods=["post"])
    def activation_cert(self, request):
        serializer = serializers.ActivationCertSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        hostname = serializer.validated_data['hostname']
        ssl_profile = serializer.validated_data["ssl_profile"]
        cert_key_chain = serializer.validated_data["cert_key_chain"]
        new_cert_name = serializer.validated_data["new_cert_name"]
        new_key_name = serializer.validated_data["new_key_name"]
        cmd = f"tmsh modify ltm profile client-ssl {ssl_profile} cert-key-chain modify " \
              f"{{ {cert_key_chain} {{ cert {new_cert_name} key {new_key_name} }} }}"
        logger.info(f"activation ssl profile and cert: {hostname}, "
                    f"by command: {cmd}")
        kwargs = {
            "source": hostname,
            "cmd": cmd
        }
        task = activation_cert__trigger.apply_async(kwargs=kwargs)
        return Response({"task_id": task.id})
