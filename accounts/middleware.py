"""
A minimal, dependency-free rate-limiting middleware for sensitive
POST endpoints (login, register, password reset, SOS trigger).

This uses Django's cache framework (LocMemCache by default) as a
sliding-window counter keyed by client IP + path. For multi-process
production deployments, point CACHES at Redis/Memcached so counters
are shared across workers.

DRF endpoints have their own, more granular throttle classes
(see settings.REST_FRAMEWORK['DEFAULT_THROTTLE_*']); this middleware
exists to protect the classic server-rendered auth views too.
"""
import time

from django.core.cache import cache
from django.http import HttpResponse

RATE_LIMITED_PATH_PREFIXES = {
    '/accounts/login/': (10, 60),        # 10 requests / 60s
    '/accounts/register/': (5, 60),
    '/accounts/password-reset/': (5, 300),
}


class RateLimitMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method == 'POST':
            for prefix, (limit, window) in RATE_LIMITED_PATH_PREFIXES.items():
                if request.path.startswith(prefix):
                    if self._is_rate_limited(request, prefix, limit, window):
                        return HttpResponse('Too many requests. Please try again shortly.', status=429)
                    break
        return self.get_response(request)

    @staticmethod
    def _client_ip(request):
        forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
        if forwarded:
            return forwarded.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', 'unknown')

    def _is_rate_limited(self, request, prefix, limit, window):
        key = f'ratelimit:{prefix}:{self._client_ip(request)}'
        now = time.time()
        bucket = cache.get(key, [])
        bucket = [t for t in bucket if now - t < window]
        if len(bucket) >= limit:
            return True
        bucket.append(now)
        cache.set(key, bucket, timeout=window)
        return False
