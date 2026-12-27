# coding:utf-8
__author__ = 'cwang14'

import logging

from paramiko.client import SSHClient, AutoAddPolicy
from celery import shared_task
from django.conf import settings

from utils.decorator import soft_time_limit_exceeded_handler
from utils.parsers.bigip_client_ssl_cmd import parse_infos_for_activation_cert, format_key_name
from utils.single_play import run_play
from load_balancer.utils.play_templates import bigip

logger = logging.getLogger(__name__)


@shared_task(soft_time_limit=300, time_limit=300)
@soft_time_limit_exceeded_handler(ret={
    'executed_commands': [],
    'result': None,
    'error': 'SoftTimeLimitExceeded'
})
def execute_tmsh_cmd(source, cmd):
    ret = {
        'executed_commands': [],
        'result': None,
        'error': None
    }
    if not source.endswith('ebay.com') and source not in settings.LB_SERVERS_WITHOUT_ILO:
        source += settings.HOSTNAME_SUFFIX['BIGIP']

    play_source = bigip.get_tmsh_single_cmd_play(source, cmd)
    run_results = run_play(sources=source, play_source=play_source)

    for i, result in enumerate(run_results):
        if not result.successful:
            # raise AnsibleTaskFailure(result.result)
            ret["error"] = result.result
            return ret
        ret['executed_commands'] = result.result['executed_commands']
        ret['result'] = result.result['stdout_lines']
        return ret


@shared_task(soft_time_limit=300, time_limit=300)
@soft_time_limit_exceeded_handler(ret={
    'executed_commands': [],
    'result': None,
    'error': 'SoftTimeLimitExceeded'
})
def retrieve_serial_number__trigger(source, cmd):
    ret = {
        'executed_commands': [],
        'result': None,
        'error': None
    }
    if not source.endswith('ebay.com') and source not in settings.LB_SERVERS_WITHOUT_ILO:
        source += settings.HOSTNAME_SUFFIX['BIGIP']

    play_source = bigip.get_tmsh_single_cmd_play(source, cmd)
    print(source)
    run_results = run_play(sources=source, play_source=play_source)

    for i, result in enumerate(run_results):
        if not result.successful:
            ret["error"] = result.result
            return ret

        ret['executed_commands'] = result.result['executed_commands']
        if "was not found" in result.result['stdout'][0]:
            ret['error'] = (f'cert not exist, command: '
                            f'{result.result["executed_commands"]}')
            return ret
        serial_number = result.result['stdout_lines'][0][1].replace('serial-number',
                                                                    '').strip()
        ret['result'] = {'serial_number': serial_number}
        return ret


@shared_task(soft_time_limit=300, time_limit=300)
@soft_time_limit_exceeded_handler(ret={
    'executed_commands': [],
    'result': None,
    'error': 'SoftTimeLimitExceeded'
})
def retrieve_cert_info__trigger(source, cmd):
    ret = {
        'executed_commands': [],
        'result': None,
        'error': None
    }
    if not source.endswith('ebay.com') and source not in settings.LB_SERVERS_WITHOUT_ILO:
        source += settings.HOSTNAME_SUFFIX['BIGIP']

    play_source = bigip.get_tmsh_single_cmd_play(source, cmd)
    run_results = run_play(sources=source, play_source=play_source)

    for i, result in enumerate(run_results):
        if not result.successful:
            ret["error"] = result.result
            return ret

        ret['executed_commands'] = result.result['executed_commands']
        if not result.result['stdout']:
            ret['error'] = f'cert not exist'
            return ret

        for raw_lines in result.result['stdout_lines']:
            cert_info = {}
            for raw_line in raw_lines:
                field = raw_line.strip().split(" ")[0]
                if field in ('country', 'city', 'common-name', 'email-address',
                             'organization', 'ou', 'state', 'subject-alternative-name', 'issuer'):
                    format_attar = field.replace('-', '_')
                    if format_attar in cert_info:
                        continue
                    cert_info[format_attar] = raw_line.replace(field, '').strip()
            ret['result'] = {'cert_info': cert_info}
            return ret


