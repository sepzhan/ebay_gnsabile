import socket


def get_panos_provider(host, usr, pw, **kwargs):
    ip = socket.gethostbyname(host)
    return {
        "ip_address": ip,
        "username": usr,
        "password": pw,
    }


def get_bigip_provider(host, usr, pw, **kwargs):
    return {
        'auth_provider': 'tmos',
        'server': host,
        'validate_certs': False,
        'user': usr,
        'password': pw
    }


def get_provider(device_os, host, usr, pw, **kwargs):
    return globals().get(f'get_{device_os}_provider')(host, usr, pw, **kwargs)
