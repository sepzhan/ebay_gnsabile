class RunResult:
    def __init__(self, successful, host, result):
        self.successful = successful
        self.host = host
        self.result = result

    @classmethod
    def from_ansible_result(cls, result, successful):
        return cls(successful, result._host.name, result._result)
