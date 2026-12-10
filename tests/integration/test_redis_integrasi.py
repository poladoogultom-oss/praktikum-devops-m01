import pytest
from app import kunci_kunjungan

pytestmark = pytest.mark.integration


def test_counter_persisten_di_redis(client_integrasi, redis_nyata):
    """Memastikan POST /kunjungan menyimpan dan menambah hitungan nyata di Redis."""
    r1 = client_integrasi.post("/kunjungan/beranda")
    r2 = client_integrasi.post("/kunjungan/beranda")
    r3 = client_integrasi.get("/kunjungan/beranda")
    assert r1.status_code == 200 and r1.get_json()["total"] == 1
    assert r2.status_code == 200 and r2.get_json()["total"] == 2
    assert r3.status_code == 200 and r3.get_json()["total"] == 2
    assert redis_nyata.get(kunci_kunjungan("beranda")) == "2"


def test_isolasi_antar_halaman(client_integrasi, redis_nyata):
    """Memastikan counter dua halaman berbeda tersimpan pada key terpisah."""
    client_integrasi.post("/kunjungan/beranda")
    client_integrasi.post("/kunjungan/produk-01")
    assert redis_nyata.get(kunci_kunjungan("beranda")) == "1"
    assert redis_nyata.get(kunci_kunjungan("produk-01")) == "1"


def test_halaman_belum_dikunjungi_nol(client_integrasi, redis_nyata):
    """GET pada halaman baru mengembalikan total 0 tanpa menulis key ke Redis."""
    resp = client_integrasi.get("/kunjungan/kontak")
    assert resp.status_code == 200
    assert resp.get_json() == {"halaman": "kontak", "total": 0}
    assert redis_nyata.exists(kunci_kunjungan("kontak")) == 0


def test_validasi_halaman_tidak_menulis_redis(client_integrasi, redis_nyata):
    """Nama halaman tidak valid mengembalikan 400 dan tidak membuat key apa pun."""
    resp = client_integrasi.post("/kunjungan/INVALID_PAGE")
    assert resp.status_code == 400
    assert redis_nyata.dbsize() == 0
