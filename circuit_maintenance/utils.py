import logging
import socket
import re
from copy import deepcopy

from netmiko import ConnectHandler
from netmiko.ssh_exception import (
    NetmikoAuthenticationException,
    NetmikoTimeoutException,
)
from django.conf import settings
from ttp import ttp

from circuit_maintenance.templates import (
    juniper_ebgp_group_template,
    juniper_lcl_ip_and_vrrp_priority_template,
    juniper_route_map_template,
    sub_interface_template,
    xe_bgp_asn_and_ebgp_group_and_route_policy_template,
    xe_hsrp_group_and_hsrp_priority_template,
    xe_lan_port_and_hsrp_port_template,
    xe_lan_port_and_hsrp_group_and_hsrp_priority_template,
    xr_bgp_asn_template,
    xr_ebgp_group_and_route_policy_template1,
    xr_ebgp_group_and_route_policy_template2,
    xr_hsrp_group_and_hsrp_priority_template,
    xr_lan_port_template,
)
from utils.cmd_strings.network_device_cmd import (
    CISCO_IOS_XR_BGP_ASN,
    CISCO_IOS_XR_BR_HSRP_GROUP_AND_HSRP_PRIORITY,
    CISCO_IOS_XR_BR_LAN_PORT,
    CISCO_IOS_XR_EBGP_GROUP_AND_ROUTE_POLICY,
    CISCO_IOS_XR_LOCAL_IP,
    CISCO_IOS_XR_SUB_INTERFACE,
    CISCO_ROUTER_BR_HSRP_GROUP_AND_HSRP_PRIORITY,
    CISCO_ROUTER_BR_LAN_PORT,
    CISCO_ROUTER_EBGP_GROUP_AND_BGP_ASN_AND_ROUTE_POLICY,
    CISCO_ROUTER_LOCAL_IP,
    JUNIPER_ROUTER_BR_LAN_PORT,
    JUNIPER_ROUTER_BR_LCL_IP_AND_VRRP_PRIORITY,
    JUNIPER_ROUTER_BR_ROUTE_MAP_OUT_AND_IN,
    JUNIPER_ROUTER_EBGP_GROUP,
    JUNIPER_ROUTER_LOCAL_IP,
    JUNIPER_ROUTER_SUB_INTERFACE,
    JUNIPER_ROUTER_SUB_INTERFACE_SPECIAL,
    MINI_HUB_OSPF_COST,
    SPOKEN_OSPF_COST,
    TYC1_BR01_AND_YYZ3_BR01_HSRP_PORT,
)

logger = logging.getLogger(__name__)

MINI_HUB = "Mini-HUB"
SPOKEN = "Spoke"
BR = "BR"
CISCO_ROUTER_OS = "IOS-XE"
CISCO_IOS_XR_OS = "IOS-XR"
JUNIPER_ROUTER_OS = "Junos"

DEVICE_TYPES_MAPPING = {
    CISCO_ROUTER_OS: "cisco_xe",
    CISCO_IOS_XR_OS: "cisco_xr",
    JUNIPER_ROUTER_OS: "juniper_junos",
}
TYC1_BR01 = "tyc1-br01"
TYC1_BR02 = "tyc1-br02"
YYZ3_BR01 = "yyz3-br01"
YYZ3_BR02 = "yyz3-br02"
SPECIAL_DEVICES = (TYC1_BR01, TYC1_BR02, YYZ3_BR01, YYZ3_BR02)
AMS0_WR03 = "ams0-wr03"

dev_conn = None


def parse_ospf_cost_output(ospf_cost_output):
    match = re.search(r"Cost:\s*(\d+)", ospf_cost_output)
    ospf_cost_value = str()
    if match:
        ospf_cost_value = match.group(1)
    return ospf_cost_value


