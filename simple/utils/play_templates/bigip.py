from django.conf import settings

from utils.cmd_strings import bigip_cmd


def _get_provider(hostname):
    return {
        'server': hostname,
        'validate_certs': False,
        'user': settings.F5_SERVICE_ACCOUNTS['user'],
        'password': settings.F5_SERVICE_ACCOUNTS['pw'],
    }


def _get_play_source(tasks):
    return dict(
        name="Ansible Play",
        hosts='all',
        connection='local',
        collections=['f5networks.f5_modules'],
        gather_facts='no',
        tasks=tasks
    )


def _get_cmd_task(hostname, cmd):
    """reference
    https://clouddocs.f5.com/products/orchestration/ansible/devel/modules/bigip_command_module.html#bigip-command-module
    """
    provider = _get_provider(hostname)
    provider['transport'] = 'rest'
    args = {
        'provider': provider,
        'commands': cmd
    }
    return {
        "action": {
            "module": 'bigip_command',
            "args": args,
        },
    }


def _get_device_info_task(hostname):
    """reference
    https://clouddocs.f5.com/products/orchestration/ansible/devel/modules/bigip_device_info_module.html?highlight=gather_subset
    """
    provider = _get_provider(hostname)
    args = {
        'provider': provider,
        'gather_subset': 'devices'
    }
    return {
        "action": {
            "module": 'bigip_device_info',
            "args": args,
        },
    }


def get_base_info_play_source(hostname):
    t1 = _get_cmd_task(hostname, bigip_cmd.show_sys_license)
    t2 = _get_device_info_task(hostname)
    return _get_play_source([t1, t2])
