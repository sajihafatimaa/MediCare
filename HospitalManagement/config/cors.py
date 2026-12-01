"""
Chhota sa CORS middleware (koi extra package install nahi karna).
Browser mein chalne wala frontend (alag port / file:// se) API ko call kar sake, is liye zaroori hai.
"""
import re

from django.conf import settings
from django.http import HttpResponse


class SimpleCorsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self._regexes = [re.compile(r) for r in getattr(settings, 'CORS_ALLOWED_ORIGIN_REGEXES', [])]

    def _allowed(self, origin):
        if not origin:
            return False
        if origin == 'null':
            return getattr(settings, 'CORS_ALLOW_NULL_ORIGIN', False) or \
                getattr(settings, 'CORS_ALLOW_ALL_ORIGINS', False)
        if getattr(settings, 'CORS_ALLOW_ALL_ORIGINS', False):
            return True
        if origin in getattr(settings, 'CORS_ALLOWED_ORIGINS', []):
            return True
        return any(r.match(origin) for r in self._regexes)

    def __call__(self, request):
        origin = request.headers.get('Origin')
        is_preflight = request.method == 'OPTIONS' and 'Access-Control-Request-Method' in request.headers
        response = HttpResponse(status=200) if is_preflight else self.get_response(request)
        if self._allowed(origin):
            response['Access-Control-Allow-Origin'] = origin
            response['Access-Control-Allow-Headers'] = (
                request.headers.get('Access-Control-Request-Headers') or 'Authorization, Content-Type, Accept')
            response['Access-Control-Allow-Methods'] = 'GET, POST, PUT, PATCH, DELETE, OPTIONS'
            response['Access-Control-Max-Age'] = '600'
            if request.headers.get('Access-Control-Request-Private-Network') == 'true':
                response['Access-Control-Allow-Private-Network'] = 'true'
            response['Vary'] = 'Origin'
        return response
