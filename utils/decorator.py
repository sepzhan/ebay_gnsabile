# coding:utf-8
__author__ = 'cwang14'

from celery.exceptions import SoftTimeLimitExceeded
from functools import wraps


def soft_time_limit_exceeded_handler(ret):
    def mid(func):
        @wraps(func)
        def inner(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except SoftTimeLimitExceeded:
                return ret
        return inner
    return mid