def fetch_ospf_cost(dev_conn, device_name, interface_name, device_type):
    if device_type == MINI_HUB:
        ospf_cost_output = dev_conn.send_command(MINI_HUB_OSPF_COST.format(interface_name))
    elif device_type == SPOKEN:
        ospf_cost_output = dev_conn.send_command(SPOKEN_OSPF_COST.format(interface_name))
    else:
        errors = f"Device: {device_name} has an incorrect type: {device_type}"
        logger.error(errors)
        raise TypeError(errors)

    ospf_cost = parse_ospf_cost_output(ospf_cost_output)
    return ospf_cost


def fetch_ospf_local_ip(dev_conn, device_name, interface_name, device_os_type):
    if device_os_type == JUNIPER_ROUTER_OS:
        ospf_local_ip_output = dev_conn.send_command(JUNIPER_ROUTER_LOCAL_IP.format(interface_name))
    elif device_os_type == CISCO_ROUTER_OS:
        ospf_local_ip_output = dev_conn.send_command(CISCO_ROUTER_LOCAL_IP.format(interface_name))
    elif device_os_type == CISCO_IOS_XR_OS:
        ospf_local_ip_output = dev_conn.send_command(CISCO_IOS_XR_LOCAL_IP.format(interface_name))
    else:
        errors = f"Device: {device_name} has an incorrect type: {device_os_type}"
        logger.error(errors)
        raise TypeError(errors)

    ospf_local_ip = parse_local_ip_output(ospf_local_ip_output)
    return ospf_local_ip


def get_existing_ospf_cost_value_generic(pair_device_info, device_key_prefix):
    device_name = pair_device_info[f"device_name_{device_key_prefix}"]
    interface_name = pair_device_info[f"interface_name_{device_key_prefix}"]
    device_type = pair_device_info[f"device_type_{device_key_prefix}"]
    device_os_type = pair_device_info[f"device_os_type_{device_key_prefix}"]

    device_info = {
        "device_type": DEVICE_TYPES_MAPPING[device_os_type],
        "ip": socket.gethostbyname(device_name),
        "username": settings.CONFIG_ACCOUNTS["user"],
        "password": settings.CONFIG_ACCOUNTS["pw"],
        "keepalive": 60,
    }

    try:
        with ConnectHandler(**device_info) as dev_conn:
            ospf_cost = fetch_ospf_cost(
                dev_conn, device_name, interface_name, device_type
            )
            ospf_local_ip = fetch_ospf_local_ip(
                dev_conn, device_name, interface_name, device_os_type
            )

            include_cost_and_ip_info = {
                f"ospf_cost_{device_key_prefix}": ospf_cost,
                f"interface_ip_{device_key_prefix}": ospf_local_ip,
            }
            include_cost_and_ip_info.update(pair_device_info)

        return {
            f"status_{device_key_prefix}": "ok",
            f"detail_{device_key_prefix}": f"Get ospf cost value successful: ({device_name}, {interface_name})",
            "pair_device_info": include_cost_and_ip_info,
        }
    except (NetmikoTimeoutException, NetmikoAuthenticationException) as exc:
        dev_conn.disconnect()
        error_type = "SSH session timed" if isinstance(exc, NetmikoTimeoutException) else "Authentication failed"
        return {
            f"status_{device_key_prefix}": "ssh failed",
            f"detail_{device_key_prefix}": f"{error_type} trying to connect: ({device_name}, {interface_name}), error: {exc}",
            "pair_device_info": pair_device_info,
        }
    except Exception as exc:
        dev_conn.disconnect()
        logger.error(f"Exception type: {type(exc)}, error: {exc}")

        import traceback

        logger.error(traceback.format_exc())
        return {
            f"status_{device_key_prefix}": "status code is not 0",
            f"detail_{device_key_prefix}": f"Unexpected errors: ({device_name}, {interface_name}), error: {type(exc)}, {exc}",
            "pair_device_info": pair_device_info,
        }


def get_existing_ospf_cost_value_a(pair_device_info, device_key_prefix="a"):
    return get_existing_ospf_cost_value_generic(pair_device_info, device_key_prefix)


def get_existing_ospf_cost_value_z(pair_device_info, device_key_prefix="z"):
    return get_existing_ospf_cost_value_generic(pair_device_info, device_key_prefix)