@shared_task(soft_time_limit=300, time_limit=300)
@soft_time_limit_exceeded_handler(ret={
    'executed_commands': [],
    'result': None,
    'error': 'SoftTimeLimitExceeded'
})
def check_if_cert_in_use__trigger(source, cmd, cert_name, partition):
    ret = {
        'executed_commands': [],
        'result': None,
        'error': None
    }
    if not source.endswith('ebay.com') and source not in settings.LB_SERVERS_WITHOUT_ILO:
        source += settings.HOSTNAME_SUFFIX['BIGIP']

    if "Common" == partition:
        grep_cert = f"cert {cert_name}"
    else:
        grep_cert = f"cert /{partition}/{cert_name}"

    play_source = bigip.get_tmsh_single_cmd_play(source, cmd)
    run_results = run_play(sources=source, play_source=play_source)

    for i, result in enumerate(run_results):
        if not result.successful:
            ret["error"] = result.result
            return ret

        ret['executed_commands'] = result.result['executed_commands']
        if result.result['stdout'] and grep_cert in result.result['stdout'][0]:
            ret['result'] = {'in_use': True}
            return ret
        ret['result'] = {'in_use': False}
        return ret


@shared_task(soft_time_limit=300, time_limit=300)
@soft_time_limit_exceeded_handler(ret={
    'executed_commands': [],
    'result': None,
    'error': 'SoftTimeLimitExceeded'
})
def check_if_cert_in_active(source, cmd, cert_name):
    ret = {
        'executed_commands': [],
        'result': None,
        'error': None
    }
    if not source.endswith('ebay.com') and source not in settings.LB_SERVERS_WITHOUT_ILO:
        source += settings.HOSTNAME_SUFFIX['BIGIP']

    play_source = bigip.get_tmsh_single_cmd_play(source, cmd)
    run_results = run_play(sources=source, play_source=play_source)

    for i, result in enumerate(run_results):
        if not result.successful:
            ret["error"] = result.result
            return ret

        ret['executed_commands'] = result.result['executed_commands']
        if result.result['stdout'] and cert_name in result.result['stdout']:
            ret['result'] = {'in_use': True}
            return ret
        ret['result'] = {'in_use': False}
        return ret


@shared_task(soft_time_limit=300, time_limit=300)
@soft_time_limit_exceeded_handler(ret={
    'executed_commands': [],
    'result': None,
    'error': 'SoftTimeLimitExceeded'
})
def generate_csr_and_pk__trigger(source, cmd):
    ret = {
        'executed_commands': [],
        'result': None,
        'error': None
    }
    if not source.endswith('ebay.com') and source not in settings.LB_SERVERS_WITHOUT_ILO:
        source += settings.HOSTNAME_SUFFIX['BIGIP']
    # cmd = '''tmsh create sys crypto key cwang14_test01.corp.ebay.com-2022 gen-csr
    # common-name "cwang14_test01.corp.ebay.com" country "US" subject-alternative-name
    # "DNS:cwang14_test01.corp.ebay.com, DNS:cwang14_test01-1.corp.ebay.com"'''
    play_source = bigip.get_tmsh_single_cmd_play(source, cmd)
    run_results = run_play(sources=source, play_source=play_source)

    for i, result in enumerate(run_results):
        if not result.successful:
            ret["error"] = result.result
            return ret
        ret['executed_commands'] = result.result['executed_commands']
        if result.result['stdout'] and 'error' in result.result['stdout'][0].lower():
            ret['error'] = result.result['stdout_lines'][0][0]
        else:
            csr_content = ''
            for raw_line in result.result['stdout_lines'][0]:
                if (not raw_line) or (
                        'To sign using a third party certificate use:' in raw_line):
                    continue
                csr_content += raw_line + '\n'
            ret['result'] = {'csr_content': csr_content}
    return ret


