# 🤖 Agentic Coding Assistant - RAG System

## 📌 מטרת הפרויקט
מערכת RAG (Retrieval-Augmented Generation) חכמה, המבוססת על ארכיטקטורת Event-Driven (Workflows). 
המערכת נועדה לתשאל ולנתח קבצי תיעוד (`.md`) שנוצרים באופן אוטומטי על ידי כלי Agentic Coding שונים (כמו Cursor, Claude Code, Kiro). 

הפרויקט פותר את הבעיה של חיפוש בתיעוד טכני על ידי שילוב של שני מנגנונים:
1. **חיפוש סמנטי (Semantic Search):** להבנת הקשרים ושאלות פתוחות.
2. **חילוץ נתונים מובנים (Data Extraction):** לשליפת רשימות מדויקות, החלטות טכניות וחוקי פיתוח ללא פספוסים.
מנגנון ניתוב (Router) חכם מנתח את שאלת המשתמש ומחליט בזמן אמת לאיזה ערוץ חיפוש לפנות.

## 🛠️ טכנולוגיות מרכזיות
* **LlamaIndex:** ניהול ארכיטקטורת ה-Workflows, חיתוך מסמכים (Chunking) ובניית האינדקס.
* **Cohere:** מודל ההטמעה (`embed-multilingual-v3.0`) לתמיכה מלאה בעברית, ומודל השפה (`command-r-plus`) לניסוח התשובות וחילוץ הנתונים.
* **Gradio:** בניית ממשק המשתמש (UI) כצ'אטבוט אינטראקטיבי.
* **Pydantic:** הגדרת סכמות נתונים (Schema) קשיחות לחילוץ ה-JSON.

## 🚀 איך מריצים את הפרויקט?
1. ודאו שמותקן אצלכם פייתון, והתקינו את הספריות הנדרשות:
   ```bash
   pip install llama-index llama-index-readers-file llama-index-embeddings-cohere llama-index-llms-cohere gradio pydantic