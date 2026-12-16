# Yeni veri seti ekleme kılavuzu

Araca yeni bir veri seti eklemek için kod yazılmaz. Gereken tek şey bir **veri seti tanım dosyası** (YAML): veri dosyası, etiket sütunu, bölme biçimi ve kısıt seviyeleri bu dosyada tanımlanır. Bu kılavuz, aracın kendi geliştirilmesine katılmamış bir NetFlow veri seti (NF-UNSW-NB15-v2) için yapılan uygulamayı örnek alır. O veri seti yalnız bu yolla, kod değiştirmeden eklenmiştir.

## 1. Adımlar

1. Veriyi `data/raw/<veri_seti>/` altına koyun (CSV).
2. `configs/datasets/<veri_seti>.yaml` dosyasını yazın (Bölüm 2).
3. Dosyayı doğrulayın:

   ```powershell
   ncaudit denetle configs\datasets\<veri_seti>.yaml
   ```

   Komut şemayı denetler, seviyeleri gerçek sütunlara bağlar ve **temiz test verisinin her seviyede geçerlilik oranını** yazar. Temiz veride %100'e yakın geçerlilik beklenir: temiz veride sık bozulan bir kural ya yanlış yazılmıştır ya da veride gerçekten sağlanmıyordur. Şema hataları, hatanın YAML dosyasındaki yeriyle birlikte raporlanır.
4. Bir deney dosyası yazın (Bölüm 4) ve çalıştırın:

   ```powershell
   ncaudit deney configs\experiments\<deney>.yaml --out results
   ncaudit rapor results\<deney>
   ```

## 2. Veri seti tanım dosyası

```yaml
schema_version: 1

dataset:
  name: nf_unsw_nb15_v2
  files: [data/raw/nf_unsw_nb15_v2/NF-UNSW-NB15-v2.csv]   # bir ya da birden çok CSV (alt alta birleştirilir)
  label: Label              # etiket sütunu
  positive: 1               # saldırı sınıfının değeri
  exclude: [IPV4_SRC_ADDR, IPV4_DST_ADDR, L4_SRC_PORT, L4_DST_PORT, Attack]   # model girdisi olmayan sütunlar
  categorical: []           # one-hot kodlanacak sütunlar (ör. proto, service, state)
  deduplicate: false        # birebir kopya satırlar silinsin mi
  split: {method: stratified, test_size: 0.3, val_size: 0.0, seed: 42}   # ya da method: by_index (hazır bölme)

params: {beta: 2}           # kurallarda {beta} olarak kullanılabilen sabitler (deneyde ızgara ile taranabilir)

features:
  defaults: {type: auto}    # tamsayı/ondalık tipi train verisinden çıkarılır; istenirse sütun sütun yazılır

levels:
  K0:
    mutable: ['*']          # kısıtsız: bütün sütunlar
    bounds: data            # sınırlar yalnız train verisinden (test verisi hiçbir sınıra girmez)
  K1:
    mutable: [IN_BYTES, IN_PKTS, FLOW_DURATION_MILLISECONDS, DURATION_IN]
    increase_only: [IN_BYTES, IN_PKTS, FLOW_DURATION_MILLISECONDS, DURATION_IN]
    bounds: data
  K1_iliskili:
    extends: K1             # K1'in her şeyini alır, üstüne ekler
    enforce_types: true     # tamsayı sütunlar tamsayı kalır
    relations:              # denetleyicinin sınadığı kurallar
      - name: sure_ic_ice
        expr: "DURATION_IN <= FLOW_DURATION_MILLISECONDS"
      - name: paket_boyu_ust
        expr: "IN_PKTS == 0 or IN_BYTES <= 1508 * IN_PKTS"
    derived:                # onarım: saldırının her adımından sonra sırayla uygulanır
      - target: FLOW_DURATION_MILLISECONDS
        expr: "max(FLOW_DURATION_MILLISECONDS, DURATION_IN)"
```

## 3. Seviye anahtarları

