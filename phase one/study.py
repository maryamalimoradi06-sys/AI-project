"""Private operator console for the 3-minute blind test. Do not show to participants."""
from html import escape
import json
from pathlib import Path
import random
from threading import Timer
import time

from chatbot import Echo

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "study_data.json"
REPORT = ROOT / "results.html"
LABEL = {"b": "ربات", "h": "انسان"}
DURATION = 180
MIN_PARTICIPANTS = 6


def balanced():
    order = list("bbbhhh")
    random.SystemRandom().shuffle(order)
    return order


def load_data():
    if DATA.exists():
        return json.loads(DATA.read_text(encoding="utf-8"))
    return {"plan": balanced(), "trials": []}


def save(data):
    tmp = DATA.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(DATA)
    REPORT.write_text(summary(data["trials"]), encoding="utf-8")


def fraction(a, n):
    return f"{a} از {n} ({100 * a / n:.1f}٪)" if n else "داده‌ای ثبت نشده"


def summary(rows):
    n = len(rows)
    nb = sum(r["actual"] == "b" for r in rows)
    nh = n - nb
    mistakes = [(i, r) for i, r in enumerate(rows, 1) if r["actual"] != r["guess"]]
    fooled = sum(r["actual"] == "b" for _, r in mistakes)

    narrative = [f"از {n} گفت‌وگو، {len(mistakes)} حدس اشتباه ثبت شد."] if n else []
    if not n:
        narrative.append("هیچ داده‌ای از شرکت‌کنندگان ثبت نشده و هنوز نمی‌توان دربارهٔ عملکرد چت‌بات نتیجه گرفت.")
    elif not mistakes:
        narrative.append("در این نمونه هیچ خطای تشخیصی دیده نشد. این مشاهده قابل تعمیم به همهٔ افراد نیست.")
    else:
        for i, r in mistakes:
            why = escape(r["reason"])
            narrative.append(
                f"شرکت‌کنندهٔ {i}، {LABEL[r['actual']]} را {LABEL[r['guess']]} دانست"
                + (f" و دلیل خود را «{why}» عنوان کرد." if why else " و دلیلی ثبت نکرد.")
            )
        narrative.append("این توضیح‌ها گزارش خود افرادند و علت خطا را به‌تنهایی ثابت نمی‌کنند.")

    table_rows = []
    for i, r in enumerate(rows, 1):
        fields = [
            str(i), LABEL[r["actual"]], LABEL[r["guess"]],
            "درست" if r["actual"] == r["guess"] else "اشتباه",
            r["reason"] or "—",
        ]
        table_rows.append("<tr>" + "".join(f"<td>{escape(f)}</td>" for f in fields) + "</tr>")
    for i in range(n + 1, MIN_PARTICIPANTS + 1):
        table_rows.append(f"<tr class='blank'><td>{i}</td><td></td><td></td><td></td><td></td></tr>")

    status = (
        f"هنوز دست‌کم {MIN_PARTICIPANTS} ردیف کامل نداریم ({n} از {MIN_PARTICIPANTS})."
        if n < MIN_PARTICIPANTS else
        f"حداقل نمونه تکمیل شده ({n} شرکت‌کننده)؛ نتایج فقط همین نمونه را توصیف می‌کنند."
    )
    return f"""<!doctype html><html dir="rtl" lang="fa"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>نتیجهٔ آزمایش کور — MINDLAB</title><style>
body{{font:15px/1.9 Tahoma,Vazirmatn,Arial,sans-serif;max-width:900px;margin:32px auto;padding:16px;color:#143444}}
h1{{margin:.2em 0 .4em}} h2{{color:#006d68;margin-top:24px}}
table{{width:100%;border-collapse:collapse;font-size:14px;margin-top:12px}}
th,td{{padding:8px;border-bottom:1px solid #acc7c9;text-align:right;overflow-wrap:anywhere}}
th{{background:#e5f4f1;color:#006d68}} tr.blank td{{height:24px;color:#999}}
.metrics{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:16px 0}}
.card{{background:#f4faf9;border:1px solid #cde4e1;border-radius:8px;padding:10px 12px}}
.card b{{display:block;color:#006d68;font-size:13px}}
@media print{{body{{font-size:11pt;margin:0}}}}
</style></head><body>
<small>MINDLAB • هفتهٔ اول • آزمایش کور ۳ دقیقه‌ای</small>
<h1>جدول و جمع‌بندی نتایج آزمایش کور</h1>
<p>{status}</p>
<table><thead><tr><th>کد</th><th>طرف واقعی</th><th>حدس شرکت‌کننده</th><th>تشخیص</th><th>نشانه یا دلیل گزارش‌شده</th></tr></thead>
<tbody>{''.join(table_rows)}</tbody></table>
<h2>شاخص‌های تفکیک‌شده</h2>
<div class="metrics">
  <div class="card"><b>درستی کل حدس‌ها</b>{fraction(n - len(mistakes), n)}</div>
  <div class="card"><b>نرخ فریب (ربات را انسان دانستند)</b>{fraction(fooled, nb)}</div>
  <div class="card"><b>خطای معکوس (انسان را ربات دانستند)</b>{fraction(len(mistakes) - fooled, nh)}</div>
</div>
<h2>پاراگراف تحلیلی مشاهدات</h2>
<p>{' '.join(narrative)}</p>
<small>یادآوری روش‌شناختی: مخرج نرخ فریب تنها نوبت‌های ربات است. تشخیص طرف گفت‌وگو معادل سنجش درک معنایی نیست.</small>
</body></html>"""