def parse_local_ip_output(local_ip_output):
    ip_mask_regex = r'\b((?:\d{1,3}\.){3}\d{1,3})(/\d{1,2})?\b'

    lines = local_ip_output.splitlines()
    for line in lines:
        match = re.search(ip_mask_regex, line)
        if match:
            ip = match.group(1)
            mask = match.group(2) if match.group(2) else ""
            return ip + mask

    return None


def fetch_local_ip(dev_conn, device_name, interface_name, device_type, device_os_type):
    if device_os_type == CISCO_ROUTER_OS:
        local_ip_output = dev_conn.send_command(CISCO_ROUTER_LOCAL_IP.format(interface_name))
    elif device_os_type == CISCO_IOS_XR_OS:
        local_ip_output = dev_conn.send_command(CISCO_IOS_XR_LOCAL_IP.format(interface_name))
    elif device_os_type == JUNIPER_ROUTER_OS:
        local_ip_output = dev_conn.send_command(JUNIPER_ROUTER_LOCAL_IP.format(interface_name))
    else:
        errors = f"Device: {device_name} has an incorrect type: {device_type}"
        logger.error(errors)
        raise TypeError(errors)

    local_ip = parse_local_ip_output(local_ip_output)
    if not local_ip:
        errors = f"Device: {device_name} no matches found interface: {interface_name}"
        logger.error(errors)
        raise Exception(errors)
    return local_ip


def get_interface_local_ip_value(login_device_info):
    device_name = login_device_info["login_device_name"]
    interface_name = login_device_info["login_interface_name"]
    device_type = login_device_info["login_device_type"]
    device_os_type = login_device_info["login_device_os_type"]

    device_info = {
        "device_type": DEVICE_TYPES_MAPPING[device_os_type],
        "ip": socket.gethostbyname(device_name),
        "username": settings.CONFIG_ACCOUNTS["user"],
        "password": settings.CONFIG_ACCOUNTS["pw"],
        "keepalive": 60,
    }

    try:
        with ConnectHandler(**device_info) as dev_conn:
            local_ip = fetch_local_ip(
                dev_conn, device_name, interface_name, device_type, device_os_type
            )
            include_local_ip_info = {f"login_interface_local_ip": local_ip}
            include_local_ip_info.update(login_device_info)

        return {
            "status": "ok",
            "detail": f"Get interface local ip value successful: ({device_name}, {interface_name})",
            "login_device_info": include_local_ip_info,
        }
    except (NetmikoTimeoutException, NetmikoAuthenticationException) as exc:
        dev_conn.disconnect()
        error_type = "SSH session timed" if isinstance(exc, NetmikoTimeoutException) else "Authentication failed"
        return {
            "status": "ssh failed",
            "detail": f"{error_type} trying to connect: ({device_name}, {interface_name}), error: {exc}",
            "login_device_info": login_device_info,
        }
    except Exception as exc:
        dev_conn.disconnect()
        logger.error(f"Exception type: {type(exc)}, error: {exc}")

        import traceback

        logger.error(traceback.format_exc())
        return {
            "status": "status code is not 0",
            "detail": f"Unexpected errors: ({device_name}, {interface_name}), error: {type(exc)}, {exc}",
            "login_device_info": login_device_info,
        }


def fetch_special_device_hsrp_port(dev_conn):
    hsrp_port_output = dev_conn.send_command(TYC1_BR01_AND_YYZ3_BR01_HSRP_PORT)
    parser = ttp(data=hsrp_port_output, template=xe_lan_port_and_hsrp_port_template)
    parser.parse()
    results = parser.result()
    hsrp_port = results[0][0]["output"]["interface"]
    return hsrp_port


def fetch_bgp_asn_for_ios_xr(dev_conn):
    bgp_asn_output = dev_conn.send_command(CISCO_IOS_XR_BGP_ASN)
    parser = ttp(data=bgp_asn_output, template=xr_bgp_asn_template)
    parser.parse()
    results = parser.result()
    bgp_asn = results[0][0]["output"]["bgp_asn"]
    return bgp_asn


