"""Persian rule-based ELIZA chatbot for MINDLAB Week 1 (pure standard library)."""
from collections import deque
import random
import re
import time
import unicodedata


def clean(text):
    text = unicodedata.normalize("NFKC", text)
    text = text.translate(str.maketrans("يكىة", "یکیه"))
    text = re.sub(r"[\u064b-\u065fـ]", "", text)
    text = re.sub(r"[^\w\s\u200c]", " ", text)
    return " ".join(text.replace("\u200c", " ").casefold().split())


PHRASE_REFLECTIONS = (("می خوام", "می خوای"), ("خسته ام", "خسته ای"))
WORD_REFLECTIONS = {
    "من": "تو", "خودم": "خودت", "هستم": "هستی", "دارم": "داری",
    "میخوام": "میخوای", "کردم": "کردی", "شدم": "شدی", "مادرم": "مادرت",
    "پدرم": "پدرت", "دوستم": "دوستت", "استادم": "استادت", "نگرانم": "نگرانی",
}

# Order defines priority when multiple patterns match.
RULES = [
    (r"(?:دوستم|رفیقم|برادرم|خواهرم|همکلاسیم|اون).*(?:امتحان|آزمون|پروژه)|"
     r"(?:امتحان|آزمون|پروژه).*(?:دوستم|رفیقم|خودم نیست|مال من نیست)",
     "امتحان دوستت",
     ("آها ببخشید، پس امتحان برای خودت نیست! چطوری می‌خوای به دوستت کمک کنی؟",
      "فهمیدم، امتحان دوستته. خودش خیلی استرس داره؟")),
    (r"امتحان|آزمون|کنکور|نمره", "امتحان",
     ("بیشتر نگران نتیجه‌ای یا خودِ امتحان؟",
      "برای کدوم درسه؟",
      "تا امتحانت چقدر وقت مونده؟")),
    (r"دانشگاه|استاد|کلاس|پروژه|تمرین", "درس و دانشگاه",
     ("سخت‌ترین بخشش برات چیه؟",
      "خودت ترجیح می‌دی از کجا شروع کنی؟",
      "این ترم فشار درس‌ها واقعاً زیاد شده، نه؟")),
    (r"دوستم|رفیق|دوستام|همکلاسی", "دوستات",
     ("آخرین بار که با هم حرف زدید چی شد؟",
      "فکر می‌کنی اون چه برداشتی داشته؟")),
    (r"خانواده|مامان|بابا|برادر|خواهر|پدرم|مادرم", "خانواده",
     ("توی خانواده با کی راحت‌تر حرف می‌زنی؟",
      "دلت می‌خواست دقیقاً چی بهشون بگی؟")),
    (r"خواب|خسته|انرژی|کلافه|بی حوصله", "استراحت",
     ("معمولاً چی خستگیت رو کم می‌کنه؟",
      "این چند روز اصلاً فرصت استراحت داشتی؟",
      "منم این هفته کم خوابیدم، واقعاً آدم کم میاره.")),
    (r"فیلم|سریال|کتاب|بازی|آهنگ|موسیقی", "سرگرمی",
     ("آخرین چیزی که حسابی باهاش حال کردی چی بود؟",
      "بیشتر کدوم سبکش رو دنبال می‌کنی؟")),
    (r"خوشحال|عالی|موفق|ذوق", "خبر خوب",
     ("چه خوب! کدوم بخشش بیشتر بهت چسبید؟",
      "به کی زودتر از همه گفتی؟")),
    (r"غمگین|ناراحت|استرس|تنها|نگران|عصبانی|ترس", "حالت",
     ("از کی این حس اومده سراغت؟",
      "دقیقاً چی بیشتر از همه ذهنت رو درگیر کرده؟")),
]

GENERIC = (
    "می‌شه یه مثال بزنی؟",
    "اوهوم، بعدش چی شد؟",
    "از کدوم بخشش برام می‌گی؟",
    "خودت چه برداشتی ازش داری؟",
)