@shared_task(soft_time_limit=300, time_limit=300)
@soft_time_limit_exceeded_handler(ret={
    'executed_commands': [],
    'result': None,
    'error': 'SoftTimeLimitExceeded'
})
def get_serial_number(source, cmd):
    ret = {
        'executed_commands': [],
        'result': None,
        'error': None
    }
    if not source.endswith('ebay.com') and source not in settings.LB_SERVERS_WITHOUT_ILO:
        source += settings.HOSTNAME_SUFFIX['BIGIP']

    play_source = bigip.get_tmsh_single_cmd_play(source, cmd)
    run_results = run_play(sources=source, play_source=play_source)

    for i, result in enumerate(run_results):
        if not result.successful:
            ret["error"] = result.result
            return ret
        ret['executed_commands'] = result.result['executed_commands']
        if result.result['stdout']:
            serial_number = result.result['stdout_lines'][0][1].replace(
                'serial-number', '').strip()
            ret['result'] = {'serial_number': serial_number}
            return ret
    ret['result'] = {'serial_number': None}
    return ret


@shared_task(soft_time_limit=300, time_limit=300)
@soft_time_limit_exceeded_handler(ret={
    'executed_commands': [],
    'result': None,
    'error': 'SoftTimeLimitExceeded'
})
def save_config__trigger(source, cmd):
    ret = {
        'executed_commands': [],
        'result': None,
        'error': None
    }
    if not source.endswith('ebay.com') and source not in settings.LB_SERVERS_WITHOUT_ILO:
        source += settings.HOSTNAME_SUFFIX['BIGIP']

    play_source = bigip.get_tmsh_single_cmd_play(source, cmd)
    run_results = run_play(sources=source, play_source=play_source)

    for i, result in enumerate(run_results):
        if not result.successful:
            ret["error"] = result.result
            return ret
        ret['executed_commands'] = result.result['executed_commands']
        ret['result'] = {'success': True}
        return ret


@shared_task(soft_time_limit=300, time_limit=300)
@soft_time_limit_exceeded_handler(ret={
    'executed_commands': [],
    'result': None,
    'error': 'SoftTimeLimitExceeded'
})
def import_cert__trigger(source, name, cert_content):
    ret = {
        'executed_commands': [],
        'result': None,
        'error': None
    }
    if not source.endswith('ebay.com') and source not in settings.LB_SERVERS_WITHOUT_ILO:
        source += settings.HOSTNAME_SUFFIX['BIGIP']

    play_source = bigip.get_import_cert_play(source, name, cert_content)
    run_results = run_play(sources=source, play_source=play_source)

    for i, result in enumerate(run_results):
        if not result.successful:
            ret["error"] = result.result
            return ret
        ret['result'] = {'success': True}
        ret['result']['changed'] = result.result.get('changed')
        if result.result.get('source_path'):
            ret['result']['cert_path'] = result.result['source_path']
        return ret


# def run_cmd_by_ssh_and_get_stdout(server, cmd):
#     with SSHClient() as client:
#         client.load_system_host_keys()
#         client.set_missing_host_key_policy(AutoAddPolicy())
#         username = settings.F5_SERVICE_ACCOUNTS['user']
#         password = settings.F5_SERVICE_ACCOUNTS['pw']
#         client.connect(server, username=username, password=password, look_for_keys=False)
#         stdin, stdout, stderr = client.exec_command(cmd)
#         outlines = stdout.readlines()
#         return outlines
#
#
# def get_key_content_by_ssh(source, key_name):
#     cmd = f'bash -c "cat /config/filestore/files_d/Common_d/certificate_key_d/' \
#           f'{key_name}"'
#     logger.info(f'start to fetch private key: {key_name} from path: '
#                 f'{source}:/config/filestore/files_d/Common_d/certificate_key_d/, '
#                 f'cmd: {cmd}')
#     outlines = run_cmd_by_ssh_and_get_stdout(source, cmd)
#     key_content = ''.join(outlines)
#     return key_content
#
#
# def get_key_name(source, key_name):
#     cmd = f'bash -c "ls /config/filestore/files_d/Common_d/certificate_key_d/' \
#           f'| grep {key_name}"'
#     logger.info(f'start to fetch private key unique name: {key_name}, cmd: {cmd}')
#     try:
#         outlines = run_cmd_by_ssh_and_get_stdout(source, cmd)
#     except Exception:
#         outlines = run_cmd_by_ssh_and_get_stdout(source, cmd)
#     key_name = ''.join(outlines).strip()
#     return key_name