def fetch_ebgp_group_and_route_policy_for_ios_xr(dev_conn, device_name, bgp_asn, neighbor_ip):
    ebgp_group_and_route_policy_output = dev_conn.send_command(
        CISCO_IOS_XR_EBGP_GROUP_AND_ROUTE_POLICY.format(bgp_asn, neighbor_ip)
    )
    if "wr" in device_name:
        parser = ttp(data=ebgp_group_and_route_policy_output, template=xr_ebgp_group_and_route_policy_template1)
        parser.parse()
        results = parser.result()
        ebgp_group = results[0][0]["output"]["neighbor_group"]
        route_policy = results[0][0]["output"]["route_policy"]
        return ebgp_group, route_policy
    elif "br" in device_name:
        parser = ttp(data=ebgp_group_and_route_policy_output, template=xr_ebgp_group_and_route_policy_template2)
        parser.parse()
        results = parser.result()
        route_policy_in = results[0][0]["output"]["route_policy_in"]
        route_policy_out = results[0][0]["output"]["route_policy_out"]
        return "", ", ".join([route_policy_in, route_policy_out])
    else:
        errors = f"Wrong device: {device_name}"
        logger.error(errors)
        raise Exception(errors)


def fetch_lan_port_for_ios_xr(dev_conn):
    lan_port_output = dev_conn.send_command(CISCO_IOS_XR_BR_LAN_PORT)
    parser = ttp(data=lan_port_output, template=xr_lan_port_template)
    parser.parse()
    results = parser.result()
    lan_port = results[0][0]["output"]["interface"]
    return lan_port


def fetch_hsrp_group_and_hsrp_priority_for_ios_xr(dev_conn):
    hsrp_group_and_hsrp_priority_output = dev_conn.send_command(CISCO_IOS_XR_BR_HSRP_GROUP_AND_HSRP_PRIORITY)
    parser = ttp(data=hsrp_group_and_hsrp_priority_output, template=xr_hsrp_group_and_hsrp_priority_template)
    parser.parse()
    results = parser.result()
    hsrp_group, hsrp_priority = results[0][0]["output"]["hsrp_group"], results[0][0]["output"]["hsrp_priority"]
    return hsrp_group, hsrp_priority


def fetch_bgp_asn_and_ebgp_group_and_route_policy_for_ios_xe(dev_conn, neighbor_ip):
    bgp_asn_and_ebgp_group_and_route_policy_output = dev_conn.send_command(
        CISCO_ROUTER_EBGP_GROUP_AND_BGP_ASN_AND_ROUTE_POLICY
    )
    parser = ttp(
        data=bgp_asn_and_ebgp_group_and_route_policy_output,
        template=xe_bgp_asn_and_ebgp_group_and_route_policy_template
    )
    parser.parse()
    results = parser.result()
    bgp_asn = results[0][0]["output"]["bgp_asn"]
    _ip = results[0][0]["output"]["neighbor_ip"]
    is_router_bgp = "yes" if _ip == neighbor_ip else "no"
    ebgp_group = ""
    route_map_in = results[0][0]["output"].get("route_map_in")
    route_map_out = results[0][0]["output"]["route_map_out"]
    route_policy = route_map_out if not route_map_in else ", ".join([route_map_out, route_map_in])
    return bgp_asn, is_router_bgp, ebgp_group, route_policy


def fetch_lan_port_and_hsrp_group_and_hsrp_priority_for_ios_xe(dev_conn):
    lan_port_and_hsrp_group_and_hsrp_priority_output = dev_conn.send_command(CISCO_ROUTER_BR_LAN_PORT)
    parser = ttp(
        data=lan_port_and_hsrp_group_and_hsrp_priority_output,
        template=xe_lan_port_and_hsrp_group_and_hsrp_priority_template
    )
    parser.parse()
    results = parser.result()
    lan_port = results[0][0]["output"]["interface"]
    hsrp_group = results[0][0]["output"]["hsrp_group"]
    hsrp_priority = results[0][0]["output"]["hsrp_priority"]
    return lan_port, hsrp_group, hsrp_priority


