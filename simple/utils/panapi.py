import json
import logging
import re
import xml
from typing import Type, Union

import requests
import xmltodict
from django.conf import settings
from django.core.cache import cache
from django_redis import get_redis_connection
from panos.base import PanDevice
from panos.errors import PanConnectionTimeout, PanURLError
from panos.firewall import Firewall
from panos.objects import AddressObject, ApplicationObject
from panos.panorama import Panorama, DeviceGroup

from utils.const import (API_KEY_PREFIX, ADDR_OBJ_CACHE_KEY,
                         FW_HOSTNAME_DATA_CACHE_KEY, FW_SERIAL_DATA_CACHE_KEY,
                         HA_PASSIVE)

logger = logging.getLogger(__name__)


def get_api_key(*, hostname, vsys=None,
                device_class: Type[PanDevice] = Firewall):
    username = settings.SERVICE_ACCOUNTS['user']
    password = settings.SERVICE_ACCOUNTS['pw']
    cache_key = f'{API_KEY_PREFIX}{hostname}:{vsys}:{username}'
    if api_key := cache.get(cache_key):
        return api_key
    device = device_class(hostname, username, password, vsys=vsys, timeout=5)
    device.generate_xapi()
    cache.set(cache_key, device.api_key, timeout=7 * 86400)
    return device.api_key


def _get_panorama():
    api_key = get_api_key(hostname=settings.PANORAMA, device_class=Panorama)
    return Panorama(settings.PANORAMA, api_key=api_key)


def _get_domain(hostname):
    if not hostname.endswith('ebay.com'):
        hostname += settings.HOSTNAME_SUFFIX['PALO_ALTO']
    return hostname


def _get_firewall(hostname, vsys=None):
    api_key = get_api_key(hostname=hostname, vsys=vsys)
    return Firewall(hostname, vsys=vsys, api_key=api_key)


def get_addr_obj_value(addr_obj_name):
    redis = get_redis_connection()
    value = redis.hget(ADDR_OBJ_CACHE_KEY, addr_obj_name)
    if hasattr(value, 'decode'):
        value = value.decode()
    if value is None:
        panorama = _get_panorama()
        addr_object = AddressObject(addr_obj_name)
        addr_object.parent = panorama
        addr_object.refresh()
        value = addr_object.value
        redis.hset(ADDR_OBJ_CACHE_KEY, addr_obj_name, value)
    return value


def fetch_addr_objs():
    panorama = _get_panorama()
    # fetch from shared address object
    addr_objects = AddressObject.refreshall(panorama, add=False)
    addr_obj_mapping = {obj.name: obj.value for obj in addr_objects if
                        obj.value is not None}
    # fetch from device group address object
    dgs = DeviceGroup.refreshall(panorama, add=False, name_only=True)
    for device_group in dgs:
        addr_objs = AddressObject.refreshall(device_group, add=False)
        for obj in addr_objs:
            addr_obj_mapping[obj.name] = obj.value
    return addr_obj_mapping


def fetch_configuration(hostname) -> (Union[None, str], Union[None, str]):
    """return error, result. One of them must be None.
    """
    try:
        api_key = get_api_key(hostname=hostname)
    except (PanConnectionTimeout, PanURLError) as e:
        return f'{e.args}', None
    params = {
        "type": "export",
        "category": "configuration",
        "key": api_key
    }
    domain = _get_domain(hostname)
    resp = requests.get(url=f"https://{domain}/api/", params=params,
                        verify=False)
    if resp.ok:
        return None, resp.text
    else:
        return f'status code: {resp.status_code}; text:{resp.text}', None


def fetch_all_devices():
    panorama = _get_panorama()
    resp = panorama.op('show devices all')
    xml_str = xml.etree.ElementTree.tostring(resp)
    devices = xmltodict.parse(xml_str)['response']['result']['devices'][
        'entry']
    hostname_mapping = {}
    serial_mapping = {}
    for device in devices:
        hostname = device['hostname']
        serial = device['serial']
        data = {
            'hostname': hostname,
            'serial': serial,
        }
        if 'ha' in device:
            data['ha_state'] = device['ha']['state']
            data['ha_peer_serial'] = device['ha']['peer']['serial']
        hostname_mapping[hostname] = data
        serial_mapping[serial] = data
    return hostname_mapping, serial_mapping


def fetch_applications():
    panorama = _get_panorama()
    root = panorama.xapi.get('/config/predefined/application')
    lasttag = ApplicationObject().XPATH.rsplit("/", 1)[-1]
    obj = root.find("result/" + lasttag)
    objs = ApplicationObject().refreshall_from_xml(obj)
    ret = {}
    for obj in objs:
        if obj.default_port is None:
            continue
        ret[obj.name] = _parse_default_port(obj.default_port)
    return ret


def _parse_default_port(default_port):
    """default_port is something like:
    ['tcp/dynamic', 'udp/dynamic', 'tcp/7887,7987', 'icmp/dynamic',
    'icmp6/dynamic', 'udp/33434-33534', 'tcp/80,60000-60010']
    """
    protocol_ports_mapping = {}
    dynamic_port = ('dynamic', 'any')
    pattern = r'^(\d+)-(\d+)$'
    for option in default_port:
        protocol, ports = option.split('/')
        port_list = protocol_ports_mapping.setdefault(protocol, [])
        for port in ports.split(','):
            port = port.strip()
            if port in dynamic_port:
                port_list.append(-1)
                continue
            range_port = re.match(pattern, port)
            if not range_port:
                port_list.append(int(port))
                continue
            start = int(range_port.group(1))
            end = int(range_port.group(2))
            if end - start > 10:
                port_list.append(-1)
                continue
            for i in range(start, end + 1):
                port_list.append(i)
    return protocol_ports_mapping


def get_passive_fw_hostname(hostname):
    raw_hostname = hostname
    hostname = hostname.split('.', 1)[0]
    suffix = hostname.split('.', 1)[1:]
    if suffix:
        suffix = suffix[0]
    redis = get_redis_connection()
    data = redis.hget(FW_HOSTNAME_DATA_CACHE_KEY, hostname)
    if not data:
        return raw_hostname
    data = json.loads(data)
    if 'ha_state' not in data:
        return raw_hostname
    if data['ha_state'] == HA_PASSIVE:
        return raw_hostname
    peer_data = redis.hget(FW_SERIAL_DATA_CACHE_KEY, data['ha_peer_serial'])
    if not peer_data:
        return raw_hostname
    peer_data = json.loads(peer_data)
    if peer_data.get('ha_state') == HA_PASSIVE:
        logger.info(
            f'got passive firewall: {hostname} -> {peer_data["hostname"]}')
        if suffix:
            return '.'.join([peer_data['hostname'], suffix])
        return peer_data['hostname']
    return raw_hostname