@shared_task(soft_time_limit=300, time_limit=300)
@soft_time_limit_exceeded_handler(ret={
    'executed_commands': [],
    'result': None,
    'error': 'SoftTimeLimitExceeded'
})
def import_private_key__trigger(source, key_name, dest_host):
    ret = {
        'executed_commands': [],
        'result': None,
        'error': None
    }
    if not source.endswith('ebay.com') and source not in settings.LB_SERVERS_WITHOUT_ILO:
        source += settings.HOSTNAME_SUFFIX['BIGIP']
    if not dest_host.endswith('ebay.com') and source not in settings.LB_SERVERS_WITHOUT_ILO:
        dest_host += settings.HOSTNAME_SUFFIX['BIGIP']
    try:
        key_name = format_key_name(key_name)
        key_name_in_src_host = get_key_name(source, key_name)
        if not key_name_in_src_host:
            ret['error'] = f'key name like "{key_name_in_src_host}" is not exist'
        key_content = get_key_content_by_ssh(source, key_name_in_src_host)
    except Exception:
        import traceback
        logger.error(f'get pk failed, details: {traceback.format_exc()}')
        ret["error"] = traceback.format_exc()
        return ret
    if not key_content:
        logger.error(f'private key not exist at '
                     f'{source}:'
                     f'/config/filestore/files_d/Common_d/certificate_key_d/'
                     f'{key_name_in_src_host}')
        ret['error'] = f'fetch private key from: {source} failed, key file not exist ' \
                       f'at /config/filestore/files_d/Common_d/certificate_key_d/' \
                       f'{key_name_in_src_host} '
        return ret
    logger.info(f'start to import {key_name} to device: {dest_host}')
    play_source = bigip.get_import_key_play(dest_host, key_name, key_content)
    run_results = run_play(sources=dest_host, play_source=play_source)
    for i, result in enumerate(run_results):
        if not result.successful:
            ret["error"] = result.result
            return ret
        ret['result'] = {'success': True}
        ret['result']['changed'] = result.result.get('changed')
        if result.result.get('key_source_path'):
            ret['result']['key_source_path'] = result.result['key_source_path']
        return ret


@shared_task(soft_time_limit=300, time_limit=300)
@soft_time_limit_exceeded_handler(ret={
    "executed_commands": [],
    "result": None,
    "error": "SoftTimeLimitExceeded"
})
def retrieve_infos_for_activation_cert__trigger(source, cert_name, new_cert_name, new_key_name, partition, cmd):
    ret = {
        "executed_commands": [],
        "result": None,
        "error": None
    }
    if not source.endswith("ebay.com") and source not in settings.LB_SERVERS_WITHOUT_ILO:
        source += settings.HOSTNAME_SUFFIX["BIGIP"]

    if "Common" == partition:
        grep_cert = f"cert {cert_name}"
    else:
        grep_cert = f"cert /{partition}/{cert_name}"

    play_source = bigip.get_tmsh_single_cmd_play(source, cmd)
    run_results = run_play(sources=source, play_source=play_source)

    for i, result in enumerate(run_results):
        if not result.successful:
            ret["error"] = result.result
            return ret

        ret["executed_commands"] = result.result["executed_commands"]
        if result.result["stdout"] and grep_cert in result.result["stdout"][0]:
            data = result.result["stdout"][0]
            infos_for_activation_cert_list = parse_infos_for_activation_cert(
                data, grep_cert, new_cert_name, new_key_name
            )
            ret["result"] = {"infos_for_activation_cert": infos_for_activation_cert_list}
            return ret


