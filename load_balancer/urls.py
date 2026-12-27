# coding:utf-8
__author__ = 'cwang14'
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('cert-renew', views.LBCertViewSet, basename='load-balancer')

urlpatterns = router.urls
