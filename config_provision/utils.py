import logging
import re

from utils.cmd_strings.network_device_cmd import (
    JUNIPER_SHOW_INTERFACES_DESCRIPTIONS,
    JUNIPER_SHOW_INTERFACES_TERSE,
    SHOW_INTERFACE_DESCRIPTION,
    SHOW_INTERFACE_STATUS,
    SHOW_INTERFACE_TRUNK_AND_VOICE_VLAN,
    SHOW_INTERFACE_TRUNK_ARISTA,
    SHOW_INTERFACE_TRUNK_NEXUS,
    SHOW_RUN_SPANNING_TREE,
)
from utils.const import (
    CISCO_IOS_SWITCH,
    CISCO_CATALYST_SWITCH,
    CISCO_NEXUS_SWITCH,
    ARISTA_SWITCH,
    CISCO_ROUTER,
    CISCO_IOS_XR,
    JUNIPER_ROUTER,
)

logger = logging.getLogger(__name__)


class ParserTypeError(Exception):
    pass


def report_rollback_config_cisco_switch(dev_conn, device_name, device_type, device_model, interface_name_list):
    try:
        # parser show interfaces status output
        status_output = dev_conn.send_command(SHOW_INTERFACE_STATUS)
        status_extracted_data = parse_status_by_switch_type(
            device_name, device_type, device_model, status_output
        )

        # parser trunking and voice vlan output, check spt mode
        trunking_and_voice_vlan_output = dev_conn.send_command(SHOW_INTERFACE_TRUNK_AND_VOICE_VLAN)
        with_trunking_and_voice_vlan_list = parse_trunking_or_voice_vlan_by_switch_type(
            dev_conn, device_type, interface_name_list, status_extracted_data, trunking_and_voice_vlan_output
        )

        # parser show interfaces description output
        desc_output = dev_conn.send_command(SHOW_INTERFACE_DESCRIPTION)
        interface_description_map = parse_desc_by_device_type(device_name, device_type, device_model, desc_output)
    except Exception:
        raise ParserTypeError(f"The device {device_name} has an incorrect type {device_type}! Pls check and update.")

    matched_list_with_description = []
    for entry in with_trunking_and_voice_vlan_list:
        if entry["interface_name"] in interface_description_map:
            entry["description"] = interface_description_map[entry["interface_name"]]
        matched_list_with_description.append(entry)

    return matched_list_with_description


def report_rollback_config_arista(dev_conn, device_name, device_type, device_model, interface_name_list):
    try:
        # parser show interfaces status output
        status_output = dev_conn.send_command(SHOW_INTERFACE_STATUS)
        status_extracted_data = parse_status_by_switch_type(
            device_name, device_type, device_model, status_output
        )

        # parser trunking output, check spt mode
        trunking_output = dev_conn.send_command(SHOW_INTERFACE_TRUNK_ARISTA)
        with_trunking_list = parse_trunking_or_voice_vlan_by_switch_type(
            dev_conn, device_type, interface_name_list, status_extracted_data, trunking_output
        )

        # parser show interfaces description output
        desc_output = dev_conn.send_command(SHOW_INTERFACE_DESCRIPTION)
        interface_description_map = parse_desc_by_device_type(device_name, device_type, device_model, desc_output)
    except Exception:
        raise ParserTypeError(f"The device {device_name} has an incorrect type {device_type}! Pls check and update.")

    matched_list_with_description = []
    for entry in with_trunking_list:
        if entry["interface_name"] in interface_description_map:
            entry["description"] = interface_description_map[entry["interface_name"]]
            matched_list_with_description.append(entry)

    return matched_list_with_description


def report_rollback_config_cisco_nexus(dev_conn, device_name, device_type, device_model, interface_name_list):
    try:
        # parser show interfaces status output
        status_output = dev_conn.send_command(SHOW_INTERFACE_STATUS)
        status_extracted_data = parse_status_by_switch_type(
            device_name, device_type, device_model, status_output
        )

        # parser trunking output, check spt mode
        trunking_output = dev_conn.send_command(SHOW_INTERFACE_TRUNK_NEXUS)
        with_trunking_list = parse_trunking_or_voice_vlan_by_switch_type(
            dev_conn, device_type, interface_name_list, status_extracted_data, trunking_output
        )

        # parser show interfaces description output
        desc_output = dev_conn.send_command(SHOW_INTERFACE_DESCRIPTION)
        interface_description_map = parse_desc_by_device_type(device_name, device_type, device_model, desc_output)
    except Exception:
        raise ParserTypeError(f"The device {device_name} has an incorrect type {device_type}! Pls check and update.")

    matched_list_with_description = []
    for entry in with_trunking_list:
        if entry["interface_name"] in interface_description_map:
            entry["description"] = interface_description_map[entry["interface_name"]]
            matched_list_with_description.append(entry)

    return matched_list_with_description


