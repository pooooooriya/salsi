# همکاری — Contributing

بیشترین ارزشی که می‌توانید بیفزایید، کد نیست: **فهرست‌های واژه** است. موتور
کارش را می‌کند؛ آنچه کیفیت خروجی را می‌سازد این است که کدام واژه در کدام
فهرست باشد.

The most valuable contribution here is not code — it is the **word lists**. The
engine does its job; what decides the quality of the output is which word sits
in which list.

---

## چهار فهرست و مرزهایشان

### `salsi/data/curated.tsv` — سطح امن

ردیف‌هایی که ابزار اجازه دارد **بدون داوری انسان** جای‌گزین کند.

یک ردیف تازه وقتی اینجا جا دارد که هر سه شرط را داشته باشد:

1. **شناخته‌شده باشد.** فارسی‌زبانِ باسواد بدون فرهنگ لغت می‌فهمدش. اگر باید
   توضیحش دهید، اینجا جایش نیست.
2. **یک معنا داشته باشد.** اگر واژهٔ بیگانه در حوزه‌های مختلف معنای متفاوت
   دارد (مثل `استرس`)، اینجا نیاید — بگذارید ابزار پرچمش کند تا انسان برگزیند.
3. **متن را کوتاه‌تر یا هم‌اندازه کند.** یک واژه که سه واژه شود، معاملهٔ بدی است.

اگر با پاسبان فرق دارد، در ستون یادداشت دلیلش را بنویسید — مثل
`کیبورد ← صفحه‌کلید` که پاسبان `تخته‌مدنگ` می‌دهد.

### `salsi/data/naturalized.txt` — جاافتاده‌ها

وام‌واژه‌هایی که برابر پارسی دارند ولی پیش‌فرض پیشنهاد نمی‌شوند، چون
جای‌گزینی‌شان متن را ناخوانا می‌کند.

مرز: **اگر برابر پارسی‌اش را در روزنامه یا کتاب درسیِ امروز می‌بینید، اینجا
نیاید.** `علم ← دانش` و `مدرسه ← آموزشگاه` هر دو خوب‌اند و باید پیشنهاد شوند.
`کتاب ← نِبیگ` درست است ولی هیچ‌کس نمی‌نویسدش — این یکی اینجا جا دارد.

### `salsi/data/protected/*.txt` — محافظت‌شده‌ها

اصطلاح‌هایی که در هیچ سطحی پیشنهاد نمی‌شوند، حتی `pure`.

مرز: **معنای تعریف‌شده دارند.** `الگوریتم` در نوشتار رایانه‌ای، `دیه` در
نوشتار حقوقی، `متاستاز` در نوشتار پزشکی. عوض کردنشان محتوا را عوض می‌کند، نه
سبک را.

هر پرونده یک حوزه است و با `--domain <نام>` روشن می‌شود. `general.txt` همیشه
روشن است، پس فقط چیزهایی آنجا بگذارید که در **هر** متنی درست‌اند.

حوزهٔ تازه می‌خواهید؟ یک `salsi/data/protected/<نام>.txt` بسازید — خودش
پیدا می‌شود.

### واژه‌نامهٔ اصلی (`lexicon.json`)

دست‌نویس نیست و اینجا ویرایش نمی‌شود: واژگانش کار
[پاسبان](https://pasbans.ir) است. اگر واژه‌ای غایب یا نادرست است، **به خود
پاسبان بگویید** ([@PasbanParsi](https://t.me/PasbanParsi)) — آن‌ها سرچشمه‌اند و
دیگران هم از درست شدنش سود می‌برند.

اگر برابرِ پاسبان درست است ولی برای نوشتار امروز مناسب نیست، جایش در
`curated.tsv` یا `naturalized.txt` است، نه در واژه‌نامه.

---

## گردش کار

```bash
git clone https://github.com/pooooooriya/salsi && cd salsi
pip install -e .

python3 -m unittest discover tests      # باید همه سبز باشند

# پس از دست‌بردن در curated.tsv:
python3 scripts/build_reference.py      # جدول آفلاین اسکیل را هم‌گام کن
```

هر تغییری در فهرست‌ها باید تست‌ها را سبز نگه دارد. مهم‌ترینشان
`test_curated_words_survive_a_real_scan` است: هر ردیف `curated.tsv` باید در
یک جملهٔ واقعی پیدا شود، وگرنه ردیفِ مرده است.

## افزودن تست

هر گزارش ایراد بهتر است با یک تست بیاید. الگویش در `tests/test_salsi.py`
هست: یک واژه‌نامهٔ کوچک ساختگی، یک جمله، و ادعایی دربارهٔ آنچه باید (یا نباید)
پیدا شود.

## سبک کد

بدون وابستگی بیرونی. پایتون ۳٫۱۰ به بالا. کد را مثل کدِ پیرامونش بنویسید.

## اسکیل

`skills/salsi/SKILL.md` دستورالعملِ داوری است، نه سند کاربرد. اگر
دستیارتان اشتباهی می‌کند که قاعده‌اش آنجا نیست، همان قاعده را بیفزایید و یک
نمونهٔ واقعی در `reference/judgement.md` بگذارید.

---

## Contributing in English

Same rules. The three word lists have distinct jobs:

| File | Meaning | Test to apply |
| --- | --- | --- |
| `curated.tsv` | Safe to apply without review | Recognised, single-sensed, not longer |
| `naturalized.txt` | Real loanword, but replacing it hurts readability | Would you see the Persian form in a newspaper today? Then it does *not* belong here |
| `protected/*.txt` | Terminology with a defined meaning | Changing it changes the content, not the style |

`lexicon.json` is not edited here — its words are Pasban's. Report dictionary
problems to [Pasban](https://t.me/PasbanParsi); everyone benefits when they are
fixed at the source.

Run `python3 -m unittest discover tests` before opening a pull request, and
`python3 scripts/build_reference.py` after touching `curated.tsv`.
