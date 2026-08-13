# سپاس و یادکرد — Attribution

## پاسبان / Pasban

هر واژه و هر برابر پارسی در سالسی، کار **[پاسبان](https://pasbans.ir)** است.

پاسبان یک کار مردمی برای نگهبانی از زبان پارسی است: گنجینه‌ای از بیش از بیست
هزار وام‌واژه با برابرهای پارسی‌شان، همراه با معناها و حوزه‌ها. سال‌ها زمان
برده و دستاورد آن‌هاست، نه ما.

- تارنما: <https://pasbans.ir>
- دادگان: <https://github.com/keyaruga33/pasban_db>
- تلگرام: <https://t.me/PasbanParsi> — بات: <https://t.me/PasBaanBot>
- اینستاگرام: <https://instagram.com/PasbansParsi>

آنچه سالسی افزوده، تنها **راهِ به‌کارگیری** آن داده است: موتوری که صرف فارسی را
می‌فهمد، لایه‌های محافظت برای دست‌نخوردن اصطلاح‌های تخصصی، و اسکیلی که
دستیارهای هوشمند بتوانند با داوری درست به‌کارش ببرند.

اگر سالسی برایتان سودمند بود، سرچشمه‌اش پاسبان است — به آن‌ها سر بزنید،
واژه پیشنهاد دهید و پشتیبانی‌شان کنید.

---

## Everything Persian here is Pasban's work

Every headword and every Persian equivalent in سالسی comes from
**[Pasban](https://pasbans.ir)**, a community project preserving the Persian
language. Their dictionary holds over twenty thousand loanwords with Persian
equivalents and sense annotations. That work is theirs.

What سالسی adds is a *way of using* it: a matcher that understands Persian
morphology, guard layers that keep technical terminology intact, and a skill
that lets AI assistants apply it with judgement.

If this is useful to you, the source of that usefulness is Pasban. Please visit
them, suggest words, and support them.

---

## پروانه و شرط‌هایش — Licence and its conditions

پاسبان دادگانش را زیر **[ODbL v1.0](https://opendatacommons.org/licenses/odbl/1-0/)**
منتشر کرده است. این پروانه بازپخش را مجاز می‌داند و سه شرط می‌گذارد. هر سه در
سالسی رعایت شده‌اند:

| شرط ODbL | چگونه رعایت شده |
|---|---|
| **یادکرد** — سرچشمه باید ذکر شود: `pasban / pasbans.ir` | در `README`، در `SKILL.md`، در فراداده‌های `lexicon.json`، در خروجی `salsi info`، و پای هر آداپتور |
| **هم‌سان‌رسانی** — نسخهٔ اقتباسی باید ODbL باشد | کل `salsi/data/` زیر ODbL v1.0 است ([`salsi/data/LICENSE`](salsi/data/LICENSE)) |
| **گشوده‌ماندن** — هر دادگانِ برخاسته ODbL می‌ماند | در همان پروانه تصریح شده |

نرم‌افزار سالسی زیر **MIT** است؛ داده زیر **ODbL**. این دو جدا هستند و در
[`LICENSE`](LICENSE) صریح آمده.

**متنی که با سالسی می‌نویسید** یک «فرآوردهٔ برخاسته» (Produced Work) است:
تنها یادکرد پاسبان را می‌خواهد، نه هم‌سان‌رسانی. یعنی مقاله یا مستنداتتان
مجبور نیست ODbL شود.

---

Pasban publish their dataset under **ODbL v1.0**, which permits redistribution
under three conditions. All three are met here:

| ODbL condition | How سالسی meets it |
|---|---|
| **Attribute** — cite `pasban / pasbans.ir` | In the README, in `SKILL.md`, in `lexicon.json`'s metadata, in `salsi info` output, and at the foot of every adapter |
| **Share-Alike** — an adapted database must also be ODbL | All of `salsi/data/` is ODbL v1.0 ([`salsi/data/LICENSE`](salsi/data/LICENSE)) |
| **Keep Open** — derived databases stay ODbL | Stated in that same licence file |

The software is **MIT**; the data is **ODbL**. The two are kept separate and
[`LICENSE`](LICENSE) says so explicitly.

**Text you write using سالسی** is a Produced Work: it needs the Pasban
attribution, not the share-alike obligation. Your article or documentation does
not become ODbL.

---

## به‌روزرسانی واژه‌نامه — Updating the lexicon

واژه‌نامه از انتشار رسمی پاسبان ساخته می‌شود، نه از هیچ راه دیگری:

```bash
python3 scripts/fetch_lexicon.py          # تازه‌ترین انتشار پاسبان
python3 scripts/fetch_lexicon.py --tag 1785243692
```

The lexicon is built from Pasban's own release, and from nothing else. Rerun
the script when they publish a new one.

---

## نام — The name

**سالسی** از این بیت فردوسی می‌آید:

> بسی رنج بردم در این **سال سی**
> عجم زنده کردم بدین پارسی

سی سال رنجی که فردوسی برد تا پارسی زنده بماند. این ابزار کار بسیار کوچک‌تری
می‌کند، در همان راه.

**سالسی / salsi** is named for Ferdowsi's couplet: *"I laboured much these
thirty years; I revived the Persians with this Persian."* The name is those
thirty years. This tool does something far smaller, in the same direction.
