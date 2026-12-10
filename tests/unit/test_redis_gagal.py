# Unit test simulasi kegagalan koneksi Redis menggunakan unittest.mock
from unittest import mock

import redis

from app import app


def test_redis_tidak_tersedia_503(client):
    # Arrange: mock klien Redis agar melempar ConnectionError
    rusak = mock.Mock()
    rusak.incr.side_effect = redis.exceptions.ConnectionError("ditolak")
    app.config["REDIS_KLIEN"] = rusak

    # Act: panggil endpoint POST kunjungan
    r = client.post("/kunjungan/beranda")

    # Assert: status 503, pesan error tepat, dan argumen incr diverifikasi
    assert r.status_code == 503
    assert r.get_json()["error"] == "penyimpanan tidak tersedia"
    rusak.incr.assert_called_once_with("sentra:kunjungan:beranda")