| Anahtar | Anlamı |
|---|---|
| `mutable` | Saldırı sonrası değeri değişebilecek sütunlar. Listede olmayan her sütun değişmemelidir; denetleyici bunu sınar. `'*'` hepsi demektir. |
| `perturb` | Saldırının doğrudan değiştirdiği sütunlar (varsayılan: `mutable`). `mutable` olup `perturb` olmayan sütunlar yalnız onarımla, yani türetilerek değişir (ör. oran sütunları). |
| `increase_only` | Yalnızca artırılabilir sütunlar. Saldırgan kendi trafiğine ekleme yapabilir, çıkaramaz. |
| `bounds` | `data` (train en küçük ve en büyük değeri), `table` (özellik tablosundan) ya da `none`. |
| `enforce_types` | Tamsayı sütunları tamsayıya yuvarlar ve denetler. |
| `relations` | Denetleyicinin sınadığı kurallar. Eşitliklerde `rtol` ve `atol` ile tolerans verilebilir. |
| `derived` | Onarım adımları, `target: sütun` ve `expr: ifade` biçiminde. Sırayla uygulanır; her adım öncekilerin sonucunu görür. |
| `extends` | Başka bir seviyeyi temel alır. `add_relations` ve `add_derived` ile ekleme yapılır. |
| `foreach` | Bir kuralı birden çok sütun için şablonla yazar: `foreach: {c: [a, b]}`, `name: "butce_{c}"`, `expr: "{c} <= {beta} * orig({c})"`. |

**İfade dili.** Aritmetik (`+ - * / **`), karşılaştırma, `and`, `or` ve `not` kullanılabilir. Fonksiyonlar: `floor`, `ceil`, `abs`, `log`, `round_half_up`, `min`, `max`, `safe_div(a, b, yedek)`, `where(koşul, a, b)`, `sum('desen*')` (adı desene uyan sütunların toplamı) ve `orig(sütun)` (saldırı öncesi değer). Kategorik sütunlarda eşitlik yazılabilir: `proto == 'tcp'`. İfadeler güvenli bir ayrıştırıcıyla okunur; `eval` kullanılmaz. Aynı ifade hem NumPy'de (denetim) hem PyTorch'ta (türevlenebilir onarım) çalışır.

## 4. Deney dosyası

```yaml
name: nf_ornek
dataset: configs/datasets/nf_unsw_nb15_v2.yaml
split_seeds: [1, 2, 3, 4, 5]          # tekrarlar: her tohum ayrı bölme + ayrı eğitim
models: [mlp, cnn, xgb]               # xgb gradyansızdır; aktarımla (transfer) saldırılır
attack: {type: pgd, eps: 0.15, steps: 50, restarts: 5, max_samples: 5000}   # type: pgd ya da fgsm
levels:
  K0: {mode: duz}
  K1: {mode: duz}
  K1_iliskili: {mode: turevli}        # turevli: gradyan onarımın etkisini görür
transfer: {source: mlp, targets: [cnn, xgb]}
params_grid: {beta: [1.5, 2, 5]}      # isteğe bağlı: params değerlerini tara
```

## 5. İyi kural yazmak için

- **Kural veride gerçekten sağlanmalı.** Bir ilişkiyi yazmadan önce temiz train verisinde sağlanma oranını ölçün (`ncaudit denetle`). Bu oran %100 değilse kuralın tanımını gözden geçirin ya da tolerans verin; temiz verinin bozduğu bir kural, saldırının başarısını yapay olarak düşürür.
- **Türetilmiş sütunları onarımla hesaplayın.** Başka sütunlardan hesaplanan bir sütunu (ör. ortalama paket boyu) `perturb` listesine koymayın. `mutable` listesine koyup `derived` adımıyla hesaplayın, `relations` içinde de eşitliğini yazın. Eşitlik yazılmazsa, temel sütunu değiştirip türetilmiş sütunu eski hâlinde bırakan örnekler geçerli sayılır.
- **Eşitsizlikler için iki yol vardır.** Ya bir `derived` adımıyla onarırsınız (ör. `max(...)`) ya da kuralı yalnız denetimde bırakırsınız. İkinci durumda saldırının bu kuralı gözetmesi için deney dosyasında `penalty` (ihlal cezası) verilebilir.
- **Sınırlar yalnız train verisinden alınır** (`bounds: data`). Test verisi hiçbir sınıra, sabite ya da eşiğe girmez.

## 6. Sınırlar

- Araç özellik uzayında çalışır ve gerçek ağ paketi üretmez. Özellik uzayında geçerli bir örnek, gerçek trafikte üretilebilir olmak zorunda değildir.
- Kuralların alan bilgisine uygunluğu kullanıcının sorumluluğundadır. Araç yazılan kuralları uygular ve denetler, ancak eksik bir kuralı kendiliğinden bulamaz.
