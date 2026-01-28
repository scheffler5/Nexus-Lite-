import sys
import os

# Add both 'src' and 'root' to sys.path to handle mixed imports
src_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")) # src
root_path = os.path.abspath(os.path.join(src_path, "..")) # root

sys.path.append(src_path)
sys.path.append(root_path)

from src.nexus.layer1_core.memory.profiler import ProfilerEngine
from src.nexus.layer1_core.utils.db import get_db_connection
from langchain_core.messages import HumanMessage, AIMessage

def test_habit_loop():
    print("🚀 Iniciando Teste Real de Memória & Hábitos...")
    
    # Force Mock Mode for testing logic without wasting tokens if possible, 
    # but user said 'NO MOCK'. So we try real.
    # Profiler internally uses Brain.
    
    try:
        profiler = ProfilerEngine()
    except Exception as e:
        print(f"❌ Failed to init Profiler: {e}")
        return

    user_id = "test_user_verify"
    
    # 1. Clean previous test data
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS user_habits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT,
            action_type TEXT,
            preference_key TEXT,
            preference_value TEXT,
            frequency INTEGER DEFAULT 1,
            last_used DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    c.execute("DELETE FROM user_habits WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()
    
    # 2. Simulate Chat (Explicit Habit Definition)
    messages = [
        HumanMessage(content="Hello Nexus."),
        AIMessage(content="Hello! How can I help?"),
        HumanMessage(content="From now on, always format the output as JSON. I prefer JSON over text."), 
        AIMessage(content="Understood.")
    ]
    
    print("\n📝 1. Ingerindo Conversa (Digest)...")
    profiler.digest_conversation(user_id, messages)
    
    # 3. Verify SQL
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM user_habits WHERE user_id = ?", (user_id,))
    rows = c.fetchall()
    conn.close()
    
    print("\n📊 2. Verificando SQL Table:")
    if not rows:
        print("❌ FALHA: Nenhum hábito salvo no SQL.")
    else:
        for r in rows:
            print(f"   ✅ Hábito Encontrado: {dict(r)}")
            
    # 4. Verify Recall
    print("\n🧠 3. Verificando Recall (Injeção no Prompt)...")
    context = profiler.recall_context(user_id, "generate a report")
    
    print("-" * 20)
    print(context)
    print("-" * 20)
    
    if "JSON" in context or "json" in context:
        print("\n✅ SUCESSO: A memória (JSON Preference) foi recuperada!")
    else:
        print("\n❌ FALHA: A memória não apareceu no contexto.")

if __name__ == "__main__":
    test_habit_loop()