def report_rollback_config_cisco_router_xe(dev_conn, device_name, device_type, device_model, *args, **kwargs):
    try:
        # parser show interfaces description output
        desc_output = dev_conn.send_command(SHOW_INTERFACE_DESCRIPTION)
        desc_extracted_data = parse_desc_by_device_type(device_name, device_type, device_model, desc_output)
    except Exception:
        raise ParserTypeError(f"The device {device_name} has an incorrect type {device_type}! Pls check and update.")

    return desc_extracted_data


def report_rollback_config_cisco_router_xr(dev_conn, device_name, device_type, device_model, *args, **kwargs):
    try:
        # parser show interfaces description output
        desc_output = dev_conn.send_command(SHOW_INTERFACE_DESCRIPTION)
        desc_extracted_data = parse_desc_by_device_type(device_name, device_type, device_model, desc_output)
    except Exception:
        raise ParserTypeError(f"The device {device_name} has an incorrect type {device_type}! Pls check and update.")

    return desc_extracted_data


def report_rollback_config_juniper_router(dev_conn, device_name, device_type, device_model, *args, **kwargs):
    pattern = re.compile(r"(\S+)\s+(\S+)\s+\S+")
    try:
        desc_output = dev_conn.send_command(JUNIPER_SHOW_INTERFACES_DESCRIPTIONS)
        terse_output = dev_conn.send_command(JUNIPER_SHOW_INTERFACES_TERSE)
        desc_extracted_data = parse_desc_by_device_type(device_name, device_type, device_model, desc_output)

        interface_and_admin = []
        for line in terse_output[1:]:
            match = pattern.match(line)
            if match:
                interface_name = get_full_interface_name(match.group(1))
                admin_status = match.group(2)
                interface_and_admin.append((interface_name, admin_status))

        existed_interface_names = [entry["interface_name"] for entry in desc_extracted_data]
        for interface_name, admin_status in interface_and_admin:
            if interface_name not in existed_interface_names:
                new_item = {
                    "device_name": device_name,
                    "device_type": device_type,
                    "device_model": device_model,
                    "interface_name": interface_name,
                    "admin_status": admin_status,
                    "vlan_id": "-",
                    "mode": "-",
                    "description": ""
                }
                desc_extracted_data.append(new_item)
    except Exception:
        raise ParserTypeError(f"The device {device_name} has an incorrect type {device_type}! Pls check and update.")

    return desc_extracted_data


def analyze_config_output(output, device_name, device_type):
    error_patterns = {
        "cisco_xe": re.compile(r"%?\s*Invalid|Incomplete"),
        "cisco_xr": re.compile(r"%?\s*Invalid|Incomplete"),
        "arista_eos": re.compile(r"%?\s*Invalid|Incomplete"),
        "cisco_nxos": re.compile(r"%?\s*Invalid|Incomplete"),
        "juniper_junos": re.compile(r"(syntax)?\s*error|unknown command|missing argument"),
    }
    error_pattern = error_patterns.get(device_type)
    if not error_pattern:
        logger.error(f"{device_name} has a wrong type: {device_type} is not defined")
        return "error"

    for line in output.splitlines():
        match = error_pattern.search(line)
        if match:
            logger.error(f"{device_name}: {device_type}, some configration has error, pls check. output:\n{output}")
            return line
    logger.info(f"{device_name}: {device_type}, push config succeeded. output:\n{output}")


def simplified_output(content):
    lines = content.splitlines()
    result = []
    for line in lines:
        if not (line.startswith("[#") and line.endswith("%")):
            result.append(line)
    return "\n".join(result)


