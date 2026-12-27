from rest_framework.decorators import api_view
from rest_framework.response import Response
from celery.result import AsyncResult
from gns_ansible.celery import app


@api_view(['GET'])
def get_result(request, task_id=None):
    result = AsyncResult(task_id, app=app)
    data = {"state": result.state, "result": None, "traceback": None}
    if result.successful():
        data['result'] = result.get()
    if result.failed():
        data['traceback'] = result.traceback
    return Response(data)
