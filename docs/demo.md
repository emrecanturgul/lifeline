# demo akışı (5 dakika)

## hazırlık (sunumdan önce)
1. `.env` içinde `LLM_PROVIDER=anthropic` ve `LLM_FORCE_CHEAP=false` olsun (kalite için güçlü model). anahtar yoksa `LLM_PROVIDER=fake`.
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
- eval: `uv run python -m evals.run_evals`. regex taban çizgisi ile llm analizörünün skorlarını karşılaştır.
- ci: her push'ta ruff, pytest ve frontend build çalışıyor.

## olası sorular
- **neden kendi api'n var, supabase'in otomatik api'si yok?** llm, paralel çağrı ve iş mantığı postgrest'te yapılamaz. ayrıca güvenlik tek katmanda kalıyor.
- **maliyet ne kadar?** her sahnenin gerçek maliyeti ekranın sağ üstünde canlı görünüyor. (henüz gerçek api ile ölçülmedi; ilk gerçek çalıştırmada buraya yaz.)
- **halüsinasyon / kalite?** structured output + pydantic doğrulama + eval seti. llm-as-judge sonraki fazda.
