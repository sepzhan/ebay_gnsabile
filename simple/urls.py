from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('palo-alto', views.PaloAltoViewSet, basename='palo-alto')
router.register('bigip', views.BigIPViewSet, basename='bigip')
router.register('instant-palo-alto', views.InstantPaloAltoViewSet,
                basename='palo-alto-instant')

urlpatterns = router.urls
