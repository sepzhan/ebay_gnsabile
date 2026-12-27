import logging
import re
import socket

from netmiko import ConnectHandler
from netmiko.ssh_exception import (
    NetmikoAuthenticationException,
    NetmikoTimeoutException,
)
from celery import shared_task
from django.conf import settings

from config_provision.utils import (
    analyze_config_output,
    report_rollback_config_arista,
    report_rollback_config_cisco_nexus,
    report_rollback_config_cisco_router_xe,
    report_rollback_config_cisco_router_xr,
    report_rollback_config_cisco_switch,
    report_rollback_config_juniper_router,
    simplified_output,
)
from utils.cmd_strings.network_device_cmd import SHOW_VLAN_BRIEF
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

DEVICE_TYPES_WITH_COMMIT = {
    "juniper_junos",
    "cisco_xr",
}
DEVICE_TYPES_WITH_SAVE = {
    "arista_eos",
    "cisco_nxos",
    "cisco_xe",
}

SAVED_CONFIG_FAILED = "saved config failed"

ROUTER_TUPLE = (CISCO_ROUTER, CISCO_IOS_XR, JUNIPER_ROUTER)

DEVICE_TYPES_MAPPING = {
    CISCO_IOS_SWITCH: "cisco_xe",
    CISCO_CATALYST_SWITCH: "cisco_xe",
    CISCO_NEXUS_SWITCH: "cisco_nxos",
    ARISTA_SWITCH: "arista_eos",
    CISCO_ROUTER: "cisco_xe",
    CISCO_IOS_XR: "cisco_xr",
    JUNIPER_ROUTER: "juniper_junos",
}


@shared_task(soft_time_limit=300, time_limit=300)
def get_device_vlan_list(device_name, device_type, device_model):
    if device_type in ROUTER_TUPLE:
        return {
            "status": "ok",
            "detail": f"{device_type} doesn't support vlan",
            "device_name": device_name,
            "device_type": device_type,
            "device_model": device_model,
            "vlan_list": []
        }
    device_info = {
        "device_type": DEVICE_TYPES_MAPPING[device_type],
        "ip": socket.gethostbyname(device_name),
        "username": settings.CONFIG_ACCOUNTS["user"],
        "password": settings.CONFIG_ACCOUNTS["pw"],
    }

    try:
        with ConnectHandler(**device_info) as dev_conn:
            vlan_output = dev_conn.send_command(SHOW_VLAN_BRIEF)
            if "vlan" not in vlan_output.lower():
                return {
                    "status": "status code is not 0",
                    "detail": f"'{SHOW_VLAN_BRIEF}' output:\n{vlan_output}",
                    "device_name": device_name,
                    "device_type": device_type,
                    "device_model": device_model,
                    "vlan_list": []
                }
            vlan_ids = re.findall(r'^(\d+)\s+', vlan_output, re.MULTILINE)
            vlan_list = [str(vlan_id) for vlan_id in vlan_ids]
            return {
                "status": "ok",
                "detail": f"Trigger vlan info successful: {device_name}",
                "device_name": device_name,
                "device_type": device_type,
                "device_model": device_model,
                "vlan_list": vlan_list
            }
    except (NetmikoTimeoutException, NetmikoAuthenticationException) as exc:
        if isinstance(exc, NetmikoTimeoutException):
            error_detail = f"SSH session timed trying to connect to the device: {device_name}, error: {exc}"
        else:
            error_detail = f"Authentication failed for device: {device_name}, error: {exc}"
        return {
            "status": "ssh failed",
            "detail": error_detail,
            "device_name": device_name,
            "device_type": device_type,
            "device_model": device_model,
            "vlan_list": []
        }
    except Exception as exc:
        return {
            "status": "status code is not 0",
            "detail": f"'{SHOW_VLAN_BRIEF}' output:\n{vlan_output}, \nerror:\n{exc}",
            "device_name": device_name,
            "device_type": device_type,
            "device_model": device_model,
            "vlan_list": []
        }


@shared_task(soft_time_limit=300, time_limit=300)
def get_device_rollback_config_list(device_name, device_type, device_model, interface_name_list):
    device_info = {
        "device_type": DEVICE_TYPES_MAPPING[device_type],
        "ip": socket.gethostbyname(device_name),
        "username": settings.CONFIG_ACCOUNTS["user"],
        "password": settings.CONFIG_ACCOUNTS["pw"],
    }
    try:
        with ConnectHandler(**device_info) as dev_conn:
            rollback_config_list = final_interface_info_of_executed_command(
                dev_conn, device_name, device_type, device_model, interface_name_list
            )
            if not rollback_config_list:
                return {
                    "status": "status code is not 0",
                    "detail": f"there is no info",
                    "device_name": device_name,
                    "device_type": device_type,
                    "device_model": device_model,
                    "rollback_config_list": rollback_config_list
                }
            return {
                "status": "ok",
                "detail": f"Trigger interfaces info successful: {device_name}",
                "device_name": device_name,
                "device_type": device_type,
                "device_model": device_model,
                "rollback_config_list": rollback_config_list
            }
    except (NetmikoTimeoutException, NetmikoAuthenticationException) as exc:
        if isinstance(exc, NetmikoTimeoutException):
            error_detail = f"SSH session timed trying to connect to the device: {device_name}, error: {exc}"
        else:
            error_detail = f"Authentication failed for device: {device_name}, error: {exc}"
        return {
            "status": "ssh failed",
            "detail": error_detail,
            "device_name": device_name,
            "device_type": device_type,
            "device_model": device_model,
            "rollback_config_list": []
        }
    except Exception as exc:
        logger.error(f"error error error!!! {exc}")
        return {
            "status": "status code is not 0",
            "detail": exc,
            "device_name": device_name,
            "device_type": device_type,
            "device_model": device_model,
            "rollback_config_list": []
        }


