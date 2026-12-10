import os
import json
import calendar
import feedparser
from datetime import datetime, timezone, timedelta
from google import genai

# توقيت الأردن (UTC+3)
JORDAN_TZ = timezone(timedelta(hours=3))

RSS_FEEDS = {
    "أخبار العالم والسياسة": "https://feeds.bbci.co.uk/arabic/rss.xml",
    "الرياضة": "https://feeds.bbci.co.uk/sport/rss.xml",
    "الذكاء الاصطناعي والتقنية": "https://techcrunch.com/category/artificial-intelligence/feed/"
}

def get_sleep_start_time():
    now_jo = datetime.now(JORDAN_TZ)
    # تحديد بداية وقت النوم: الساعة 11:00 مساءً (23:00)
    if now_jo.hour >= 23:
        return now_jo.replace(hour=23, minute=0, second=0, microsecond=0)
    else:
        yesterday = now_jo - timedelta(days=1)
        return yesterday.replace(hour=23, minute=0, second=0, microsecond=0)

def fetch_overnight_news(sleep_start):
    collected_news = ""
    found_any = False

    for category, url in RSS_FEEDS.items():
        feed = feedparser.parse(url)
        category_items = []

        for entry in feed.entries[:15]:
            published_struct = entry.get("published_parsed") or entry.get("updated_parsed")
            if published_struct:
                pub_ts = calendar.timegm(published_struct)
                pub_dt_jo = datetime.fromtimestamp(pub_ts, tz=timezone.utc).astimezone(JORDAN_TZ)

                # أخذ الأخبار التي نُشرت بعد الساعة 11:00 مساءً فقط
                if pub_dt_jo >= sleep_start:
                    time_str = pub_dt_jo.strftime("%I:%M %p")
                    summary_text = entry.get("summary", "")[:160]
                    category_items.append(f"- [{time_str}] {entry.title}: {summary_text}")

        collected_news += f"\n--- {category} ---\n"
        if category_items:
            found_any = True
            collected_news += "\n".join(category_items) + "\n"
        else:
            collected_news += "لا توجد أخبار جديدة في هذا القسم منذ الساعة 11:00 مساءً.\n"

    return collected_news, found_any

def run_agent():
    now_jo = datetime.now(JORDAN_TZ)
    sleep_start = get_sleep_start_time()
    raw_news, found_any = fetch_overnight_news(sleep_start)

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    time_range_str = f"من الساعة {sleep_start.strftime('%I:%M %p')} ليلة أمس وحتى {now_jo.strftime('%I:%M %p')} الآن"

    prompt = f"""
    أنت مساعد ذكي مهمتك تلخيص ما فات المستخدم أثناء نومه ({time_range_str} بتوقيت الأردن).
    اقرأ الأخبار التالية التي نُشرت حصراً خلال هذه الفترة، ولخصها باللغة العربية الواضحة والمختصرة.

    قسّم الملخص إلى 3 أقسام:
    1. 🌍 أهم الأحداث العالمية والحروب/السياسة
    2. ⚽ أبرز أخبار الرياضة
    3. 🤖 جديد الذكاء الاصطناعي والتقنية

    تعليمات مهمة:
    - ابدأ بفقرة قصيرة بعنوان "الخلاصة السريعة أثناء نومك".
    - اذكر توقيت الحدث بجانب الخبر إذا كان مهماً.
    - إذا لم تُنشر أخبار مهمة في قسم معين خلال الليل، اذكر بوضوح أنه "لم تُسجل أحداث جديدة خلال فترة نومك".

    الأخبار الخام:
    {raw_news}
    """

    response = client.models.generate_content(
        model="gemini-2.5-flash-lite",
        contents=prompt,
    )

    output_data = {
        "updated_at": f"{now_jo.strftime('%Y-%m-%d %I:%M %p')} (بتوقيت الأردن)",
        "summary": response.text
    }

    with open("briefing.json", "w", encoding="utf-8") as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)
    print("تم تحديث ملخص فترة النوم بنجاح!")

if __name__ == "__main__":
    run_agent()
