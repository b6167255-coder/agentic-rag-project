import os
import json
import gradio as gr
from typing import List
from pydantic import BaseModel, Field

from llama_index.core import (
    SimpleDirectoryReader, 
    VectorStoreIndex, 
    Settings, 
    StorageContext, 
    load_index_from_storage
)
from llama_index.core.node_parser import MarkdownNodeParser
from llama_index.embeddings.cohere import CohereEmbedding
from llama_index.llms.cohere import Cohere
from llama_index.core.program import LLMTextCompletionProgram
from llama_index.core.workflow import Event, StartEvent, StopEvent, Workflow, step

# --- 1. הגדרות מפתח ---
# הושאר רק המפתח של Cohere, אין צורך יותר ב-Pinecone!
COHERE_API_KEY = "YOUR_COHERE_API_KEY_HERE"
os.environ["COHERE_API_KEY"] = COHERE_API_KEY

CURRENT_MODEL = "command-r-plus" 

print(f"--- אתחול מערכת עם מודל: {CURRENT_MODEL} ---")

Settings.llm = Cohere(api_key=COHERE_API_KEY, model=CURRENT_MODEL)
Settings.embed_model = CohereEmbedding(
    api_key=COHERE_API_KEY,
    model_name="embed-multilingual-v3.0",
    input_type="search_document"
)

# --- 2. סכמת נתונים ---
class Decision(BaseModel):
    title: str = Field(description="כותרת ההחלטה הטכנית")
    summary: str = Field(description="תקציר ההחלטה")
    tool: str = Field(description="הכלי שתיעד זאת (Cursor/Claude/Kiro)")

class WarningItem(BaseModel):
    area: str = Field(description="האזור הרגיש בקוד")
    message: str = Field(description="תוכן האזהרה")

class ExtractionSchema(BaseModel):
    decisions: List[Decision] = Field(description="רשימת החלטות טכניות")
    rules: List[str] = Field(description="חוקי פיתוח, עיצוב או RTL")
    warnings: List[WarningItem] = Field(description="אזהרות לגבי רכיבים רגישים")

# --- 3. טעינה וחילוץ (כולל שמירה לקובץ JSON) ---
documents = SimpleDirectoryReader(input_dir="./data", required_exts=[".md"]).load_data()
nodes = MarkdownNodeParser().get_nodes_from_documents(documents)

def run_extraction(nodes_to_process):
    print("✨ מחלץ נתונים מובנים מהמסמכים...")
    prompt_str = "חלץ החלטות, חוקים ואזהרות מהטקסט הבא:\n{text}"
    
    program = LLMTextCompletionProgram.from_defaults(
        output_cls=ExtractionSchema,
        prompt_template_str=prompt_str,
        llm=Settings.llm 
    )
    
    combined_data = {"decisions": [], "rules": [], "warnings": []}
    for node in nodes_to_process[:3]:
        try:
            result = program(text=node.get_content())
            combined_data["decisions"].extend(result.decisions)
            combined_data["rules"].extend(result.rules)
            combined_data["warnings"].extend(result.warnings)
        except Exception as e:
            print(f"הערה: מקטע מסוים לא חולץ (זה תקין): {e}")
            
    # שמירת הנתונים לקובץ JSON פיזי
    print("💾 שומר את הנתונים המובנים לקובץ extracted_data.json...")
    serializable_data = {
        "decisions": [d.model_dump() for d in combined_data["decisions"]],
        "rules": combined_data["rules"],
        "warnings": [w.model_dump() for w in combined_data["warnings"]]
    }
    with open("extracted_data.json", "w", encoding="utf-8") as f:
        json.dump(serializable_data, f, ensure_ascii=False, indent=4)
        
    return combined_data

extracted_store = run_extraction(nodes)

# --- 4. יצירה ושמירה של מסד הנתונים הווקטורי מקומית ---
PERSIST_DIR = "./storage"

if not os.path.exists(PERSIST_DIR):
    print("📦 בונה אינדקס חדש ושומר את הווקטורים מקומית בתיקיית 'storage'...")
    index = VectorStoreIndex(nodes)
    index.storage_context.persist(persist_dir=PERSIST_DIR)
else:
    print("📂 טוען את מסד הנתונים הווקטורי הקיים מהשמירה המקומית...")
    storage_context = StorageContext.from_defaults(persist_dir=PERSIST_DIR)
    index = load_index_from_storage(storage_context)

query_engine = index.as_query_engine(similarity_top_k=3)

# --- 5. Workflow ---
class RetrieveEvent(Event):
    nodes: list
    query: str

class RAGWorkflow(Workflow):
    @step
    async def route_and_retrieve(self, ev: StartEvent) -> RetrieveEvent | StopEvent:
        query = ev.get("query").lower()
        structured_keywords = ["רשימה", "כל ההחלטות", "חוקים", "אזהרות", "סיכום"]
        
        if any(word in query for word in structured_keywords):
            res_text = "📋 **נתונים מובנים שחולצו (מוגש מה-JSON):**\n\n"
            if "החלט" in query:
                res_text += "**החלטות:**\n" + "\n".join([f"- {d.title}: {d.summary}" for d in extracted_store["decisions"]])
            elif "חוק" in query or "rtl" in query:
                res_text += "**חוקים:**\n" + "\n".join([f"- {r}" for r in extracted_store["rules"]])
            else:
                res_text += "**אזהרות:**\n" + "\n".join([f"- [{w.area}] {w.message}" for w in extracted_store["warnings"]])
            return StopEvent(result=res_text)

        response = query_engine.query(query)
        return RetrieveEvent(nodes=response.source_nodes, query=query)

    @step
    async def synthesize(self, ev: RetrieveEvent) -> StopEvent:
        response = query_engine.query(ev.query)
        sources = {node.node.metadata.get('file_name', 'Unknown') for node in ev.nodes}
        return StopEvent(result=f"{str(response)}\n\n--- 📂 **מקורות:** {', '.join(sources)} ---")

# --- 6. ממשק משתמש Gradio ---
rag_wf = RAGWorkflow(timeout=60)
async def chat_fn(message, history):
    return await rag_wf.run(query=message)

chat_interface = gr.ChatInterface(fn=chat_fn, title="🤖 Agentic RAG Final (Local Storage)")

if __name__ == "__main__":
    chat_interface.launch(inbrowser=True)