def trunking_and_voice_vlan_cisco_ios_and_catalyst_switch(trunking_or_voice_vlan_output):
    name_pattern = re.compile(r"Name: (\S+)")
    mode_pattern = re.compile(r"Administrative Mode: (\S+ \S+|\S+)")
    voice_vlan_pattern = re.compile(r"Voice VLAN: (\d+)")

    trunking_and_voice_vlan_info_map = {}
    blocks = trunking_or_voice_vlan_output.strip().split("Name: ")[1:]
    for block in blocks:
        name_match = name_pattern.search("Name: " + block)
        mode_match = mode_pattern.search(block)
        voice_vlan_match = voice_vlan_pattern.search(block)

        interface_name = get_full_interface_name(name_match.group(1)) if name_match else None
        mode = mode_match.group(1) if mode_match else None
        voice_vlan = voice_vlan_match.group(1) if voice_vlan_match else None

        trunking_and_voice_vlan_info_map[interface_name] = (
            mode if mode == "trunk" else "access", voice_vlan
        )

    return trunking_and_voice_vlan_info_map


def trunking_arista_and_cisco_nexus_switch(trunking_or_voice_vlan_output):
    pattern = re.compile(r"Name: (\S+)\s+Operational Mode: (\S+ \S+|\S+)")
    matches = pattern.findall(trunking_or_voice_vlan_output)
    trunking_info_map = {}

    for name, operational_mode in matches:
        interface_name = get_full_interface_name(name)
        mode = operational_mode if operational_mode == "trunk" else "access"
        trunking_info_map[interface_name] = mode

    return trunking_info_map


def parse_trunking_or_voice_vlan_by_switch_type(
        dev_conn, device_type, interface_name_list, status_extracted_data, trunking_or_voice_vlan_output
):
    method_of_parse_trunking_or_voice_vlan = {
        CISCO_IOS_SWITCH: parse_trunking_and_voice_vlan_for_cisco_ios_and_catalyst_switch,
        CISCO_CATALYST_SWITCH: parse_trunking_and_voice_vlan_for_cisco_ios_and_catalyst_switch,
        CISCO_NEXUS_SWITCH: parse_trunking_for_arista_and_cisco_nexus_switch,
        ARISTA_SWITCH: parse_trunking_for_arista_and_cisco_nexus_switch,
    }
    ret = method_of_parse_trunking_or_voice_vlan[device_type](
        dev_conn, interface_name_list, status_extracted_data, trunking_or_voice_vlan_output
    )
    return ret


def parse_trunking_and_voice_vlan_for_cisco_ios_and_catalyst_switch(
        dev_conn, interface_name_list, status_extracted_data, trunking_and_voice_vlan_output
):
    with_trunking_and_voice_vlan_list = []
    trunking_and_voice_vlan_info_map = trunking_and_voice_vlan_cisco_ios_and_catalyst_switch(
        trunking_and_voice_vlan_output
    )
    for item in status_extracted_data:
        _interface_name = item["interface_name"]
        _mode, _voice_vlan = trunking_and_voice_vlan_info_map.get(_interface_name, (None, None))

        if _mode:
            item["mode"] = _mode if item["mode"] != "no switchport" else "no switchport"
            item["voice_vlan"] = _voice_vlan

        if _interface_name in interface_name_list:
            item["mode"] = check_interface_spt_status(dev_conn, _interface_name, item["mode"])

        with_trunking_and_voice_vlan_list.append(item)
    return with_trunking_and_voice_vlan_list


def parse_trunking_for_arista_and_cisco_nexus_switch(dev_conn, interface_name_list, status_extracted_data, trunking_output):
    with_trunking_list = []
    trunking_info_map = trunking_arista_and_cisco_nexus_switch(trunking_output)
    for item in status_extracted_data:
        _interface_name = item["interface_name"]
        _mode = trunking_info_map.get(_interface_name, None)

        if _mode:
            item["mode"] = _mode if item["mode"] != "no switchport" else "no switchport"

        if _interface_name in interface_name_list:
            item["mode"] = check_interface_spt_status(dev_conn, _interface_name, item["mode"])

        with_trunking_list.append(item)
    return with_trunking_list


