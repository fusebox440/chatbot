"""
Rate Limiting Middleware

Token bucket rate limiting for API endpoints.

Author: Medical RAG Team
Phase: 5 - Backend API
"""

from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from typing import Dict, Tuple
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Rate limiting middleware using token bucket algorithm.
    
    Tracks requests per IP address or authenticated user.
    """
    
    def __init__(
        self,
        app,
        requests_per_minute: int = 30,
        requests_per_hour: int = 300
    ):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.requests_per_hour = requests_per_hour
        
        # Storage: {identifier: (minute_count, minute_reset, hour_count, hour_reset)}
        self.buckets: Dict[str, Tuple[int, datetime, int, datetime]] = {}
        
        logger.info(
            f"Rate limiting enabled: {requests_per_minute}/min, {requests_per_hour}/hour"
        )
    
    async def dispatch(self, request: Request, call_next):
        """
        Process request with rate limiting.
        """
        # Skip rate limiting for health checks
        if request.url.path in ["/health", "/", "/api/docs", "/api/redoc"]:
            return await call_next(request)
        
        # Get identifier (user ID or IP)
        identifier = self._get_identifier(request)
        
        # Check rate limits
        if not self._check_rate_limit(identifier):
            logger.warning(f"Rate limit exceeded for: {identifier}")
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please try again later.",
                headers={"Retry-After": "60"}
            )
        
        # Process request
        response = await call_next(request)
        
        # Add rate limit headers
        minute_remaining = self._get_remaining_requests(identifier, "minute")
        hour_remaining = self._get_remaining_requests(identifier, "hour")
        
        response.headers["X-RateLimit-Limit-Minute"] = str(self.requests_per_minute)
        response.headers["X-RateLimit-Remaining-Minute"] = str(minute_remaining)
        response.headers["X-RateLimit-Limit-Hour"] = str(self.requests_per_hour)
        response.headers["X-RateLimit-Remaining-Hour"] = str(hour_remaining)
        
        return response
    
    def _get_identifier(self, request: Request) -> str:
        """
        Get rate limit identifier (user ID or IP).
        """
        # Try to get user from request state (set by auth middleware)
        if hasattr(request.state, "user") and request.state.user:
            return f"user:{request.state.user.id}"
        
        # Fall back to IP address
        client_host = request.client.host if request.client else "unknown"
        forwarded_for = request.headers.get("X-Forwarded-For")
        
        if forwarded_for:
            # Use first IP in X-Forwarded-For chain
            client_host = forwarded_for.split(",")[0].strip()
        
        return f"ip:{client_host}"
    
    def _check_rate_limit(self, identifier: str) -> bool:
        """
        Check if request is within rate limits.
        
        Returns True if allowed, False if rate limit exceeded.
        """
        now = datetime.utcnow()
        
        # Get or initialize bucket
        if identifier not in self.buckets:
            self.buckets[identifier] = (0, now, 0, now)
        
        minute_count, minute_reset, hour_count, hour_reset = self.buckets[identifier]
        
        # Reset minute counter if expired
        if now >= minute_reset:
            minute_count = 0
            minute_reset = now + timedelta(minutes=1)
        
        # Reset hour counter if expired
        if now >= hour_reset:
            hour_count = 0
            hour_reset = now + timedelta(hours=1)
        
        # Check limits
        if minute_count >= self.requests_per_minute:
            return False
        
        if hour_count >= self.requests_per_hour:
            return False
        
        # Increment counters
        minute_count += 1
        hour_count += 1
        
        # Update bucket
        self.buckets[identifier] = (minute_count, minute_reset, hour_count, hour_reset)
        
        # Clean up old buckets periodically
        if len(self.buckets) > 10000:
            self._cleanup_buckets()
        
        return True
    
    def _get_remaining_requests(self, identifier: str, period: str) -> int:
        """
        Get remaining requests for identifier.
        """
        if identifier not in self.buckets:
            return self.requests_per_minute if period == "minute" else self.requests_per_hour
        
        minute_count, _, hour_count, _ = self.buckets[identifier]
        
        if period == "minute":
            return max(0, self.requests_per_minute - minute_count)
        else:
            return max(0, self.requests_per_hour - hour_count)
    
    def _cleanup_buckets(self):
        """
        Remove expired buckets to prevent memory bloat.
        """
        now = datetime.utcnow()
        expired = []
        
        for identifier, (_, minute_reset, _, hour_reset) in self.buckets.items():
            # Remove if both periods expired
            if now >= minute_reset and now >= hour_reset:
                expired.append(identifier)
        
        for identifier in expired:
            del self.buckets[identifier]
        
        logger.debug(f"Cleaned up {len(expired)} expired rate limit buckets")
