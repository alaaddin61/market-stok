"""Çalıştırmak için: python test_market_stok.py"""
import contextlib
import io
import tempfile
from pathlib import Path
from unittest import mock

import market_stok as market


def calistir(*girilenler):
    """Programı baştan açar, girilenleri yazar, ekranda yazanı döndürür."""
    ekran = io.StringIO()
    with mock.patch("builtins.input", side_effect=girilenler), contextlib.redirect_stdout(ekran):
        market.main()
    return ekran.getvalue()


with tempfile.TemporaryDirectory() as klasor:
    market.KAYIT_DOSYASI = Path(klasor) / "stok.json"

    assert "Stokta ürün yok" in calistir("2", "5")

    # Ekleme; hatalı girişler yeniden sorulur
    ekran = calistir(
        "1", "2", "111", "", "Mercimek",
        "abc", "-5", "2.5", "10",
        "yok", "31/02/2026", "01/10/2026",
        "-5", "nan", "abc", "1,999", "1e30", "42,5",
        "99/99/2026", "30/09/2026", "01/10/2027",
        "5",
    )
    assert ekran.count("Adet 0 veya daha büyük") == 3
    assert ekran.count("Geçerli bir tarih") == 3
    assert ekran.count("Fiyat 0 veya daha büyük") == 5
    assert "önce olamaz" in ekran

    # Program yeniden açılınca ürün durur
    ekran = calistir("2", "5")
    assert "Bakliyat Ürünü: Mercimek | Barkod: 111 | Adet: 10" in ekran
    assert "42.50 ₺ | SKT: 01/10/2027" in ekran

    # Aynı barkod ve olmayan tür eklenmez
    assert "zaten kullanılıyor" in calistir("1", "1", "111", "5")
    assert "Geçersiz ürün türü" in calistir("1", "9", "5")

    # Yedi türün hepsi eklenir ve yeniden okunur
    for no, sinif in market.URUN_TURLERI.items():
        skt = ["01/01/2027"] if issubclass(sinif, market.SKTliUrun) else []
        calistir("1", no, f"t{no}", "Deneme", "1", "01/01/2026", "1", *skt, "5")
        assert f"{sinif.tur_adi}: Deneme | Barkod: t{no}" in calistir("2", "5")

    # Güncelleme: boş bırakılan alan korunur
    calistir("4", "111", "", "0", "", "50", "", "5")
    assert "Mercimek | Barkod: 111 | Adet: 0 | Mal Kabul: 01/10/2026 | Fiyat: 50.00 ₺" in calistir("2", "5")

    # Güncelleme yarıda kesilirse ürün değişmez
    with contextlib.redirect_stdout(io.StringIO()), mock.patch(
        "builtins.input", side_effect=["4", "111", "Nohut", KeyboardInterrupt]
    ):
        market.main()
    assert market.Urun.urun_bul("111").ad == "Mercimek"

    # Silme kalıcıdır
    assert "Ürün silindi" in calistir("3", "111", "5")
    assert "Mercimek" not in calistir("2", "5")
    assert "bulunamadı" in calistir("3", "111", "5")
    assert "bulunamadı" in calistir("4", "111", "5")

    # Bozuk kayıt dosyasının üzerine yazılmaz
    for bozuk in ("{bozuk", '[{"tur": "Yok"}]', "[1]", "5"):
        market.KAYIT_DOSYASI.write_text(bozuk, encoding="utf-8")
        assert "okunamadı" in calistir("2", "5")
        assert market.KAYIT_DOSYASI.read_text(encoding="utf-8") == bozuk

print("Bütün testler geçti")