@shared_task(soft_time_limit=300, time_limit=300)
@soft_time_limit_exceeded_handler(ret={
    "executed_commands": [],
    "result": None,
    "error": "SoftTimeLimitExceeded"
})
def activation_cert__trigger(source, cmd):
    ret = {
        "executed_commands": [],
        "result": None,
        "error": None
    }
    if not source.endswith("ebay.com") and source not in settings.LB_SERVERS_WITHOUT_ILO:
        source += settings.HOSTNAME_SUFFIX["BIGIP"]

    play_source = bigip.get_tmsh_single_cmd_play(source, cmd)
    run_results = run_play(sources=source, play_source=play_source)

    logger.info(f"run_results: {run_results}")

    for i, result in enumerate(run_results):
        if not result.successful:
            ret["error"] = result.result
            return ret
        if not result.result["stdout"]:
            ret["result"] = {"success": True}
            return ret
        ret["result"] = {"success": False}
        return ret


"""
⬆old version, trigger ansible task with cURL
⬇new version, trigger ansible task with celery
"""


@shared_task(soft_time_limit=300, time_limit=300)
@soft_time_limit_exceeded_handler(ret={
    'executed_commands': [],
    'result': None,
    'error': 'SoftTimeLimitExceeded'
})
def retrieve_serial_number(source, cert_name, partition):
    ret = {
        'executed_commands': [],
        'result': None,
        'error': None
    }
    if not source.endswith('ebay.com') and source not in settings.LB_SERVERS_WITHOUT_ILO:
        source += settings.HOSTNAME_SUFFIX['BIGIP']

    cmd = f"tmsh list sys file ssl-cert /{partition}/{cert_name} serial-number"
    play_source = bigip.get_tmsh_single_cmd_play(source, cmd)
    print(source)
    run_results = run_play(sources=source, play_source=play_source)

    for i, result in enumerate(run_results):
        if not result.successful:
            ret["error"] = result.result
            return ret

        ret['executed_commands'] = result.result['executed_commands']
        if "was not found" in result.result['stdout'][0]:
            ret['error'] = (f'cert not exist, command: '
                            f'{result.result["executed_commands"]}')
            return ret
        serial_number = result.result['stdout_lines'][0][1].replace('serial-number',
                                                                    '').strip()
        ret['result'] = {'serial_number': serial_number}
        return ret


@shared_task(soft_time_limit=300, time_limit=300)
@soft_time_limit_exceeded_handler(ret={
    'executed_commands': [],
    'result': None,
    'error': 'SoftTimeLimitExceeded'
})
def retrieve_cert_info(source, cert_name, partition):
    ret = {
        'executed_commands': [],
        'result': None,
        'error': None
    }
    if not source.endswith('ebay.com') and source not in settings.LB_SERVERS_WITHOUT_ILO:
        source += settings.HOSTNAME_SUFFIX['BIGIP']

    cmd = f"tmsh list sys crypto cert /{partition}/{cert_name}"
    play_source = bigip.get_tmsh_single_cmd_play(source, cmd)
    run_results = run_play(sources=source, play_source=play_source)

    for i, result in enumerate(run_results):
        if not result.successful:
            ret["error"] = result.result
            return ret

        ret['executed_commands'] = result.result['executed_commands']
        if not result.result['stdout']:
            ret['error'] = f'cert not exist'
            return ret

        for raw_lines in result.result['stdout_lines']:
            cert_info = {}
            for raw_line in raw_lines:
                field = raw_line.strip().split(" ")[0]
                if field in ('country', 'city', 'common-name', 'email-address',
                             'organization', 'ou', 'state', 'subject-alternative-name', 'issuer'):
                    format_attar = field.replace('-', '_')
                    if format_attar in cert_info:
                        continue
                    cert_info[format_attar] = raw_line.replace(field, '').strip()
            ret['result'] = {'cert_info': cert_info}
            return ret