def fetch_ebgp_group_for_juniper(dev_conn, neighbor_ip):
    ebgp_group_output = dev_conn.send_command(JUNIPER_ROUTER_EBGP_GROUP.format(neighbor_ip))
    parser = ttp(data=ebgp_group_output, template=juniper_ebgp_group_template)
    parser.parse()
    results = parser.result()
    ebgp_group = results[0][0]["output"]["ebgp_group"]
    return ebgp_group


def fetch_lan_port_for_juniper(dev_conn):
    lan_port_output = dev_conn.send_command(JUNIPER_ROUTER_BR_LAN_PORT)
    pattern = r"^(\S+)\s+"
    interfaces = re.findall(pattern, lan_port_output, re.MULTILINE)
    lan_port_list = interfaces[1].split(".")
    lan_port = lan_port_list[0]
    return lan_port


def fetch_lcl_ip_and_vrrp_priority_for_juniper(dev_conn, lan_port):
    lcl_ip_and_vrrp_priority_output = dev_conn.send_command(JUNIPER_ROUTER_BR_LCL_IP_AND_VRRP_PRIORITY.format(lan_port))
    parser = ttp(data=lcl_ip_and_vrrp_priority_output, template=juniper_lcl_ip_and_vrrp_priority_template)
    parser.parse()
    results = parser.result()
    if results == [[]] or results == [[{}]]:
        lcl_ip, vrrp_priority = "", "100"
        return lcl_ip, vrrp_priority
    lcl_ip, vrrp_priority = results[0][0]["output"]["lcl_ip"], results[0][0]["output"]["priority"]
    return lcl_ip, vrrp_priority


def fetch_route_map_for_juniper(dev_conn, neighbor_ip):
    route_map_output = dev_conn.send_command(JUNIPER_ROUTER_BR_ROUTE_MAP_OUT_AND_IN.format(neighbor_ip))
    parser = ttp(data=route_map_output, template=juniper_route_map_template)
    parser.parse()
    results = parser.result()
    route_map_out, route_map_in = results[0][0]["output"]["route_map_out"], results[0][0]["output"]["route_map_in"]
    return route_map_out, route_map_in


def get_ebgp_group_and_policy_and_asn_value(login_device_info):
    device_name = login_device_info["login_device_name"]
    interface_name = login_device_info["login_interface_name"]
    device_type = login_device_info["login_device_type"]
    device_os_type = login_device_info["login_device_os_type"]
    neighbor_ip = login_device_info["login_interface_neighbor_ip"]

    device_info = {
        "device_type": DEVICE_TYPES_MAPPING[device_os_type],
        "ip": socket.gethostbyname(device_name),
        "username": settings.CONFIG_ACCOUNTS["user"],
        "password": settings.CONFIG_ACCOUNTS["pw"],
    }

    special_devices_methods = {
        TYC1_BR01: _get_hsrp_port_for_special_device,
        TYC1_BR02: _bypass_for_special_device,
        YYZ3_BR01: _get_hsrp_port_for_special_device,
        YYZ3_BR02: _bypass_for_special_device,
    }
    method_of_executed_command = {
        CISCO_IOS_XR_OS: _get_all_infos_for_ios_xr,
        CISCO_ROUTER_OS: _get_all_infos_for_ios_xe,
        JUNIPER_ROUTER_OS: _get_all_infos_for_juniper,
    }

    try:
        with ConnectHandler(**device_info) as dev_conn:
            if device_name in SPECIAL_DEVICES:
                final_infos = special_devices_methods[device_name](
                    dev_conn=dev_conn, login_device_info=login_device_info
                )
            else:
                final_infos = method_of_executed_command[device_os_type](
                    dev_conn=dev_conn,
                    login_device_info=login_device_info,
                    device_name=device_name,
                    device_type=device_type,
                    neighbor_ip=neighbor_ip,
                )

        return {
            "status": "ok",
            "detail": f"Get ebgp group and policy and asn value successful: ({device_name}, {interface_name})",
            "login_device_info": final_infos,
        }
    except (NetmikoTimeoutException, NetmikoAuthenticationException) as exc:
        dev_conn.disconnect()
        error_type = "SSH session timed" if isinstance(exc, NetmikoTimeoutException) else "Authentication failed"
        return {
            "status": "ssh failed",
            "detail": f"{error_type} trying to connect: ({device_name}, {interface_name}), error: {exc}",
            "login_device_info": login_device_info,
        }
    except Exception as exc:
        dev_conn.disconnect()
        logger.error(f"Exception type: {type(exc)}, error: {exc}")

        import traceback

        logger.error(traceback.format_exc())
        return {
            "status": "status code is not 0",
            "detail": f"Unexpected errors: ({device_name}, {interface_name}), error: {type(exc)}, {exc}",
            "login_device_info": login_device_info,
        }


