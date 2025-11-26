import time
from django.utils.deprecation import MiddlewareMixin
from .models import RequestLog

class RequestLoggingMiddleware(MiddlewareMixin):
    def process_request(self, request):
        request._start_time = time.perf_counter()

    def process_response(self, request, response):
        start = getattr(request, "_start_time", None)
        if start is not None:
            ms = int((time.perf_counter() - start) * 1000)
            username = request.user.username if getattr(request, "user", None) and request.user.is_authenticated else "anonymous"
            RequestLog.objects.create(path=request.path, username=username, execution_ms=ms)
        return response

