import os

from pythonjsonlogger import jsonlogger

k8s_env = {"logname": "application-log",
           "k8s-application": os.environ.get("app_name"),
           "k8s-component": os.environ.get("component_name"),
           "k8s-environment": os.environ.get("env"),
           "k8s-node": os.environ.get("node_name"),
           "k8s-pod": os.environ.get("pod_name"),
           "k8s-namespace": os.environ.get("pod_namespace")}


class JSONFormatter(jsonlogger.JsonFormatter):
    def process_log_record(self, log_record):
        self.remove_fields(log_record)
        return log_record

    def remove_fields(self, log_record):
        log_record.pop("request", None)
        log_record.pop("server_time", None)

    def add_fields(self, log_record, record, message_dict):
        super(JSONFormatter, self).add_fields(log_record, record, message_dict)
        log_record.update(k8s_env)
        log_record['msg'] = log_record.pop('message')
