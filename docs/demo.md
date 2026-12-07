# demo akışı (5 dakika)

## canlı adres
- site: https://lifeline-web-beryl.vercel.app (erişim kodu: `.env.deploy` içindeki `DEMO_ACCESS_CODE`)
- api: https://lifeline-api.vercel.app (`/health` açık, diğer her şey kod ister)
- canlıda bütçe sınırı $1 (db'deki mesaj maliyetlerinin toplamı), model haiku 5.5.
- deploy otomatik: `main`'e her push vercel'de yeniden deploy eder. site sadece `frontend/` değişince, api sadece backend değişince build alır.

## hazırlık (sunumdan önce, yerelde göstereceksen)
1. `.env` içinde `LLM_PROVIDER=anthropic` ve `LLM_FORCE_CHEAP=true` olsun (haiku 5.5: kaliteli ve çok ucuz). geliştirmede ücretsiz yerel model: `LLM_PROVIDER=ollama`.
   sunumdan önce bir kez: `uv run python -m app.scripts.verify_demo --yes` (smoke + örnek sahne + eval, tek rapor).
2. terminal 1: `uv run fastapi dev`
3. terminal 2: `cd frontend && npm run dev`
4. tarayıcıda http://localhost:3000 aç. eski profil açılırsa "yeni bir hayat kur"a bas.
5. ikinci sekmede http://127.0.0.1:8000/docs açık dursun.

## 1. fikir (30 sn)
- "türkler için hikâye tabanlı ingilizce konuşma oyunu. arkada gizli bir müfredat var."
- "öğrenci sadece oynuyor. sistem hangi kalıpta zorlandığını takip ediyor ve hikâyeyi ona göre yönlendiriyor."

## 2. hayatını kur (45 sn)
- örnek profil: Zeynep, İzmir, hemşire, ev arkadaşıyla yaşıyor, koşu ve yemek, hedef "yabancı hastalarla rahat konuşmak".
- "bölüm iskeletleri hayattan bağımsız. llm bu iskeleti zeynep'in hayatına giydiriyor."

## 3. bir bölüm oyna (2 dk)
- "the new neighbour" bölümünü başlat. sahnenin zeynep'in şehrinde ve işinde geçtiğini göster.
- bilerek türklerin tipik hatalarını yap:
  - `I am living here since three years.`
  - `I am agree, this street is very quiet.`
- karakterin hatayı düzeltmeden, doğru formu kendi cevabında kullandığını göster (implicit correction).
- karar anı gelince amber panelden bir seçim yap.
- bölüm sonunda türkçe geri bildirimi göster.

## 4. kalıp haritası (30 sn)
- ana ekrana dön. `present perfect + since/for` ve `agree` kalıplarının "çalışılmalı" olarak işaretlendiğini göster.
- "sıradaki bölüm sırayla değil, bu zayıf kalıpları çalıştıran bölüm olarak seçildi" (ana ekrandaki gerekçe satırını göster).
- "karakter de, bölümün kendi hedeflerine ek olarak en zayıf 2 kalıbını kullanmana fırsat yaratıyor."

## 5. mühendislik tarafı (1 dk)
- mimari: router → service → repository. bütün llm çağrıları tek bir gateway'den geçiyor.
- karakter cevabı ve analiz paralel çalışıyor, analiz öğrenciyi bekletmiyor.
- her mesajın token sayısı ve maliyeti db'de. sahne maliyeti ekranın sağ üstünde.
- eval: `uv run python -m evals.run_evals`. aynı 20 cümlede üç analizörün sonucu:

  | | regex | llama3 (yerel) | claude haiku 5.5 |
  |---|---|---|---|
  | kalıp recall | %89.5 | %47.4 | %89.5 |
  | doğru/yanlış ayırma | %82.4 | %55.6 | %100 |
  | hata tipi recall | %72.7 | %36.4 | %90.9 |

  "eval olmasa yerel modelin regex'ten bile kötü olduğunu bilemezdik."
- dayanıklılık: llama3 hikâyeyi hiç ilerletmedi; durum makinesine "bir adım en fazla 2 tur" kuralı eklendi, artık her model bölümü bitiriyor.
- ci: her push'ta ruff, pytest ve frontend build çalışıyor.

## olası sorular
- **neden kendi api'n var, supabase'in otomatik api'si yok?** llm, paralel çağrı ve iş mantığı postgrest'te yapılamaz. ayrıca güvenlik tek katmanda kalıyor.
- **maliyet ne kadar?** claude haiku 5.5 ile bir sahne ~$0.0035 (2026-12-07 ölçümü). ekranın sağ üstünde canlı görünüyor. ücretli çağrılarda $2'lık sert bir bütçe sınırı var.
- **halüsinasyon / kalite?** structured output + pydantic doğrulama + eval seti. llm-as-judge sonraki fazda.
