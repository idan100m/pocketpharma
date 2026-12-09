import os

import redis
from dotenv import load_dotenv

load_dotenv()

# Keep cached data for 24 hours (in seconds).
CACHE_SECONDS = 24 * 60 * 60


def get_redis():
    # Connect to Redis. decode_responses gives us text instead of bytes.
    return redis.Redis(
        host=os.environ.get("REDIS_HOST", "localhost"),
        port=int(os.environ.get("REDIS_PORT", "6379")),
        # Redis has 16 small databases (0-15). The app uses 0, the tests use 1.
        db=int(os.environ.get("REDIS_DB", "0")),
        decode_responses=True,
    )