def parse_status_by_switch_type(device_name, device_type, device_model, status_output):
    method_of_parse_status = {
        CISCO_IOS_SWITCH: parse_status_for_arista_and_cisco_switch,
        CISCO_CATALYST_SWITCH: parse_status_for_arista_and_cisco_switch,
        CISCO_NEXUS_SWITCH: parse_status_for_nexus_switch,
        ARISTA_SWITCH: parse_status_for_arista_and_cisco_switch,
    }
    status_extracted_data = method_of_parse_status[device_type](
        device_name, device_type, device_model, status_output
    )
    return status_extracted_data


def parse_status_for_arista_and_cisco_switch(device_name, device_type, device_model, status_output):
    status_lines = status_output.strip().splitlines()
    status_extracted_data = list()
    for line in status_lines[1:]:
        columns = line.split()
        interface_name = get_full_interface_name(columns[0])
        if columns[1] in ("notconnect", "disabled", "connected"):
            status = columns[1]
            vlan = columns[2]
        else:
            status = columns[2]
            vlan = columns[3]
        admin_status = "down" if status == "disabled" else "up"

        if vlan.isdigit():
            vlan_id = str(vlan)
            switch_port_mode = "access"
        elif vlan == "trunk":
            vlan_id = "-"
            switch_port_mode = "trunk"
        else:
            vlan_id = "-"
            switch_port_mode = "no switchport"

        if device_type in (CISCO_IOS_SWITCH, CISCO_CATALYST_SWITCH):
            status_extracted_data.append({
                "device_name": device_name,
                "device_type": device_type,
                "device_model": device_model,
                "interface_name": interface_name,
                "admin_status": admin_status,
                "vlan_id": vlan_id,
                "mode": switch_port_mode,
                "voice_vlan": None
            })
        else:
            status_extracted_data.append({
                "device_name": device_name,
                "device_type": device_type,
                "device_model": device_model,
                "interface_name": interface_name,
                "admin_status": admin_status,
                "vlan_id": vlan_id,
                "mode": switch_port_mode,
                "voice_vlan": "-"
            })
    return status_extracted_data


def parse_status_for_nexus_switch(device_name, device_type, device_model, status_output):
    status_lines = status_output.strip().splitlines()
    status_extracted_data = list()
    for line in status_lines:
        # Skip lines that are separators or empty
        if not line.strip() or line.startswith("-") or line.startswith("Port") or line.startswith("Interface"):
            continue

        columns = line.split()
        interface_name = get_full_interface_name(columns[0])
        status = columns[2]
        vlan = columns[3]
        admin_status = "down" if status == "disabled" else "up"

        if vlan.isdigit():
            vlan_id = str(vlan)
            switch_port_mode = "access"
        elif vlan == "trunk":
            vlan_id = "-"
            switch_port_mode = "trunk"
        else:
            vlan_id = "-"
            switch_port_mode = "no switchport"

        status_extracted_data.append({
            "device_name": device_name,
            "device_type": device_type,
            "device_model": device_model,
            "interface_name": interface_name,
            "admin_status": admin_status,
            "vlan_id": vlan_id,
            "mode": switch_port_mode,
            "voice_vlan": "-"
        })
    return status_extracted_data


def parse_desc_by_device_type(device_name, device_type, device_model, desc_output):
    method_of_parse_desc = {
        CISCO_IOS_SWITCH: parse_desc_for_arista_and_cisco_switch,
        CISCO_CATALYST_SWITCH: parse_desc_for_arista_and_cisco_switch,
        CISCO_NEXUS_SWITCH: parse_desc_for_nexus_switch,
        ARISTA_SWITCH: parse_desc_for_arista_and_cisco_switch,
        CISCO_ROUTER: parse_desc_for_cisco_router_xe,
        CISCO_IOS_XR: parse_desc_for_cisco_router_xr,
        JUNIPER_ROUTER: parse_desc_for_juniper_router,
    }
    ret = method_of_parse_desc[device_type](
        device_name=device_name, device_type=device_type, device_model=device_model, desc_output=desc_output
    )
    return ret


def parse_desc_for_arista_and_cisco_switch(desc_output, **kwargs):
    desc_lines = desc_output.strip().splitlines()
    interface_description_map = dict()
    for line in desc_lines[1:]:
        columns = line.split()
        interface_name = get_full_interface_name(columns[0])
        description = columns[-1] if len(columns) > 4 or (len(columns) == 4 and columns[1] != "admin") else ""
        interface_description_map.update({interface_name: description})
    return interface_description_map


