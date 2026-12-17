import json
import os
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

KAYIT_DOSYASI = Path(__file__).with_name("stok.json")


class Urun:
    stok = []

    def __init__(self, ad, barkod, adet, mal_kabul_tarihi, fiyat):
        self.ad = ad
        self.barkod = barkod
        self.adet = adet
        self.mal_kabul_tarihi = mal_kabul_tarihi
        self.fiyat = fiyat

    def __str__(self):
        return (
            f"{self.tur_adi}: {self.ad} | Barkod: {self.barkod} | "
            f"Adet: {self.adet} | Mal Kabul: {self.mal_kabul_tarihi} | "
            f"Fiyat: {self.fiyat} ₺"
        )

    @classmethod
    def urun_bul(cls, barkod):
        for urun in cls.stok:
            if urun.barkod == barkod:
                return urun
        return None

    @classmethod
    def urun_ekle(cls, urun):
        cls.stok.append(urun)
        cls.kaydet()
        print(f"✅ Ürün eklendi: {urun}")

    @classmethod
    def urunleri_gor(cls):
        if not cls.stok:
            print("📦 Stokta ürün yok.")
            return
        print("\n📋 Mevcut Ürünler:")
        for i, urun in enumerate(cls.stok, 1):
            print(f"{i}. {urun}")

    @classmethod
    def urun_sil(cls, barkod):
        urun = cls.urun_bul(barkod)
        if urun is None:
            print("❌ Barkod numarasıyla eşleşen ürün bulunamadı.")
            return
        cls.stok.remove(urun)
        cls.kaydet()
        print(f"🗑️ Ürün silindi: {urun}")

    @classmethod
    def urun_guncelle(cls, barkod):
        urun = cls.urun_bul(barkod)
        if urun is None:
            print("❌ Barkod numarasıyla eşleşen ürün bulunamadı.")
            return
        print(f"\n🔄 Güncellenecek ürün: {urun}")
        print("Yeni bilgileri girin (değiştirmek istemiyorsanız boş bırakın):")
        # Bütün bilgiler alındıktan sonra yazılır, yarıda kalan güncelleme ürünü bozmaz
        yeni = bilgileri_al(type(urun), urun)
        vars(urun).update(yeni)
        cls.kaydet()
        print(f"✅ Ürün güncellendi: {urun}")

    @classmethod
    def kaydet(cls):
        veri = [
            {"tur": type(urun).__name__, **vars(urun), "fiyat": str(urun.fiyat)}
            for urun in cls.stok
        ]
        # Önce yan dosyaya yazılır, yazma yarıda kalırsa eski kayıt bozulmaz
        gecici = KAYIT_DOSYASI.with_suffix(".tmp")
        gecici.write_text(json.dumps(veri, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(gecici, KAYIT_DOSYASI)

    @classmethod
    def yukle(cls):
        cls.stok = []
        if not KAYIT_DOSYASI.exists():
            return
        siniflar = {sinif.__name__: sinif for sinif in URUN_TURLERI.values()}
        for kayit in json.loads(KAYIT_DOSYASI.read_text(encoding="utf-8")):
            sinif = siniflar[kayit.pop("tur")]
            kayit["fiyat"] = Decimal(kayit["fiyat"])
            cls.stok.append(sinif(**kayit))


class SKTliUrun(Urun):
    def __init__(self, ad, barkod, adet, mal_kabul_tarihi, fiyat, son_kullanim_tarihi):
        super().__init__(ad, barkod, adet, mal_kabul_tarihi, fiyat)
        self.son_kullanim_tarihi = son_kullanim_tarihi

    def __str__(self):
        return f"{super().__str__()} | SKT: {self.son_kullanim_tarihi}"


class TemizlikUrunu(Urun):
    tur_adi = "Temizlik Ürünü"


class BakliyatUrunu(SKTliUrun):
    tur_adi = "Bakliyat Ürünü"


class SutUrunu(SKTliUrun):
    tur_adi = "Süt Ürünü"


class MeyveSebze(Urun):
    tur_adi = "Meyve Sebze"


class Icecek(SKTliUrun):
    tur_adi = "İçecek"


class Sarkuteri(SKTliUrun):
    tur_adi = "Şarküteri"


class Gida(SKTliUrun):
    tur_adi = "Gıda"


URUN_TURLERI = {
    "1": TemizlikUrunu,
    "2": BakliyatUrunu,
    "3": SutUrunu,
    "4": MeyveSebze,
    "5": Icecek,
    "6": Sarkuteri,
    "7": Gida,
}


def metin(girilen):
    if not girilen:
        raise ValueError("Bu alan boş bırakılamaz.")
    return girilen


def adet_sayisi(girilen):
    if not girilen.isdecimal():
        raise ValueError("Adet 0 veya daha büyük bir tam sayı olmalı.")
    return int(girilen)


def para(girilen):
    hata = ValueError("Fiyat 0 veya daha büyük olmalı, en çok iki kuruş hanesi yazılabilir. Örnek: 42,50")
    try:
        fiyat = Decimal(girilen.replace(",", "."))
    except InvalidOperation:
        raise hata from None
    if not fiyat.is_finite() or fiyat < 0 or fiyat >= 10**9 or fiyat != round(fiyat, 2):
        raise hata
    return round(fiyat, 2)


def tarih(girilen):
    try:
        return datetime.strptime(girilen, "%d/%m/%Y").strftime("%d/%m/%Y")
    except ValueError:
        raise ValueError("Geçerli bir tarih girin. Örnek: 25/09/2026") from None


def sor(soru, cevir, eski=None):
    """Geçerli bir değer girilene kadar sorar. Güncellemede boş cevap eski değeri korur."""
    while True:
        girilen = input(f"{soru}: " if eski is None else f"{soru} [{eski}]: ").strip()
        if not girilen and eski is not None:
            return eski
        try:
            return cevir(girilen)
        except ValueError as hata:
            print(f"❌ {hata}")


def bilgileri_al(sinif, eski=None):
    def alan(ad):
        return getattr(eski, ad, None)

    bilgiler = {
        "ad": sor("Ürün adı", metin, alan("ad")),
        "adet": sor("Adet", adet_sayisi, alan("adet")),
        "mal_kabul_tarihi": sor("Mal kabul tarihi (GG/AA/YYYY)", tarih, alan("mal_kabul_tarihi")),
        "fiyat": sor("Fiyat (₺)", para, alan("fiyat")),
    }
    if issubclass(sinif, SKTliUrun):
        kabul = datetime.strptime(bilgiler["mal_kabul_tarihi"], "%d/%m/%Y")
        while True:
            skt = sor("Son kullanım tarihi (GG/AA/YYYY)", tarih, alan("son_kullanim_tarihi"))
            if datetime.strptime(skt, "%d/%m/%Y") >= kabul:
                break
            print("❌ Son kullanım tarihi, mal kabul tarihinden önce olamaz.")
        bilgiler["son_kullanim_tarihi"] = skt
    return bilgiler


def yeni_urun():
    print("\n📂 Ürün Türü Seçin:")
    for no, sinif in URUN_TURLERI.items():
        print(f"{no}- {sinif.tur_adi}")
    sinif = URUN_TURLERI.get(input("Tür: ").strip())
    if sinif is None:
        print("❌ Geçersiz ürün türü.")
        return
    barkod = sor("Barkod no", metin)
    if Urun.urun_bul(barkod):
        print(f"❌ Bu barkod numarası ({barkod}) zaten kullanılıyor!")
        return
    Urun.urun_ekle(sinif(barkod=barkod, **bilgileri_al(sinif)))


def menu():
    while True:
        print("\n📦 Market Stok Yönetim Sistemi")
        print("1- Ürün Ekle")
        print("2- Ürünleri Gör")
        print("3- Ürün Sil")
        print("4- Ürün Güncelle")
        print("5- Çıkış")
        secim = input("Seçiminiz: ").strip()

        if secim == "1":
            yeni_urun()
        elif secim == "2":
            Urun.urunleri_gor()
        elif secim == "3":
            Urun.urun_sil(input("Silinecek ürün barkodu: ").strip())
        elif secim == "4":
            Urun.urun_guncelle(input("Güncellenecek ürün barkodu: ").strip())
        elif secim == "5":
            print("👋 Programdan çıkılıyor...")
            break
        else:
            print("❌ Geçersiz seçim.")


def main():
    try:
        Urun.yukle()
    except (ValueError, KeyError, TypeError, AttributeError, InvalidOperation):
        # Bozuk dosyanın üzerine yazılmasın diye program burada durur
        print(f"❌ {KAYIT_DOSYASI.name} okunamadı. Dosyayı düzeltin veya başka yere taşıyın.")
        return
    try:
        menu()
    except (KeyboardInterrupt, EOFError):
        print("\n👋 Programdan çıkılıyor...")


if __name__ == "__main__":
    main()
