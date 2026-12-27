from django.conf import settings
from ..panapi import get_api_key
from utils.cmd_strings import palo_alto_cmd

PROTOCOL_MAPPING = {
    'tcp': '6',
    'udp': '17',
    'icmp': '1',
}
NAT = 'nat'
SECURITY = 'security'


def _get_provider(hostname, vsys=None):
    return {
        'ip_address': hostname,
        'api_key': get_api_key(hostname=hostname, vsys=vsys)
    }


def _get_play_source(tasks):
    return dict(
        name="Ansible Play",
        hosts='all',
        connection='local',
        collections=['paloaltonetworks.panos'],
        gather_facts='no',
        remote_user=settings.SERVICE_ACCOUNTS['user'],
        tasks=tasks
    )


def _get_match_rule_play_source(*, hostname, vsys, dst_ip, dst_port, src_ip,
                                protocol, rule_type, src_zone, dst_zone,
                                application=None):
    """reference:
    https://ansible-pan.readthedocs.io/en/latest/modules/panos_match_rule_module.html
    :type rule_type: str, choice: NAT or SECURITY
    """
    protocol_number = PROTOCOL_MAPPING[protocol]
    args = {
        'provider': _get_provider(hostname, vsys),
        'destination_ip': dst_ip,
        'destination_port': dst_port,
        'source_ip': src_ip,
        'protocol': protocol_number,
        'rule_type': rule_type,
        'vsys': vsys,
        'source_zone': src_zone,
        'destination_zone': dst_zone
    }
    if application:
        args['application'] = application
    tasks = [
        {
            "action": {
                "module": 'panos_match_rule',
                "args": args,
            },
        },
    ]
    return _get_play_source(tasks)


def get_nat_testing_play_source(*, hostname, vsys, dst_ip, dst_port, src_ip,
                                src_zone, dst_zone, protocol):
    play_source = _get_match_rule_play_source(
        hostname=hostname, vsys=vsys, src_ip=src_ip, dst_ip=dst_ip,
        dst_port=dst_port, src_zone=src_zone, dst_zone=dst_zone,
        protocol=protocol, rule_type=NAT)
    return play_source


def get_security_testing_play_source(*, hostname, vsys, dst_ip, dst_port,
                                     src_ip, protocol, src_zone, dst_zone,
                                     application):
    play_source = _get_match_rule_play_source(
        hostname=hostname, vsys=vsys, src_ip=src_ip, dst_ip=dst_ip,
        dst_port=dst_port, protocol=protocol, rule_type=SECURITY,
        src_zone=src_zone, dst_zone=dst_zone, application=application)
    return play_source


def _get_cmd_task(*, hostname, cmd):
    """reference
    https://ansible-pan.readthedocs.io/en/latest/modules/panos_op_module.html#
    """
    args = {
        'provider': _get_provider(hostname),
        'cmd': cmd
    }
    return {
        "action": {
            "module": 'panos_op',
            "args": args,
        },
    }


def get_base_info_play_source(hostname):
    t1 = _get_cmd_task(hostname=hostname, cmd=palo_alto_cmd.show_system_info)
    t2 = _get_cmd_task(hostname=hostname,
                       cmd=palo_alto_cmd.request_license_info)
    return _get_play_source([t1, t2])