@shared_task(soft_time_limit=300, time_limit=300)
@soft_time_limit_exceeded_handler(ret={
    'executed_commands': [],
    'result': None,
    'error': 'SoftTimeLimitExceeded'
})
def check_if_cert_in_use(source, cert_name, partition):
    ret = {
        'executed_commands': [],
        'result': None,
        'error': None
    }
    if not source.endswith('ebay.com') and source not in settings.LB_SERVERS_WITHOUT_ILO:
        source += settings.HOSTNAME_SUFFIX['BIGIP']

    if "Common" == partition:
        grep_cert = f"cert {cert_name}"
    else:
        grep_cert = f"cert /{partition}/{cert_name}"

    cmd = f"tmsh list ltm profile client-ssl /\*/*"
    play_source = bigip.get_tmsh_single_cmd_play(source, cmd)
    run_results = run_play(sources=source, play_source=play_source)

    for i, result in enumerate(run_results):
        if not result.successful:
            ret["error"] = result.result
            return ret

        ret['executed_commands'] = result.result['executed_commands']
        if result.result['stdout'] and grep_cert in result.result['stdout'][0]:
            ret['result'] = {'in_use': True}
            return ret
        ret['result'] = {'in_use': False}
        return ret


@shared_task(soft_time_limit=300, time_limit=300)
@soft_time_limit_exceeded_handler(ret={
    'executed_commands': [],
    'result': None,
    'error': 'SoftTimeLimitExceeded'
})
def generate_csr_and_pk(
        source, cert_name, common_name, country, subject_alternative_name, organization, city, ou, state, email_address
):
    ret = {
        'executed_commands': [],
        'result': None,
        'error': None
    }
    if not source.endswith('ebay.com') and source not in settings.LB_SERVERS_WITHOUT_ILO:
        source += settings.HOSTNAME_SUFFIX['BIGIP']
    # cmd = '''tmsh create sys crypto key cwang14_test01.corp.ebay.com-2022 gen-csr
    # common-name "cwang14_test01.corp.ebay.com" country "US" subject-alternative-name
    # "DNS:cwang14_test01.corp.ebay.com, DNS:cwang14_test01-1.corp.ebay.com"'''
    new_key_name = format_key_name(cert_name)
    # country, organization, city, ou, state, email-address maybe empty, if empty, remove them
    cmd = f'tmsh create sys crypto key {new_key_name} gen-csr common-name "{common_name}" '
    cmd += f'country "{country}" ' if country else ''
    cmd += f'subject-alternative-name "{subject_alternative_name}" '
    cmd += f'organization "{organization}" ' if organization else ''
    cmd += f'city "{city}" ' if city else ''
    cmd += f'ou "{ou}" ' if ou else ''
    cmd += f'state "{state}" ' if state else ''
    cmd += f'email-address "{email_address}" ' if email_address else ''
    logger.info(f'generate csr to device: {source} by command: {cmd}')
    play_source = bigip.get_tmsh_single_cmd_play(source, cmd)
    run_results = run_play(sources=source, play_source=play_source)

    for i, result in enumerate(run_results):
        if not result.successful:
            ret["error"] = result.result
            return ret
        ret['executed_commands'] = result.result['executed_commands']
        if result.result['stdout'] and 'error' in result.result['stdout'][0].lower():
            ret['error'] = result.result['stdout_lines'][0][0]
        else:
            csr_content = ''
            for raw_line in result.result['stdout_lines'][0]:
                if (not raw_line) or (
                        'To sign using a third party certificate use:' in raw_line):
                    continue
                csr_content += raw_line + '\n'
            ret['result'] = {'csr_content': csr_content}
    return ret


@shared_task(soft_time_limit=300, time_limit=300)
@soft_time_limit_exceeded_handler(ret={
    'executed_commands': [],
    'result': None,
    'error': 'SoftTimeLimitExceeded'
})
def save_config(source):
    ret = {
        'executed_commands': [],
        'result': None,
        'error': None
    }
    if not source.endswith('ebay.com') and source not in settings.LB_SERVERS_WITHOUT_ILO:
        source += settings.HOSTNAME_SUFFIX['BIGIP']

    cmd = "tmsh save sys config"
    logger.info(f'save config to device: {source} by command: {cmd}')
    play_source = bigip.get_tmsh_single_cmd_play(source, cmd)
    run_results = run_play(sources=source, play_source=play_source)

    for i, result in enumerate(run_results):
        if not result.successful:
            ret["error"] = result.result
            return ret
        ret['executed_commands'] = result.result['executed_commands']
        ret['result'] = {'success': True}
        return ret


