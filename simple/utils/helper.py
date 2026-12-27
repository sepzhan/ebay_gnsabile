import ipaddress
import re

from .panapi import get_addr_obj_value

ip_range_pattern = r"^(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})-(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})$"


def update_nat_result(nat_result):
    for key in ('destination_translated_address',
                'source_translation_translated_addresses'):
        if nat_result[key] is None:
            continue
        if isinstance(nat_result[key], list):
            addr = nat_result[key][0]
        else:
            addr = nat_result[key]
        try:
            ipaddress.IPv4Address(addr)
        except ipaddress.AddressValueError:
            # convert failed, translated address is address object
            # try to read address object from firewall
            addr = get_addr_obj_value(addr)
            if addr is None:
                continue
            try:
                network = ipaddress.IPv4Network(addr)
            except ipaddress.AddressValueError:
                # if got an ip range like 1.1.1.1-1.1.1.10, use 1.1.1.1
                if r := re.match(ip_range_pattern, addr):
                    addr = r.groups()[0]
            else:
                # if got an network like 1.1.1.0/24, use 1.1.1.1
                if network.num_addresses == 1:
                    addr = str(network[0])
                elif network.num_addresses > 1:
                    addr = str(network[1])
            nat_result[key] = addr
