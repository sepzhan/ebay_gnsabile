import os

from celery.schedules import crontab
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'gns_ansible.settings')
MANAGEMENT_BY = os.environ["MANAGEMENT_BY"]

app = Celery('gns_ansible')
if MANAGEMENT_BY == "rabbitmq":
    app.config_from_object('django.conf:settings', namespace='PORT_PROVISION_CELERY')
    app.conf.task_default_queue = "lighthouse-flow-to-gns-ansible-celery"
else:
    app.config_from_object('django.conf:settings', namespace='CELERY')
app.conf.beat_schedule = {
    'update_firewall_address_objects': {
        'task': 'simple.tasks.update_firewall_address_objects',
        'schedule': crontab(hour=0, minute=0)
    },
    'update_firewall_ha_state': {
        'task': 'simple.tasks.update_firewall_ha_state',
        'schedule': crontab(hour=0, minute=1)
    }
}
app.autodiscover_tasks()
