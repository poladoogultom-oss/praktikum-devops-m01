import os
import pytest
import redis
from app import app
@pytest.fixture
def redis_nyata():
    """Menyediakan koneksi Redis uji pada DB 15 dengan guard pengaman."""
    db_uji = os.getenv("REDIS_DB", "15")
    if db_uji != "15":
        pytest.fail(
            f"Pengaman aktif: integration test wajib memakai REDIS_DB=15 (terbaca: {db_uji})."
        )
    klien = redis.Redis(
        host=os.getenv("REDIS_HOST", "127.0.0.1"),
        port=int(os.getenv("REDIS_PORT", "16379")),
        db=int(db_uji),
        socket_timeout=2,
        decode_responses=True,
    )
    try:
        klien.ping()
    except redis.exceptions.ConnectionError as err:
        pytest.fail(f"Redis uji tidak dapat dijangkau: {err}")

    klien.flushdb()
    yield klien
    klien.flushdb()
@pytest.fixture
def client_integrasi(redis_nyata):
    """Test client Flask yang memakai buat_klien() ke Redis nyata."""
    app.config["TESTING"] = True
    app.config["REDIS_KLIEN"] = None
    with app.test_client() as client:
        yield client
    app.config["REDIS_KLIEN"] = None
