"""Günün Yalanı herkese açık Telegram botu.

Mimari ilke: Bu paket veritabanına bağlanmaz ve uygulama modellerini import etmez.
Yalnızca API'nin herkese açık uçlarını (`GET /api/v1/sets/today`, `GET /api/v1/sets/{date}`,
`GET /api/v1/sets?limit=2`) `read:public` kapsamlı `X-API-Key` ile HTTP üzerinden okur;
başlangıçta `GET /api/v1/keys/whoami` ile anahtarı doğrular. Böylece açılmamış bir setin
cevabının sızdırılması yapısal olarak imkânsızdır.
"""
