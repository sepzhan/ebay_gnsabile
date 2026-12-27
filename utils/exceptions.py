class AnsibleException(Exception):
    pass


class AnsibleTaskFailure(AnsibleException):
    pass


class CommandNotAllow(AnsibleException):
    pass


class OSNotDefined(AnsibleException):
    pass
