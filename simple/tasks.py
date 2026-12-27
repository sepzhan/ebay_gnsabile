import json
import logging
import re
import socket

from celery import shared_task
from django.conf import settings
from django_redis import get_redis_connection
from netmiko import ConnectHandler

from utils.cmd_strings import palo_alto_cmd
from utils.const import (
    ADDR_OBJ_CACHE_KEY,
    BIGIP,
    FW_HOSTNAME_DATA_CACHE_KEY,
    FW_SERIAL_DATA_CACHE_KEY,
    PALOALTO_PANOS,
    PANOS,
)
from utils.exceptions import AnsibleTaskFailure
from utils.parsers.bigip_show_cmd import parse_show_sys_license
from utils.single_play import run_play
from .utils.helper import update_nat_result
from .utils.play_templates import panos, bigip
from .utils.panapi import (fetch_addr_objs, fetch_all_devices,
                           get_passive_fw_hostname)

logger = logging.getLogger(__name__)


@shared_task
def update_firewall_address_objects():
    addr_objs = fetch_addr_objs()
    redis = get_redis_connection()
    redis.hmset(ADDR_OBJ_CACHE_KEY, addr_objs)


@shared_task
def update_firewall_ha_state():
    hostname_mapping, serial_mapping = fetch_all_devices()
    new_hostname_mapping = {}
    for k, v in hostname_mapping.items():
        new_hostname_mapping[k] = json.dumps(v)
    new_serial_mapping = {}
    for k, v in serial_mapping.items():
        new_serial_mapping[k] = json.dumps(v)
    redis = get_redis_connection()
    redis.hmset(FW_HOSTNAME_DATA_CACHE_KEY, new_hostname_mapping)
    redis.hmset(FW_SERIAL_DATA_CACHE_KEY, new_serial_mapping)


@shared_task
def palo_alto_base_info(source):
    ret = {'os': PANOS}
    if not source.endswith('ebay.com'):
        source += settings.HOSTNAME_SUFFIX['PALO_ALTO']
    play_source = panos.get_base_info_play_source(source)
    run_results = run_play(sources=source, play_source=play_source)
    for result in run_results:
        if not result.successful:
            raise AnsibleTaskFailure(result.result)
        r = json.loads(result.result['stdout'])['response']['result']
        if 'system' in r:
            ret.update(r['system'])
            ret['mgmt_ip'] = r['system']['ip-address']
        else:
            ret.update(r)
    return ret


@shared_task
def logs_palo_alto_base_info(source):
    if not source.endswith('ebay.com'):
        source += settings.HOSTNAME_SUFFIX['PALO_ALTO']
    dev_info = {
        'device_type': PALOALTO_PANOS,
        'ip': socket.gethostbyname(source),
        'username': settings.SERVICE_ACCOUNTS["user"],
        'password': settings.SERVICE_ACCOUNTS["pw"],
    }
    with ConnectHandler(**dev_info) as dev_connection:
        result = {'os': PALOALTO_PANOS}
        output = dev_connection.send_command(palo_alto_cmd.show_system_info)

        for line in output.split('\n'):
            match = re.match(r'^(\S+):\s+(.*)$', line)
            if match:
                key = match.group(1)
                value = match.group(2)
                if value.lower() == 'none':
                    value = None
                result[key] = value
        result["mgmt_ip"] = result["ip-address"]
        return result


@shared_task
def bigip_base_info(source):
    ret = {'os': BIGIP}
    if not source.endswith('ebay.com') and source not in settings.LB_SERVERS_WITHOUT_ILO:
        source += settings.HOSTNAME_SUFFIX['BIGIP']
    play_source = bigip.get_base_info_play_source(source)
    run_results = run_play(sources=source, play_source=play_source)
    for i, result in enumerate(run_results):
        if not result.successful:
            raise AnsibleTaskFailure(result.result)
        if 'devices' in result.result:
            device_info = result.result['devices'][0]
            ret.update(device_info)
        else:
            raw_license_info = result.result['stdout']
            license_info = parse_show_sys_license(raw_license_info[0])
            ret['license'] = license_info
    return ret


@shared_task
def palo_alto_nat_testing(*, hostname, vsys, dst_ip, dst_port, src_ip,
                          src_zone, dst_zone, protocol):
    raw_source = hostname
    hostname = get_passive_fw_hostname(hostname)
    if not hostname.endswith('ebay.com'):
        hostname += settings.HOSTNAME_SUFFIX['PALO_ALTO']
    play_source = panos.get_nat_testing_play_source(
        hostname=hostname, vsys=vsys, dst_ip=dst_ip, dst_port=dst_port,
        src_ip=src_ip, protocol=protocol, src_zone=src_zone, dst_zone=dst_zone)
    run_result = run_play(sources=hostname, play_source=play_source)[0]
    ret = {'host': raw_source, 'rule': None}
    if not run_result.successful:
        if ('msg' in run_result.result and
                'No nat-policy' in run_result.result['msg']):
            return ret
        raise AnsibleTaskFailure(run_result.result)
    if rule := run_result.result.get('rule'):
        update_nat_result(rule)
        ret['rule'] = rule
    return ret


@shared_task
def palo_alto_security_testing(
        *, hostname, vsys, dst_ip, dst_port, src_ip, src_zone, dst_zone,
        protocol, application=None):
    raw_source = hostname
    hostname = get_passive_fw_hostname(hostname)
    if not hostname.endswith('ebay.com'):
        hostname += settings.HOSTNAME_SUFFIX['PALO_ALTO']
    play_source = panos.get_security_testing_play_source(
        hostname=hostname, vsys=vsys, dst_ip=dst_ip, dst_port=dst_port,
        src_ip=src_ip, protocol=protocol, src_zone=src_zone, dst_zone=dst_zone,
        application=application)
    run_result = run_play(sources=hostname, play_source=play_source)[0]
    if not run_result.successful:
        raise AnsibleTaskFailure(run_result.result)
    ret = {'host': raw_source, 'rule': None}
    if rule := run_result.result.get('rule'):
        ret['rule'] = rule
    return ret