@shared_task(soft_time_limit=300, time_limit=300)
@soft_time_limit_exceeded_handler(ret={
    'executed_commands': [],
    'result': None,
    'error': 'SoftTimeLimitExceeded'
})
def import_cert(source, name, cert_content):
    ret = {
        'executed_commands': [],
        'result': None,
        'error': None
    }
    if not source.endswith('ebay.com') and source not in settings.LB_SERVERS_WITHOUT_ILO:
        source += settings.HOSTNAME_SUFFIX['BIGIP']

    play_source = bigip.get_import_cert_play(source, name, cert_content)
    run_results = run_play(sources=source, play_source=play_source)

    for i, result in enumerate(run_results):
        if not result.successful:
            ret["error"] = result.result
            return ret
        ret['result'] = {'success': True}
        ret['result']['changed'] = result.result.get('changed')
        if result.result.get('source_path'):
            ret['result']['cert_path'] = result.result['source_path']
        return ret


def run_cmd_by_ssh_and_get_stdout(server, cmd):
    with SSHClient() as client:
        client.load_system_host_keys()
        client.set_missing_host_key_policy(AutoAddPolicy())
        username = settings.F5_SERVICE_ACCOUNTS['user']
        password = settings.F5_SERVICE_ACCOUNTS['pw']
        client.connect(server, username=username, password=password, look_for_keys=False)
        stdin, stdout, stderr = client.exec_command(cmd)
        outlines = stdout.readlines()
        return outlines


def get_key_content_by_ssh(source, key_name):
    cmd = f'bash -c "cat /config/filestore/files_d/Common_d/certificate_key_d/' \
          f'{key_name}"'
    logger.info(f'start to fetch private key: {key_name} from path: '
                f'{source}:/config/filestore/files_d/Common_d/certificate_key_d/, '
                f'cmd: {cmd}')
    outlines = run_cmd_by_ssh_and_get_stdout(source, cmd)
    key_content = ''.join(outlines)
    return key_content


def get_key_name(source, key_name):
    cmd = f'bash -c "ls /config/filestore/files_d/Common_d/certificate_key_d/' \
          f'| grep {key_name}"'
    logger.info(f'start to fetch private key unique name: {key_name}, cmd: {cmd}')
    try:
        outlines = run_cmd_by_ssh_and_get_stdout(source, cmd)
    except Exception:
        outlines = run_cmd_by_ssh_and_get_stdout(source, cmd)
    key_name = ''.join(outlines).strip()
    return key_name


