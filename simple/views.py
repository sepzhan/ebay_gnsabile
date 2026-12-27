from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from drf_yasg.utils import swagger_auto_schema
from django.conf import settings

from utils.const import PANLOG_TAG
from .tasks import (
    bigip_base_info,
    logs_palo_alto_base_info,
    palo_alto_base_info,
    palo_alto_nat_testing,
    palo_alto_security_testing,
)
from . import serializers
from .utils.panapi import (fetch_configuration, get_passive_fw_hostname,
                           fetch_applications)


class PaloAltoViewSet(viewsets.GenericViewSet):

    @swagger_auto_schema(
        method='post',
        request_body=serializers.PaloAltoSerializer
    )
    @action(detail=False, methods=['post'])
    def retrieve_base_info(self, request):
        serializer = serializers.PaloAltoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if PANLOG_TAG == serializer.validated_data["tag"]:
            task = logs_palo_alto_base_info.apply_async(
                kwargs={"source": serializer.validated_data['hostname']}
            )
            return Response({'task_id': task.id})
        task = palo_alto_base_info.apply_async(
            kwargs={"source": serializer.validated_data['hostname']}
        )
        return Response({'task_id': task.id})

    @swagger_auto_schema(method='post',
                         request_body=serializers.NatTestingSerializer)
    @action(detail=False, methods=['post'])
    def nat_testing(self, request):
        serializer = serializers.NatTestingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        task = palo_alto_nat_testing.apply_async(kwargs=serializer.data)
        return Response({'task_id': task.id})

    @swagger_auto_schema(method='post',
                         request_body=serializers.SecurityTestingSerializer)
    @action(detail=False, methods=['post'])
    def security_testing(self, request):
        serializer = serializers.SecurityTestingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        task = palo_alto_security_testing.apply_async(kwargs=serializer.data)
        return Response({'task_id': task.id})


class BigIPViewSet(viewsets.GenericViewSet):

    @swagger_auto_schema(method='post',
                         request_body=serializers.HostnameSerializer)
    @action(detail=False, methods=['post'])
    def retrieve_base_info(self, request):
        serializer = serializers.HostnameSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        task = bigip_base_info.apply_async(
            kwargs={"source": serializer.validated_data['hostname']}
        )
        return Response({'task_id': task.id})


class InstantPaloAltoViewSet(viewsets.GenericViewSet):
    @action(detail=False, methods=['get'])
    def get_configuration(self, request):
        hostname = request.query_params['hostname']
        hostname = get_passive_fw_hostname(hostname)
        if not hostname.endswith('ebay.com'):
            hostname += settings.HOSTNAME_SUFFIX['PALO_ALTO']

        error, xml = fetch_configuration(hostname)
        if error:
            return Response(
                {'error': f'get configuration failed: {hostname}, '
                          f'error: {error}'},
                status=status.HTTP_400_BAD_REQUEST)
        return Response({"xml": xml})

    @action(detail=False, methods=['get'])
    def get_applications(self, request):
        return Response(fetch_applications())
