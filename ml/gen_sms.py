"""Synthetic Kazakh/Russian SMS generator for CyberQalqan.
Every template has an id; train/test are split BY TEMPLATE so the test set
contains phrasings the model never saw. Label 1 = fraud/phishing, 0 = legitimate."""
import random, csv
R = random.Random(42)

BANKS = ["Kaspi", "Halyk", "BCC", "Jusan", "Freedom", "Forte", "Home Credit", "Bereke"]
OFFICIAL = {"Kaspi": "kaspi.kz", "Halyk": "halykbank.kz", "BCC": "bcc.kz", "Jusan": "jusan.kz",
            "Freedom": "freedombank.kz", "Forte": "forte.kz", "Home Credit": "homecredit.kz", "Bereke": "berekebank.kz"}
BAD_TLD = ["xyz", "top", "click", "site", "online", "icu", "shop", "live", "info", "cfd", "sbs", "kz-pay.com", "ru"]
WORDS = ["bonus", "pay", "secure", "verify", "login", "gift", "prize", "support", "kz", "card", "help", "check", "online", "cash"]
NAMES_KK = ["Айгерім", "Ерлан", "Асқар", "Мадина", "Нұрлан", "Әсел", "Дәулет", "Жанар"]
NAMES_RU = ["Анна", "Сергей", "Олег", "Марина", "Алексей", "Дина", "Ирина", "Тимур"]
SHOPS = ["Magnum", "Small", "Sulpak", "Technodom", "Arbuz", "Wolt", "Glovo", "Meloman", "Galmart"]

def amt(): return f"{R.choice([500,1200,2500,3500,5000,7800,12000,15000,25000,50000,75000,100000,150000]):,}".replace(",", " ")
def code(): return f"{R.randint(1000,999999)}"
def phone(): return f"+7 7{R.randint(0,9)}{R.randint(0,9)} {R.randint(100,999)} {R.randint(10,99)} {R.randint(10,99)}"
def bad_url(bank=None):
    b = (bank or R.choice(BANKS)).lower().replace(" ", "")
    pat = R.choice(["{b}-{w}.{t}", "{w}-{b}.{t}", "{b}{w}.{t}", "{b}.{w}-{t}.com", "{w}.{b}-kz.{t}", "{b}-kz-{w}.{t}", "bit.ly/{r}", "{b}.kz.{w}.{t}"])
    u = pat.format(b=b, w=R.choice(WORDS), t=R.choice(BAD_TLD), r="".join(R.choice("abcdefghijkmnpqrstuvwxyz23456789") for _ in range(6)))
    return R.choice(["http://", "https://", ""]) + u + R.choice(["", "/login", "/bonus", "/?id=" + code(), "/verify"])
def good_url(bank): return R.choice(["https://", ""]) + OFFICIAL[bank] + R.choice(["", "/app", "/promo", "/help"])

