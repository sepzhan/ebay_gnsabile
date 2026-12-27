import logging

from celery import shared_task
from circuit_maintenance.utils import (
    get_existing_ospf_cost_value_a,
    get_existing_ospf_cost_value_z,
    get_interface_local_ip_value,
    get_ebgp_group_and_policy_and_asn_value,
    get_sub_interface_value_for_trunk,
)

logger = logging.getLogger(__name__)


@shared_task
def get_existing_ospf_cost_value(pair_device_info):
    result_a = get_existing_ospf_cost_value_a(pair_device_info)
    result_z = get_existing_ospf_cost_value_z(pair_device_info)

    pair_a = result_a.pop("pair_device_info")
    pair_z = result_z.pop("pair_device_info")
    pair_a.update(pair_z)

    result_a["pair_device_info"] = pair_a
    result_a.update(result_z)

    ospf_cost_a = pair_a.get("ospf_cost_a")
    ospf_cost_z = pair_a.get("ospf_cost_z")
    ospf_local_ip_a = pair_a.get("interface_ip_a")
    ospf_local_ip_z = pair_a.get("interface_ip_z")

    if ospf_cost_a and ospf_cost_z and ospf_local_ip_a and ospf_local_ip_z:
        return {
            "status": "ok",
            "detail": f"Get ospf cost value and ospf interface ip value successful: "
                      f"({pair_a['device_name_a']}, {pair_a['interface_name_a']}) "
                      f"and ({pair_a['device_name_z']}, {pair_a['interface_name_z']})",
            "pair_device_info": pair_a,
        }

    result_a.update({"status": "not ok"})

    return result_a


@shared_task
def get_interface_local_ip(login_device_info):
    result = get_interface_local_ip_value(login_device_info)

    return result


@shared_task
def get_ebgp_group_and_policy_and_asn(login_device_info):
    result = get_ebgp_group_and_policy_and_asn_value(login_device_info)

    return result


@shared_task
def get_sub_interface_for_trunk(pair_device_info):
    device_name_a = pair_device_info.get("device_name_a", None)
    interface_name_a = pair_device_info.get("interface_name_a", None)
    device_os_type_a = pair_device_info.get("device_os_type_a", None)
    device_name_z = pair_device_info.get("device_name_z", None)
    interface_name_z = pair_device_info.get("interface_name_z", None)
    device_os_type_z = pair_device_info.get("device_os_type_z", None)

    if device_name_a:
        result = get_sub_interface_value_for_trunk(
            pair_device_info, device_name_a, interface_name_a, device_os_type_a
        )
    else:
        result = get_sub_interface_value_for_trunk(
            pair_device_info, device_name_z, interface_name_z, device_os_type_z
        )

    return result