class Echo:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.name = ""
        self.topics = deque(maxlen=3)
        self.last = ""
        self.recent = deque(maxlen=2)
        self.turn = 0

    def choose(self, choices):
        unused = [c for c in choices if c not in self.recent]
        answer = self.rng.choice(unused or choices)
        self.recent.append(answer)
        return answer

    def reflect(self, fragment):
        for src, dst in PHRASE_REFLECTIONS:
            fragment = fragment.replace(src, dst)
        return " ".join(WORD_REFLECTIONS.get(w, w) for w in fragment.split())

    def estimate_delay(self, text):
        raw = len(text) * 0.045 + self.rng.uniform(-0.25, 0.45)
        return round(min(3.4, max(1.0, raw)), 1)

    def maybe_typo(self, text, prob=0.18):
        if self.rng.random() >= prob:
            return text, None
        words = text.split()
        idxs = [i for i, w in enumerate(words) if len(w) >= 5 and re.fullmatch(r"[آ-ی]+", w)]
        self.rng.shuffle(idxs)
        for idx in idxs:
            orig = words[idx]
            positions = [p for p in range(1, len(orig) - 2) if orig[p] != orig[p + 1]]
            if positions:
                p = self.rng.choice(positions)
                words[idx] = orig[:p] + orig[p + 1] + orig[p] + orig[p + 2:]
                return " ".join(words), f"*{orig}"
        return text, None

    def reply(self, raw):
        text = clean(raw)
        if not text:
            return "پیامت نیومد، یه بار دیگه می‌فرستی؟"
        if text in ("فراموش کن", "همه چی رو پاک کن"):
            self.__init__(self.rng.getrandbits(64))
            return "باشه، از اول شروع کنیم."
        self.turn += 1
        repeated = self.last == text
        self.last = text

        if re.search(r"اسم(?:م| من) (?:چی|یاد|رو یاد|را یاد)|یادته اسم", text):
            return f"گفتی اسمت {self.name} بود." if self.name else "هنوز اسمت رو بهم نگفتی."
        if re.search(r"چی گفتیم|در مورد چی|درباره چی|موضوع قبلی|چی حرف", text):
            return ("از " + " و ".join(self.topics) + " حرف زدیم."
                    if self.topics else "هنوز موضوع خاصی باز نکردیم.")
        name = re.search(r"(?:^| )(?:اسمم|اسم من|صدام کن) ([آ-ی]{2,20})(?: |$)", text)
        if name and name[1] not in ("رو", "را", "چیه", "چی", "بگو", "یادت", "نیست"):
            cand = name[1]
            if cand.endswith("ست") and len(cand) > 4 and cand[-3] in "او":
                cand = cand[:-2]
            self.name = cand
            return f"خوشبختم {self.name}، امروزت چطور گذشت؟"
        if repeated:
            return self.choose(("اینو دوباره گفتی، کجاش رو جا انداختم؟",
                                "بذار جور دیگه‌ای بپرسم، منظورت دقیقاً چیه؟"))
        if re.search(r"اسمت چیه|اسم تو|چی صدات کنم|کی هستی", text):
            return self.choose(("الان نباید اسممو بگم، قانون آزمایش همینه :)",
                                "آخر سه دقیقه می‌گم، الان لو بدم آزمایش خراب می‌شه!"))
        if re.search(r"ربات|هوش مصنوعی|ماشینی|انسانی|آدمی", text):
            return self.choose(("هاها چرا این حسو کردی؟ لحنم عجیبه؟",
                                "اگه ربات بودم که الان اینقدر خوابم نمی‌اومد! چی شکت رو برد؟",
                                "چه جوابی بدم که قانعت کنه؟"))
        if re.search(r"خداحافظ|خدانگهدار|فعلا$|بدرود", text):
            return "فعلاً، ممنون که وقت گذاشتی."
        if re.search(r"(?:ناراحت|نگران|خسته|عصبانی) نیستم|استرس ندارم|ترس ندارم", text):
            return "خوبه پس؛ خودت الان حالت رو چطور توصیف می‌کنی؟"
        if re.search(r"(?:خوشحال|خوب) نیستم|حالم بده", text):
            return "ای بابا، چی باعث شده این‌طور حس کنی؟"

        for pattern, topic, prompts in RULES:
            if re.search(pattern, text):
                if topic in self.topics:
                    self.topics.remove(topic)
                self.topics.append(topic)
                return self.choose(prompts)

        if re.search(r"^(سلام|درود|هی)( |$)|خوبی|چطوری|چه خبر", text):
            prefix = f"سلام {self.name}، " if self.name else "سلام، "
            return prefix + self.choose(("امروز چه خبر؟", "روزت چطور بوده؟", "اوضاعت چطوره؟"))
        if text in ("نه", "آره", "اره", "شاید", "بله", "نمی دونم", "نمیدونم", "اوکی", "باشه"):
            return self.choose(("چی باعث شد اینو بگی؟", "یکم بیشتر بازش می‌کنی؟"))
        if re.search(r"ممنون|مرسی|دمت گرم", text):
            return "خواهش می‌کنم. دیگه چه خبر؟"
        wish = re.search(r"(?:می خوام|میخوام|دلم می خواد|دوست دارم) (.{2,65})$", text)
        if wish:
            return f"چی باعث شده «{self.reflect(wish[1])}» برات انقدر مهم باشه؟"
        think = re.search(r"فکر می ?کنم (.{2,65})$", text)
        if think:
            return f"چرا فکر می‌کنی {self.reflect(think[1])}؟ احتمال دیگه‌ای هم هست؟"
        if self.topics and self.turn % 3 == 0:
            return f"راستی این به بحث «{self.topics[-1]}» هم ربط داره؟"
        return self.choose(GENERIC)

    def deliver(self, raw, typo_prob=0.18):
        base = self.reply(raw)
        sent, correction = self.maybe_typo(base, prob=typo_prob)
        return sent, correction, self.estimate_delay(base)


if __name__ == "__main__":
    bot = Echo()
    print("گفت‌وگوی ۳ دقیقه‌ای | برای خروج /exit را بزنید.")
    while True:
        try:
            line = input("شما > ")
        except (KeyboardInterrupt, EOFError):
            break
        if line.strip() == "/exit":
            break
        sent, correction, delay = bot.deliver(line)
        print("... در حال تایپ ...", end="\r", flush=True)
        time.sleep(delay)
        print(" " * 24, end="\r", flush=True)
        print("طرف مقابل >", sent)
        if correction:
            time.sleep(0.7)
            print("طرف مقابل >", correction)