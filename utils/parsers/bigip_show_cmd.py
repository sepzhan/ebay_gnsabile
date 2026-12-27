import re

from simple.utils.structures import BigipSysLicense

show_sys_license_pattern = {
    "registration_key": r"Registration key\s+(.+)",
    "licensed_on": r"Licensed On\s+(.+)",
    "check_date": r"Check Date\s+(.+)",
    "platform_id": r"Platform ID\s+(.+)",
    "serial_number": r"Serial Number\s+(.+)"
}


def parse_show_sys_license(ansible_output) -> BigipSysLicense:
    """

    :param ansible_output: example
        Sys::License
        Licensed Version         10.2.4
        Registration key         TGQMW-BHVVU-WBIKF-LZDSF-NWNUNKJ
        Licensed On              2012/09/19
        Service Check Date       2018/08/06
        Platform ID              C106
        Appliance Serial Number  f5-exjt-hzqm

        Active Modules...
    """
    ret = BigipSysLicense()
    for k, pattern in show_sys_license_pattern.items():
        if result := re.search(pattern, ansible_output):
            ret[k] = result.group(1)
    return ret
