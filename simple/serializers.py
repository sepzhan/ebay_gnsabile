from rest_framework import serializers


class HostnameSerializer(serializers.Serializer):
    hostname = serializers.CharField()


class PaloAltoSerializer(serializers.Serializer):
    hostname = serializers.CharField()
    tag = serializers.CharField(allow_null=True, help_text="device tag")


class NatTestingSerializer(serializers.Serializer):
    hostname = serializers.CharField()
    vsys = serializers.CharField()
    src_ip = serializers.CharField(help_text='source ip')
    dst_ip = serializers.CharField(help_text='destination ip')
    src_zone = serializers.CharField(help_text='source zone')
    dst_zone = serializers.CharField(help_text='destination zone')
    dst_port = serializers.IntegerField(help_text='destination port')
    protocol = serializers.ChoiceField(choices=['tcp', 'udp', 'icmp'],
                                       default='tcp')


class SecurityTestingSerializer(serializers.Serializer):
    hostname = serializers.CharField()
    vsys = serializers.CharField()
    src_ip = serializers.CharField(help_text='source ip')
    dst_ip = serializers.CharField(help_text='destination ip')
    src_zone = serializers.CharField(help_text='source zone')
    dst_zone = serializers.CharField(help_text='destination zone')
    dst_port = serializers.IntegerField(help_text='destination port')
    protocol = serializers.ChoiceField(choices=['tcp', 'udp', 'icmp'],
                                       default='tcp')
    application = serializers.CharField(max_length=64, allow_blank=True,
                                        required=False)