# ---------- FRAUD templates (label 1) ----------
F = [
 # kk
 lambda b: f"{b}: Сізге {amt()} ₸ бонус есептелді! 24 сағат ішінде алыңыз: {bad_url(b)}",
 lambda b: f"{b}Bank: Картаңыз бұғатталды. Растау үшін өтіңіз: {bad_url(b)}",
 lambda b: f"Құрметті клиент! {b} есепшотыңызда күдікті операция. Тоқтату үшін SMS-кодты операторға айтыңыз: {phone()}",
 lambda b: f"eGov: ЭЦҚ мерзімі бітті. Жаңарту үшін қосымшаны орнатыңыз: {bad_url('egov')}",
 lambda b: f"Kazpost: сәлемдемеңіз кідіртілді. Жеткізу ақысын {amt()} ₸ төлеңіз: {bad_url('kazpost')}",
 lambda b: f"Анашым, бұл менің жаңа нөмірім. Шұғыл {amt()} ₸ керек, мына картаға салшы, кейін түсіндіремін",
 lambda b: f"Сіз ұтыс ойынында iPhone 17 ұтып алдыңыз! Сыйлықты алу үшін: {bad_url()}",
 lambda b: f"OLX: сатып алушы тауар үшін {amt()} ₸ төледі. Ақшаны алу үшін карта деректерін енгізіңіз: {bad_url('olx')}",
 lambda b: f"Инвестиция: айына 300% табыс! Тек бүгін {amt()} ₸ салыңыз, жеке менеджер: {phone()}",
 lambda b: f"{b}: Қауіпсіздік қызметі. Ақшаңызды сақтау үшін қауіпсіз шотқа аударыңыз, қазір қоңырау шаламыз",
 lambda b: f"Сізге {amt()} ₸ мемлекеттік төлем бөлінді. Алу үшін тіркеліңіз: {bad_url('gov')}",
 lambda b: f"{b}: Кредит мақұлданды {amt()} ₸! Ақшаны алу үшін {bad_url(b)} сілтемесіне өтіп, кодты енгізіңіз",
 # ru
 lambda b: f"{b}: Вам начислен бонус {amt()} ₸! Заберите в течение 24 часов: {bad_url(b)}",
 lambda b: f"{b}: Ваша карта заблокирована. Для разблокировки перейдите: {bad_url(b)}",
 lambda b: f"Служба безопасности {b}. Зафиксирована подозрительная операция. Назовите код из SMS оператору {phone()}",
 lambda b: f"egov: срок вашей ЭЦП истёк. Установите приложение для продления: {bad_url('egov')}",
 lambda b: f"Казпочта: посылка задержана. Оплатите доставку {amt()} ₸: {bad_url('post')}",
 lambda b: f"Мама, это мой новый номер, срочно скинь {amt()} ₸ на эту карту, потом объясню",
 lambda b: f"Поздравляем! Вы выиграли приз. Для получения перейдите по ссылке {bad_url()}",
 lambda b: f"OLX Доставка: покупатель оплатил {amt()} ₸. Получите деньги, введя данные карты: {bad_url('olx')}",
 lambda b: f"Инвестиции с доходом 300% в месяц! Вложите {amt()} ₸ сегодня, ваш менеджер: {phone()}",
 lambda b: f"{b}: Для защиты средств переведите деньги на безопасный счёт. Сотрудник свяжется с вами",
 lambda b: f"Вам положена компенсация {amt()} ₸ от государства. Оформите на {bad_url('gov')}",
 lambda b: f"{b}: Одобрен кредит {amt()} ₸. Подтвердите получение по ссылке {bad_url(b)} и введите код",
]
# ---------- LEGIT templates (label 0) ----------
L = [
 # kk
 lambda b: f"{b}: Төлем {amt()} ₸, {R.choice(SHOPS)}. Қолжетімді: {amt()} ₸",
 lambda b: f"{b}: Растау коды {code()}. Кодты ешкімге айтпаңыз, банк қызметкері де сұрамайды",
 lambda b: f"{b}: Шотыңызға {amt()} ₸ түсті. Жіберуші: {R.choice(NAMES_KK)}",
 lambda b: f"eGov: Сіздің өтінішіңіз қабылданды. Мәртебесін egov.kz сайтынан тексеріңіз",
 lambda b: f"Kazpost: сәлемдемеңіз бөлімшеге келді. Төлқұжатпен келіп алыңыз",
 lambda b: f"{R.choice(NAMES_KK)}, ертең сағат {R.randint(9,18)}:00-де кездесеміз ғой?",
 lambda b: f"Анашым, бүгін кешігемін, сабақтан кейін үйірмеге барамын",
 lambda b: f"Емханаға жазылуыңыз {R.randint(1,28)}.12 сағат {R.randint(8,17)}:30. Бас тарту үшін 1414",
 lambda b: f"{b}: {R.choice(SHOPS)} дүкенінде {R.randint(5,30)}% кэшбэк! Толығырақ {b} қосымшасында",
 lambda b: f"{b}: Кредит бойынша келесі төлем {R.randint(1,28)}.12, сомасы {amt()} ₸",
 lambda b: f"Сіздің тапсырысыңыз #{code()} жолда. Курьер {phone()} хабарласады",
 lambda b: f"{b}: Жаңа құрылғыдан кіру. Бұл сіз болмасаңыз, қосымшада құпиясөзді ауыстырыңыз",
 # ru
 lambda b: f"{b}: Покупка {amt()} ₸, {R.choice(SHOPS)}. Доступно: {amt()} ₸",
 lambda b: f"{b}: Код подтверждения {code()}. Никому не сообщайте код, даже сотрудникам банка",
 lambda b: f"{b}: Зачисление {amt()} ₸ от {R.choice(NAMES_RU)}",
 lambda b: f"egov.kz: Ваша заявка принята. Статус можно проверить в личном кабинете",
 lambda b: f"Казпочта: посылка прибыла в отделение. Получите с удостоверением личности",
 lambda b: f"{R.choice(NAMES_RU)}, встречаемся завтра в {R.randint(9,18)}:00?",
 lambda b: f"Мам, сегодня задержусь, после уроков пойду на секцию",
 lambda b: f"Вы записаны к врачу на {R.randint(1,28)}.12 в {R.randint(8,17)}:30. Для отмены звоните 1414",
 lambda b: f"{b}: Кэшбэк {R.randint(5,30)}% в {R.choice(SHOPS)}! Подробнее в приложении {b}",
 lambda b: f"{b}: Очередной платёж по кредиту {R.randint(1,28)}.12, сумма {amt()} ₸",
 lambda b: f"Ваш заказ #{code()} в пути. Курьер позвонит с номера {phone()}",
 lambda b: f"{b}: Вход с нового устройства. Если это не вы, смените пароль в приложении",
 lambda b: f"{b}: Акция! Подробности на официальном сайте {good_url(b)}",
 lambda b: f"{b}: Оплата в рассрочку одобрена. Детали в приложении {b}",
]

def build(n_per_template=60):
    rows = []
    for lab, T, pref in ((1, F, "F"), (0, L, "L")):
        for i, t in enumerate(T):
            seen = set()
            for _ in range(n_per_template * 3):
                if len(seen) >= n_per_template: break
                s = t(R.choice(BANKS))
                if s not in seen:
                    seen.add(s); rows.append((s, lab, f"{pref}{i}"))
    return rows

if __name__ == "__main__":
    rows = build()
    with open("data/sms_kkru_synth.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["text", "label", "template"]); w.writerows(rows)
    print(len(rows), "rows;", sum(r[1] for r in rows), "fraud")
