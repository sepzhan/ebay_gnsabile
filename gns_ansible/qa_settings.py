import os
import ssl

from .settings import PROJECT_NAME

DEBUG = True

_redis_pw = os.environ["QA_REDIS_PASSWORD"]
_redis_host = "localhost"
_redis_port = 6379
_redis_url = f"redis://:{_redis_pw}@{_redis_host}:{_redis_port}"
_rabbitmq_pw = os.environ['QA_RABBITMQ_PW']
qa_env = os.environ["ENV_LEVEL"]

CELERY_BROKER_URL = f"{_redis_url}/0"
CELERY_RESULT_BACKEND = _redis_url
# CELERY_REDIS_BACKEND_USE_SSL = {"ssl_cert_reqs": ssl.CERT_OPTIONAL}
# CELERY_BROKER_TRANSPORT_OPTIONS = {
#     'redis': {
#         'ssl_cert_reqs': ssl.CERT_OPTIONAL
#     }
# }

PORT_PROVISION_CELERY_BROKER_URL = f'amqp://lighthouse:{_rabbitmq_pw}@lvs-gnsas-110.corp.ebay.com//celery_{qa_env}'
PORT_PROVISION_CELERY_RESULT_BACKEND = f"{_redis_url}/1" if qa_env == "qa1" else f"{_redis_url}/2"
# PORT_PROVISION_CELERY_REDIS_BACKEND_USE_SSL = CELERY_REDIS_BACKEND_USE_SSL
# PORT_PROVISION_CELERY_BROKER_TRANSPORT_OPTIONS = CELERY_BROKER_TRANSPORT_OPTIONS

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
    "DEFAULT_API_URL": "https://gns-ansible-dev.corp.ebay.com"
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