def conduct(role, use_typos=True):
    print(f"\n[ویژهٔ مجری] طرف گفت‌وگو برای این نوبت: «{LABEL[role]}»")
    if role == "b":
        print("پیام داور را وارد کنید، پس از مکث پیشنهادی پاسخ را عیناً بفرستید.")
    else:
        print("هم‌گروهی پنهان از همان کانال متنی پاسخ دهد؛ ترمینال فقط ۱۸۰ ثانیه را می‌سنجد.")
    if input("برای شروع تایمر Enter بزنید (لغو با q) > ").strip().lower() == "q":
        return None

    bot = Echo()
    exchanged = False
    until = time.monotonic() + DURATION
    end_msg = (
        "\n[پایان ۱۸۰ ثانیه — مکالمه را متوقف و Enter بزنید]"
        if role == "b" else
        "\n[پایان ۱۸۰ ثانیه — مکالمه را متوقف کنید]"
    )
    alarm = Timer(DURATION, lambda: print(end_msg, flush=True))
    alarm.daemon = True
    alarm.start()
    try:
        if role == "b":
            while time.monotonic() < until:
                msg = input("پیام داور > ")
                if time.monotonic() >= until:
                    break
                if msg.strip():
                    sent, corr, delay = bot.deliver(msg, typo_prob=0.18 if use_typos else 0.0)
                    print(f"  [مکث پیشنهادی: {delay} ثانیه]")
                    print(f"  پاسخ ربات > {sent}")
                    if corr:
                        print(f"  اصلاح فوری (۰.۷ ثانیه بعد) > {corr}")
                    exchanged = True
        else:
            alarm.join()
            exchanged = True
    finally:
        alarm.cancel()

    if not exchanged:
        print("پیامی ردوبدل نشد؛ این نوبت ثبت نشد.")
        return None

    guess = ""
    while guess not in LABEL:
        guess = input("حدس داور (انسان h / ربات b / حذف نوبت q) > ").strip().lower()
        if guess == "q":
            return None
    reason = input("دلیل کوتاه و بدون نام (در صورت تمایل داور) > ").strip()
    return {"actual": role, "guess": guess, "reason": reason}


def main():
    data = load_data()
    while True:
        n = len(data["trials"])
        print(f"\n=== کنسول مجری | نوبت‌های ثبت‌شده: {n} (حداقل هدف: {MIN_PARTICIPANTS}) ===")
        action = input("نوبت تازه [n] | ساخت/به‌روزرسانی گزارش [r] | خروج [q] > ").strip().lower()
        if action == "q":
            return
        if action == "r":
            save(data)
            print("گزارش ساخته شد:", REPORT)
            continue
        if action != "n":
            continue
        if n == len(data["plan"]):
            data["plan"].extend(balanced())
        save(data)
        record = conduct(data["plan"][n])
        if record:
            data["trials"].append(record)
            save(data)
            print("نوبت ثبت و گزارش به‌روزرسانی شد:", REPORT)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nخروج. نوبت ناتمام در نتایج ذخیره نشد.")