def _get_hsrp_port_for_special_device(dev_conn, login_device_info):
    hsrp_port = fetch_special_device_hsrp_port(dev_conn)
    include_hsrp_port_info = {"hsrp_port": hsrp_port}
    include_hsrp_port_info.update(login_device_info)
    return include_hsrp_port_info


def _bypass_for_special_device(login_device_info, *args, **kwargs):
    return login_device_info


def _get_all_infos_for_ios_xr(dev_conn, login_device_info, device_name, device_type, neighbor_ip, *args, **kwargs):
    bgp_asn = fetch_bgp_asn_for_ios_xr(dev_conn)
    ebgp_group, route_policy = fetch_ebgp_group_and_route_policy_for_ios_xr(
        dev_conn, device_name, bgp_asn, neighbor_ip
    )
    include_all_infos = {
        "bgp_asn": bgp_asn,
        "ebgp_group": ebgp_group,
        "route_policy": route_policy,
    }
    include_all_infos.update(login_device_info)
    if device_type == BR:
        lan_port = fetch_lan_port_for_ios_xr(dev_conn)
        hsrp_group, hsrp_priority = fetch_hsrp_group_and_hsrp_priority_for_ios_xr(dev_conn)
        include_all_infos.update({
            "lan_port": lan_port,
            "hsrp_group": hsrp_group,
            "hsrp_priority": hsrp_priority,
        })
    return include_all_infos


def _get_all_infos_for_ios_xe(dev_conn, login_device_info, device_name, device_type, neighbor_ip, *args, **kwargs):
    bgp_asn, is_router_bgp, ebgp_group, route_policy = fetch_bgp_asn_and_ebgp_group_and_route_policy_for_ios_xe(
        dev_conn, neighbor_ip
    )
    include_all_infos = {
        "bgp_asn": bgp_asn,
        "is_router_bgp": is_router_bgp,
        "ebgp_group": ebgp_group,
        "route_policy": route_policy,
    }
    include_all_infos.update(login_device_info)
    if device_type == BR and device_name not in SPECIAL_DEVICES:
        lan_port, hsrp_group, hsrp_priority = fetch_lan_port_and_hsrp_group_and_hsrp_priority_for_ios_xe(dev_conn)
        include_all_infos.update({
            "lan_port": lan_port,
            "hsrp_group": hsrp_group,
            "hsrp_priority": hsrp_priority,
        })
    return include_all_infos


def _get_all_infos_for_juniper(dev_conn, login_device_info, device_type, neighbor_ip, *args, **kwargs):
    ebgp_group = fetch_ebgp_group_for_juniper(dev_conn, neighbor_ip)
    include_all_infos = {"ebgp_group": ebgp_group}
    include_all_infos.update(login_device_info)
    if device_type == BR:
        lan_port = fetch_lan_port_for_juniper(dev_conn)
        lcl_ip, vrrp_priority = fetch_lcl_ip_and_vrrp_priority_for_juniper(dev_conn, lan_port)
        route_map_out, route_map_in = fetch_route_map_for_juniper(dev_conn, neighbor_ip)
        include_all_infos.update({
            "lan_port": lan_port,
            "lcl_ip": lcl_ip,
            "vrrp_priority": vrrp_priority,
            "route_map_out": route_map_out,
            "route_map_in": route_map_in,
        })
    return include_all_infos


