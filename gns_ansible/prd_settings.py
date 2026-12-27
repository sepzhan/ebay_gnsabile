import os
from .settings import PROJECT_NAME

DEBUG = False

_redis_pw = os.environ["PROD_REDIS_PASSWORD"]
_redis_host = "lvs-anprd-001.corp.ebay.com"
_redis_port = 6379
_redis_url = f"redis://:{_redis_pw}@{_redis_host}:{_redis_port}"
_rabbitmq_pw = os.environ['PROD_RABBITMQ_PW']

CELERY_BROKER_URL = f"{_redis_url}/0"
CELERY_RESULT_BACKEND = _redis_url

PORT_PROVISION_CELERY_BROKER_URL = f'amqp://lighthouse:{_rabbitmq_pw}@gns-rabbitmq.corp.ebay.com//celery'
PORT_PROVISION_CELERY_RESULT_BACKEND = f"{_redis_url}/0"

SERVICE_ACCOUNTS = {
    'user': '_Ansible_READONLY',
    'pw': os.environ['ANSIBLE_READONLY_PW']
}

F5_SERVICE_ACCOUNTS = {
    'user': '_Certrenewal_F5',
    'pw': os.environ['F5_SERVICE_ACCOUNT_PW']
}

CONFIG_ACCOUNTS = {
    'user': 'netbrain-svc',
    'pw': os.environ['CONFIG_ACCOUNT_PW']
}

SWAGGER_SETTINGS = {
    "DEFAULT_API_URL": "https://gns-ansible.lab.corp.ebay.com"
}

CACHES = {
    "default": {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': f"{_redis_url}/0",
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
        },
        'KEY_PREFIX': PROJECT_NAME,
    }
}
