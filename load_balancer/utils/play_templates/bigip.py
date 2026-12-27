# coding:utf-8
__author__ = 'cwang14'

from django.conf import settings


def _get_provider(hostname):
    return {
        'server': hostname,
        'validate_certs': False,
        'user': settings.F5_SERVICE_ACCOUNTS['user'],
        'password': settings.F5_SERVICE_ACCOUNTS['pw'],
    }


def _get_play_source(tasks, no_log=False):
    return dict(
        name="Ansible Play",
        hosts='all',
        connection='local',
        collections=['f5networks.f5_modules'],
        gather_facts='no',
        tasks=tasks,
        no_log=no_log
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


def get_tmsh_single_cmd_play(hostname, cmd):
    t1 = _get_cmd_task(hostname, cmd)
    return _get_play_source([t1])


def _get_import_cert_play(source, name, cert_content):
    """reference
    https://clouddocs.f5.com/products/orchestration/ansible/devel/modules/bigip_command_module.html#bigip-command-module
    """
    args = {
        'name': name,
        'state': 'present',
        'provider': _get_provider(source),
        'content': cert_content
    }
    return {
        "action": {
            "module": 'bigip_ssl_certificate',
            "args": args,
        },
    }


def _get_import_key_play(source, name, key_content):
    """reference
    https://clouddocs.f5.com/products/orchestration/ansible/devel/modules/bigip_command_module.html#bigip-command-module
    """
    args = {
        'name': name,
        'state': 'present',
        'provider': _get_provider(source),
        'content': key_content
    }
    return {
        "action": {
            "module": 'bigip_ssl_key',
            "args": args,
        },
    }


def get_import_cert_play(source, name, cert_content):
    t1 = _get_import_cert_play(source, name, cert_content)
    return _get_play_source([t1])


def get_import_key_play(source, name, key_content):
    t1 = _get_import_key_play(source, name, key_content)
    return _get_play_source([t1], no_log=True)