@shared_task(soft_time_limit=300, time_limit=300)
def push_config_and_get_interface_info(device_name, device_type, device_model, interface_name_list, config_list):
    device_info = {
        "device_type": DEVICE_TYPES_MAPPING[device_type],
        "ip": socket.gethostbyname(device_name),
        "username": settings.CONFIG_ACCOUNTS["user"],
        "password": settings.CONFIG_ACCOUNTS["pw"],
    }
    try:
        with ConnectHandler(**device_info) as dev_conn:
            config_output = dev_conn.send_config_set(config_list)
            if device_info["device_type"] in DEVICE_TYPES_WITH_COMMIT:
                config_output += dev_conn.commit()
            elif device_info["device_type"] in DEVICE_TYPES_WITH_SAVE:
                config_output += dev_conn.save_config(confirm=True)
            else:
                config_output += SAVED_CONFIG_FAILED
            config_output += dev_conn.exit_config_mode()
            output = simplified_output(config_output)

            if SAVED_CONFIG_FAILED in output:
                return {
                    "device_name": device_name,
                    "device_type": device_type,
                    "device_model": device_model,
                    "push": {
                        "status": "status code is not 0",
                        "detail": f"Port provision failed: {device_name}, config not be saved: {config_list},"
                                  f"config output:\n{output}",
                    },
                    "verify": {
                        "status": "status code is not 0",
                        "detail": "configration not be saved, non-need verify",
                        "verify_info_list": []
                    }
                }

            verify_interface_info = final_interface_info_of_executed_command(
                dev_conn, device_name, device_type, device_model, interface_name_list
            )

            errors = analyze_config_output(output, device_name, DEVICE_TYPES_MAPPING[device_type])
            if errors:
                return {
                    "device_name": device_name,
                    "device_type": device_type,
                    "device_model": device_model,
                    "push": {
                        "status": "status code is not 0",
                        "detail": f"Port provision failed: {device_name}, check config list: {config_list}, "
                                  f"config output:\n{output}",
                    },
                    "verify": {
                        "status": "status code is not 0",
                        "detail": "some configration has error, non-need verify",
                        "verify_info_list": []
                    }
                }
            if not verify_interface_info:
                return {
                    "device_name": device_name,
                    "device_type": device_type,
                    "device_model": device_model,
                    "push": {
                        "status": "ok",
                        "detail": f"Port provision successful! Pushed config {config_list} to device {device_name}",
                    },
                    "verify": {
                        "status": "status code is not 0",
                        "detail": "get verify interface info failed, need check.",
                        "verify_info_list": verify_interface_info
                    }
                }

            return {
                "device_name": device_name,
                "device_type": device_type,
                "device_model": device_model,
                "push": {
                    "status": "ok",
                    "detail": f"Trigger vlan info successful! Pushed config {config_list} to device {device_name}",
                },
                "verify": {
                    "status": "ok",
                    "detail": f"Get verify interface info successful",
                    "verify_info_list": verify_interface_info
                }
            }
    except (NetmikoTimeoutException, NetmikoAuthenticationException) as exc:
        if isinstance(exc, NetmikoTimeoutException):
            error_detail = f"SSH session timed trying to connect to the device: {device_name}, error: {exc}"
        else:
            error_detail = f"Authentication failed for device: {device_name}, error: {exc}"
        return {
            "device_name": device_name,
            "device_type": device_type,
            "device_model": device_model,
            "push": {
                "status": "ssh failed",
                "detail": error_detail,
            },
            "verify": {
                "status": "ssh failed",
                "detail": error_detail,
                "verify_info_list": []
            }
        }
    except Exception as exc:
        logger.error(f"error error error!!! {exc}")
        return {
            "device_name": device_name,
            "device_type": device_type,
            "device_model": device_model,
            "push": {
                "status": "ssh ok",
                "detail": f"Trigger vlan info successful! Pushed config {config_list} to device {device_name}",
            },
            "verify": {
                "status": "status code is not 0",
                "detail": exc,
                "verify_info_list": []
            }
        }


def final_interface_info_of_executed_command(dev_conn, device_name, device_type, device_model, interface_name_list):
    method_of_executed_command = {
        CISCO_IOS_SWITCH: report_rollback_config_cisco_switch,
        CISCO_CATALYST_SWITCH: report_rollback_config_cisco_switch,
        ARISTA_SWITCH: report_rollback_config_arista,
        CISCO_NEXUS_SWITCH: report_rollback_config_cisco_nexus,
        CISCO_ROUTER: report_rollback_config_cisco_router_xe,
        CISCO_IOS_XR: report_rollback_config_cisco_router_xr,
        JUNIPER_ROUTER: report_rollback_config_juniper_router,
    }
    interface_info_list = method_of_executed_command[device_type](
        dev_conn, device_name, device_type, device_model, interface_name_list
    )
    return interface_info_list
