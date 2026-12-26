# ASAYTECH Sesli Müşteri Destek Akışı

**v0.2.0 — Türkçe/İngilizce, çevrimdışı çalışan, metin öncelikli ses entegrasyonuna hazır prototip. Telefon görüşmesi veya ses üretimi değildir.**

Bir işletmenin onaylı destek politikasından kaynaklı cevap, bilinmeyen soruda çekimser cevap, belirsizlikte netleştirme, kişisel veri veya hesap işlemi isteğinde yetkili insana yönlendirme kararı oluşturur. Örnek işletme ve politikalar tamamen kurgusaldır. Hiçbir gerçek müşteri, hesap, ödeme, ses kaydı, ağ veya ücretli API kullanılmaz.

## Ücretsiz çalıştırma

Python 3.11 veya üstü yeterli; bağımlılık yok.

```powershell
python -X utf8 support.py ask "Kargo kaç gün sürer?" --language tr
python -X utf8 support.py ask "İademi yap" --language tr
python -X utf8 support.py jsonl --input examples/demo.jsonl
python -X utf8 -m unittest discover -s tests -v
```

İlk örnekte KB-001 politikasına dayanan Türkçe yanıt, ikinci örnekte işlem yapmadan insan incelemesi kararı döner. [Örnek sonuçlar](examples/demo-responses.jsonl). Gerçek kişisel bilgileri komut satırına yazmayın; kabuk ve çevre uygulamalar geçmiş kaydedebilir.

## Çevrimdışı inceleme kuyruğu

İlk komut her çalıştırmada aynı JSON çıktısını gösterir. İkinci komut yeni bir yerel dosya oluşturur ve mevcut dosyanın üzerine yazmayı reddeder. Yalnızca sentetik nihai konuşma metinlerini ve paketle gelen politikaları kullanın.

```text
python -X utf8 support.py triage --input examples/demo.jsonl
python -X utf8 support.py triage --input examples/demo.jsonl --output review.json
```

Örnekte üç politika yanıtı, bir netleştirme isteği, bir bilinmeyen konu ve bir inceleme talebi vardır. Yalnızca `escalate` durumundaki kayıtlar `review_queue` listesine girer (örnekte `SYN-0004`). Gerçek aktarım veya hesap işlemi yapılmaz. `summary` durum ve inceleme sayılarını verir. `records` her satır için parti içindeki sıraya göre kimlik, dil, durum, sabit gerekçe kodu, yalnızca yanıtlanan sorular için politika kimlikleri, inceleme gereksinimi ve aktarım durumunu içerir. Sıra değişirse kimlik eşleşmeleri değişir. Konuşma metni, yanıt ve iletişim bilgileri kayda girmez.

[Bağdaştırıcı biçiminde](docs/adapter.md) 1–1.000 UTF-8 JSONL olayı kullanın. Her satırda tek olay olmalıdır (satır sonu dahil en fazla 16.384 karakter, konuşma metni en fazla 1.000 karakter). Geçersiz girdi varsa dosya oluşturulmaz. Girdi veya dosya hatasında çıkış kodu 2 olur.

## Çıktı

- status: answered, clarify, unknown veya escalate.
- answer / speech_text: onaylı politika alıntısı veya sabit yönlendirme cümlesi.
- citations: politika kimliği, kaynak etiketi, sürüm tarihi ve alıntı.
- action: none veya human_review_required; gerçek aktarım/işlem yapılmaz.
- redaction_count: tanınan kişisel veri örüntüsü sayısı; tam anonimleştirme değildir.
- audio_generated: false (bu sürümde ses üretilmez).

[Kurgusal bilgi tabanı](examples/synthetic-kb.json) yerine yalnız işletmenin denetlenmiş ve kişisel veri içermeyen politika dosyasını verin. Örnek kaynak adresleri geçersiz örnek alan adıdır. Program bunları ziyaret etmez; doğru ve güncel politika girmek kullanıcı sorumluluğudur.

```powershell
python -X utf8 support.py --kb my-approved-kb.json ask "Destek saatleri nedir?" --language tr
```

Hermes/Codex için [skill](skills/asaytech-voice-support/SKILL.md) ve [metin adaptör sözleşmesi](docs/adapter.md) mevcut. Yetkili bir entegrasyon konuşmayı yazıya çevirebilir ve speech_text alanını seslendirebilir; burada bu yetenekler uygulanmadı veya test edilmedi. Mikrofon, telefon, ses, çağrı aktarımı, ödeme ve müşteri CRM erişimi yok.

## Sınırlar

Türkçe sözcük ve kalıp eşleştirmesi sınırlı bir yönlendirme yöntemidir; yeni soru kalıpları, konuşma tanıma hataları, olumsuzluk ve karmaşık istekler kaçırılabilir. Bir eşleşme her sorunun eksiksiz cevabı değildir. Kişisel veri tanıma örüntüleri eksiksiz anonimleştirme veya mevzuat uyumu sağlamaz. Gerçek destek kullanımından önce güvenlik, saklama politikası, kimlik doğrulama, insan aktarımı ve senaryo testleri ayrıca gerekir.

Kaynak ilhamı: [Awesome LLM Apps – Customer Support Voice Agent](https://github.com/Shubhamsaboo/awesome-llm-apps/tree/4e7cb56c5d241f000c744a4cbb7246666c8b5f09/voice_ai_agents/customer_support_voice_agent). ASAYTECH bağımsız ve bağımlılıksız bir uygulama yazdı; kaynak geliştiricilerinin atfı korundu. [NOTICE](NOTICE) · [Apache 2.0](LICENSE) · [English](README.md).