@shared_task(soft_time_limit=300, time_limit=300)
@soft_time_limit_exceeded_handler(ret={
    'executed_commands': [],
    'result': None,
    'error': 'SoftTimeLimitExceeded'
})
def import_private_key(source, key_name, dest_host):
    ret = {
        'executed_commands': [],
        'result': None,
        'error': None
    }
    if not source.endswith('ebay.com') and source not in settings.LB_SERVERS_WITHOUT_ILO:
        source += settings.HOSTNAME_SUFFIX['BIGIP']
    if not dest_host.endswith('ebay.com') and source not in settings.LB_SERVERS_WITHOUT_ILO:
        dest_host += settings.HOSTNAME_SUFFIX['BIGIP']
    try:
        key_name = format_key_name(key_name)
        key_name_in_src_host = get_key_name(source, key_name)
        if not key_name_in_src_host:
            ret['error'] = f'key name like "{key_name_in_src_host}" is not exist'
        key_content = get_key_content_by_ssh(source, key_name_in_src_host)
    except Exception:
        import traceback
        logger.error(f'get pk failed, details: {traceback.format_exc()}')
        ret["error"] = traceback.format_exc()
        return ret
    if not key_content:
        logger.error(f'private key not exist at '
                     f'{source}:'
                     f'/config/filestore/files_d/Common_d/certificate_key_d/'
                     f'{key_name_in_src_host}')
        ret['error'] = f'fetch private key from: {source} failed, key file not exist ' \
                       f'at /config/filestore/files_d/Common_d/certificate_key_d/' \
                       f'{key_name_in_src_host} '
        return ret
    logger.info(f'start to import {key_name} to device: {dest_host}')
    play_source = bigip.get_import_key_play(dest_host, key_name, key_content)
    run_results = run_play(sources=dest_host, play_source=play_source)
    for i, result in enumerate(run_results):
        if not result.successful:
            ret["error"] = result.result
            return ret
        ret['result'] = {'success': True}
        ret['result']['changed'] = result.result.get('changed')
        if result.result.get('key_source_path'):
            ret['result']['key_source_path'] = result.result['key_source_path']
        return ret


@shared_task(soft_time_limit=300, time_limit=300)
@soft_time_limit_exceeded_handler(ret={
    "executed_commands": [],
    "result": None,
    "error": "SoftTimeLimitExceeded"
})
def retrieve_infos_for_activation_cert(source, cert_name, new_cert_name, partition):
    ret = {
        "executed_commands": [],
        "result": None,
        "error": None
    }
    if not source.endswith("ebay.com") and source not in settings.LB_SERVERS_WITHOUT_ILO:
        source += settings.HOSTNAME_SUFFIX["BIGIP"]

    if "Common" == partition:
        grep_cert = f"cert {cert_name}"
    else:
        grep_cert = f"cert /{partition}/{cert_name}"
    new_key_name = format_key_name(new_cert_name)
    cmd = f"tmsh list ltm profile client-ssl /\*/* one-line"
    logger.info(f"retrieve ssl profile and cert-key-chain: {source}, by command: {cmd}")
    play_source = bigip.get_tmsh_single_cmd_play(source, cmd)
    run_results = run_play(sources=source, play_source=play_source)

    for i, result in enumerate(run_results):
        if not result.successful:
            ret["error"] = result.result
            return ret

        ret["executed_commands"] = result.result["executed_commands"]
        if result.result["stdout"] and grep_cert in result.result["stdout"][0]:
            data = result.result["stdout"][0]
            infos_for_activation_cert_list = parse_infos_for_activation_cert(
                data, grep_cert, new_cert_name, new_key_name
            )
            ret["result"] = {"infos_for_activation_cert": infos_for_activation_cert_list}
            return ret


@shared_task(soft_time_limit=300, time_limit=300)
@soft_time_limit_exceeded_handler(ret={
    "executed_commands": [],
    "result": None,
    "error": "SoftTimeLimitExceeded"
})
def activation_cert(source, ssl_profile, cert_key_chain, new_cert_name, new_key_name):
    ret = {
        "executed_commands": [],
        "result": None,
        "error": None
    }
    if not source.endswith("ebay.com") and source not in settings.LB_SERVERS_WITHOUT_ILO:
        source += settings.HOSTNAME_SUFFIX["BIGIP"]

    cmd = f"tmsh modify ltm profile client-ssl {ssl_profile} cert-key-chain modify " \
          f"{{ {cert_key_chain} {{ cert {new_cert_name} key {new_key_name} }} }}"
    logger.info(f"activation ssl profile and cert: {source}, by command: {cmd}")
    play_source = bigip.get_tmsh_single_cmd_play(source, cmd)
    run_results = run_play(sources=source, play_source=play_source)

    logger.info(f"run_results: {run_results}")

    for i, result in enumerate(run_results):
        if not result.successful:
            ret["error"] = result.result
            return ret
        if not result.result["stdout"]:
            ret["result"] = {"success": True}
            return ret
        ret["result"] = {"success": False}
        return ret