def _get_sub_interface_for_ios_xr(dev_conn, pair_device_info, device_name, interface_name):
    cisco_xr_sub_interface_output = dev_conn.send_command(
        CISCO_IOS_XR_SUB_INTERFACE.format(interface_name, interface_name)
    )

    pair_device_info_list = _paser_sub_interface_output(
        cisco_xr_sub_interface_output, pair_device_info, device_name
    )

    return pair_device_info_list


def _get_sub_interface_for_juniper(dev_conn, pair_device_info, device_name, interface_name):
    juniper_sub_interface_output = dev_conn.send_command(
        JUNIPER_ROUTER_SUB_INTERFACE.format(interface_name, interface_name)
    )
    if device_name == AMS0_WR03:
        juniper_sub_interface_output = dev_conn.send_command(
            JUNIPER_ROUTER_SUB_INTERFACE_SPECIAL.format(interface_name)
        )

    pair_device_info_list = _paser_sub_interface_output(
        juniper_sub_interface_output, pair_device_info, device_name
    )

    return pair_device_info_list


def _paser_sub_interface_output(output, pair_device_info, device_name):
    final_infos = []
    parser = ttp(data=output, template=sub_interface_template)
    parser.parse()
    results = parser.result()
    for item in results[0][0]["output"]:
        interface_name = item["interface_name"]
        description = item["description"]
        if len(interface_name.split(".")) == 1: continue

        _peer_device_name, _peer_interface_name, _ = description.split(":")
        peer_device_name = "-".join(_peer_device_name.split("-")[1:])
        peer_interface_name = match.group(0) if (match := re.search(r'([a-zA-Z].*\d)', _peer_interface_name)) else None

        _pair_device_info = deepcopy(pair_device_info)
        if _pair_device_info["device_name_a"] == device_name:
            _pair_device_info["interface_name_a"] = interface_name
            _pair_device_info["device_name_z"] = peer_device_name
            _pair_device_info["interface_name_z"] = peer_interface_name
        else:
            _pair_device_info["interface_name_z"] = interface_name
            _pair_device_info["device_name_a"] = peer_device_name
            _pair_device_info["interface_name_a"] = peer_interface_name

        final_infos.append(_pair_device_info)

    return final_infos


def get_sub_interface_value_for_trunk(pair_device_info, device_name, interface_name, device_os_type):
    device_info = {
        "device_type": DEVICE_TYPES_MAPPING[device_os_type],
        "ip": socket.gethostbyname(device_name),
        "username": settings.CONFIG_ACCOUNTS["user"],
        "password": settings.CONFIG_ACCOUNTS["pw"],
    }

    method_of_executed_command = {
        CISCO_IOS_XR_OS: _get_sub_interface_for_ios_xr,
        JUNIPER_ROUTER_OS: _get_sub_interface_for_juniper,
    }

    try:
        with ConnectHandler(**device_info) as dev_conn:
            final_infos = method_of_executed_command[device_os_type](
                dev_conn=dev_conn,
                pair_device_info=pair_device_info,
                device_name=device_name,
                interface_name=interface_name,
            )

        return {
            "status": "ok",
            "detail": f"Get sub interface value successful: ({device_name}, {interface_name})",
            "pair_device_info_list": final_infos,
        }
    except (NetmikoTimeoutException, NetmikoAuthenticationException) as exc:
        dev_conn.disconnect()
        error_type = "SSH session timed" if isinstance(exc, NetmikoTimeoutException) else "Authentication failed"

        return {
            "status": "ssh failed",
            "detail": f"{error_type} trying to connect: ({device_name}, {interface_name}), error: {exc}",
            "pair_device_info_list": [pair_device_info],
        }
    except Exception as exc:
        dev_conn.disconnect()
        logger.error(f"Exception type: {type(exc)}, error: {exc}")

        import traceback

        logger.error(traceback.format_exc())

        return {
            "status": "status code is not 0",
            "detail": f"Unexpected errors: ({device_name}, {interface_name}), error: {type(exc)}, {exc}",
            "pair_device_info_list": [pair_device_info],
        }