def parse_desc_for_nexus_switch(desc_output, **kwargs):
    desc_lines = desc_output.strip().splitlines()
    interface_description_map = dict()
    for line in desc_lines:
        # Skip lines that are separators or empty
        if not line.strip() or line.startswith("-") or line.startswith("Interface") or line.startswith("Port"):
            continue

        columns = line.split()
        interface = get_full_interface_name(columns[0])
        description = "" if columns[-1] == "--" else columns[-1].strip()
        interface_description_map.update({interface: description})
    return interface_description_map


def parse_desc_for_cisco_router_xe(device_name, device_type, device_model, desc_output):
    desc_lines = desc_output.strip().splitlines()
    desc_extracted_data = list()
    for line in desc_lines[1:]:
        columns = line.split()
        interface_name = get_full_interface_name(columns[0])
        status = columns[1]
        admin_status = "down" if status == "admin" else "up"
        description = columns[-1] if len(columns) > 4 or (len(columns) == 4 and columns[1] != "admin") else ""
        desc_extracted_data.append({
            "device_name": device_name,
            "device_type": device_type,
            "device_model": device_model,
            "interface_name": interface_name,
            "admin_status": admin_status,
            "vlan_id": "-",
            "mode": "-",
            "description": description,
            "voice_vlan": "-"
        })
    return desc_extracted_data


def parse_desc_for_cisco_router_xr(device_name, device_type, device_model, desc_output):
    desc_lines = desc_output.strip().splitlines()
    desc_extracted_data = list()
    for line in desc_lines[4:]:
        columns = line.split()
        interface_name = get_full_interface_name(columns[0])
        status = columns[1]
        admin_status = "down" if status == "admin-down" else "up"
        description = columns[-1] if len(columns) == 4 else ""
        desc_extracted_data.append({
            "device_name": device_name,
            "device_type": device_type,
            "device_model": device_model,
            "interface_name": interface_name,
            "admin_status": admin_status,
            "vlan_id": "-",
            "mode": "-",
            "description": description,
            "voice_vlan": "-"
        })
    return desc_extracted_data


def parse_desc_for_juniper_router(device_name, device_type, device_model, desc_output):
    desc_lines = desc_output.strip().splitlines()
    desc_extracted_data = list()
    for line in desc_lines[1:]:
        if not line.strip() or line.startswith("{"):
            continue
        columns = line.split()
        interface_name = get_full_interface_name(columns[0])
        status = columns[1]
        admin_status = "down" if status == "down" else "up"
        description = columns[-1]
        desc_extracted_data.append({
            "device_name": device_name,
            "device_type": device_type,
            "device_model": device_model,
            "interface_name": interface_name,
            "admin_status": admin_status,
            "vlan_id": "-",
            "mode": "-",
            "description": description,
            "voice_vlan": "-"
        })
    return desc_extracted_data


def check_interface_spt_status(dev_conn, interface_name, switch_port_mode):
    spt_output = dev_conn.send_command(SHOW_RUN_SPANNING_TREE.format(interface_name))

    modes = {
        "trunk": "trunk" if spt_output else "trunk_no_spt",
        "access": "access" if spt_output else "access_no_spt",
    }

    spt_mode = modes.get(switch_port_mode, switch_port_mode)
    return spt_mode


INTERFACE_PREFIX_MAP = {
    "Eth": "Ethernet",
    "Et": "Ethernet",
    "Fa": "FastEthernet",
    "Gi": "GigabitEthernet",
    "Te": "TenGigabitEthernet",
    "Lo": "Loopback",
    "Po": "Port-Channel",
    "Tu": "Tunnel",
    "Se": "Serial",
    "Vl": "Vlan",
    "ae": "ae",
    "ethernet": "Ethernet",
    "SE": "Service-Engine",
    "TenGigE": "TenGigabitEthernet",
    "ti": "tunnel-ip",
    "TwentyFiveGigE": "TwentyFiveGigabitEthernet",
}


def get_full_interface_name(interface_name: str) -> str:
    match = re.match(r"([a-zA-Z]+)(.*)", interface_name)
    if not match:
        return interface_name

    prefix, rest = match.groups()
    print(prefix, rest)

    full_prefix = INTERFACE_PREFIX_MAP.get(prefix, prefix)

    return f"{full_prefix}{rest}"
