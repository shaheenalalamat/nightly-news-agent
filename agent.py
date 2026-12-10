import os
import json
import feedparser
from datetime import datetime
from google import genai

# 1. مصادر الأخبار (تقدر تضيف أو تغير الروابط براحتك)
RSS_FEEDS = {
    "أخبار العالم والسياسة": "https://feeds.bbci.co.uk/arabic/rss.xml",
    "الرياضة": "https://feeds.bbci.co.uk/sport/rss.xml",
    "الذكاء الاصطناعي والتقنية": "https://techcrunch.com/category/artificial-intelligence/feed/"
}

def fetch_latest_news():
    collected_news = ""
    for category, url in RSS_FEEDS.items():
        feed = feedparser.parse(url)
        collected_news += f"\n--- {category} ---\n"
        # جلب أحدث 6 أخبار من كل قسم
        for entry in feed.entries[:6]:
            collected_news += f"- {entry.title}: {entry.get('summary', '')[:150]}\n"
    return collected_news

def run_agent():
    raw_news = fetch_latest_news()
    
    # الاتصال بعقل الـ Agent (Gemini)
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    
    prompt = f"""
    أنت مساعد ذكي مهمتك تجهيز ملخص صباحي سريع ومفيد لشخص استيقظ للتو من النوم.
    اقرأ الأخبار الخام التالية (بالعربية أو الإنجليزية) ولخص أهم الأحداث باللغة العربية الواضحة والمختصرة.
    
    قسّم الملخص إلى 3 أقسام رئيسية:
    1. 🌍 أهم الأحداث العالمية والحروب/السياسة
    2. ⚽ أبرز أخبار الرياضة
    3. 🤖 جديد الذكاء الاصطناعي والتقنية
    
    اجعل كل خبر في سطرين كحد أقصى بنقاط واضحة، وأضف في البداية فقرة قصيرة بعنوان "الخلاصة في 30 ثانية".
    
    الأخبار الخام:
    {raw_news}
    """
    
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )
    
    # حفظ النتيجة في ملف JSON ليقرأه الموقع
    output_data = {
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M UTC"),
        "summary": response.text
    }
    
    with open("briefing.json", "w", encoding="utf-8") as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)
    print("تم تحديث الملخص الصباحي بنجاح!")

if __name__ == "__main__":
    run_agent()