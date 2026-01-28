from .episodic_store import EpisodicStore
from src.nexus.layer3_swarm.brain import Brain
import json

class ProfilerEngine:
    """
    The 'Psychologist' Agent.
    Runs after conversation to extract facts and episodic memories.
    """
    def __init__(self):
        self.brain = Brain(model_name="llama3.2") # Use smart model
        self.episodic = EpisodicStore()
        import re
        self.pii_patterns = {
            r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}": "[EMAIL_REDACTED]",
            r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b": "[CPF_REDACTED]",
            r"\b\d{4}-\d{4}-\d{4}-\d{4}\b": "[CARD_REDACTED]"
        }

    def _redact_pii(self, text: str) -> str:
        for pattern, replacement in self.pii_patterns.items():
            import re
            text = re.sub(pattern, replacement, text)
        return text
        
    def digest_conversation(self, user_id: str, messages: list):
        """
        Analyzes a list of messages (User/AI) and extracts knowledge.
        """
        if not messages: return
        
        # 1. Convert messages to text block
        transcript = "\n".join([f"{m.type}: {m.content}" for m in messages])
        transcript = self._redact_pii(transcript) # Privacy First

        
        # 2. Ask LLM to extract insights
        prompt = """
        Analyze the conversation transcript between User and Nexus AI.
        Extract knowledge for long-term memory and user habits.
        
        1. EPISODIC_MEMORY: Summary of events.
        2. USER_PREFERENCES / HABITS: Recurring patterns or explicit instructions.
           Example: "Always use Python", "I prefer JSON output", "My namespace is 'dev'".
        3. TECHNICAL_DETAILS: Filenames, paths, table names.
        
        Output valid JSON:
        {
          "summary": "User requested ETL on server.log...",
          "facts": ["Filename: server.log", "Zone: Bronze"],
          "preferences": [
            {"action_type": "coding", "key": "language", "value": "python"},
            {"action_type": "report", "key": "format", "value": "markdown"}
          ],
          "technical_context": {"files": ["server.log"], "paths": ["bronze"]}
        }
        """
        
        print("🧠 [PROFILER] Analisando memória...")
        try:
            # We use think (text) then parse json manually for robustness
            response = self.brain.think(prompt, transcript, format="json")
            
            # If response is dict (mock or parsed json)
            if isinstance(response, dict):
                data = response
            else:
                # Try parse text
                try:
                    data = json.loads(response)
                except:
                   print("⚠️ Profiler JSON parse failed.")
                   return

            # 3. Store in Episodic DB (Vector)
            summary = data.get("summary", "")
            facts = data.get("facts", [])
            tech = data.get("technical_context", {})
            
            if summary:
                if tech:
                    facts.append(f"Tech Context: {json.dumps(tech)}")
                
                self.episodic.store_memory(
                    user_id=user_id,
                    text=f"Summary: {summary}. Facts: {'; '.join(facts)}",
                    metadata={"source": "chat_digest", "facts_count": len(facts)}
                )
                print(f"✅ [PROFILER] Memória vetorial salva para {user_id}")

            # 4. Store/Update Habits in SQL (Relational)
            preferences = data.get("preferences", [])
            if preferences:
                from src.nexus.layer1_core.utils.db import get_db_connection
                conn = get_db_connection()
                try:
                    c = conn.cursor()
                    for pref in preferences:
                        # Clean inputs
                        ctx = pref.get("action_type", "general")
                        key = pref.get("key", "unknown")
                        val = pref.get("value", "unknown")
                        
                        # Check existance
                        c.execute("""
                            SELECT id, frequency FROM user_habits 
                            WHERE user_id = ? AND action_type = ? AND preference_key = ? AND preference_value = ?
                        """, (user_id, ctx, key, val))
                        
                        row = c.fetchone()
                        if row:
                            # Update Frequency
                            new_freq = row[1] + 1
                            c.execute("UPDATE user_habits SET frequency = ?, last_used = CURRENT_TIMESTAMP WHERE id = ?", (new_freq, row[0]))
                        else:
                            # Insert New
                            c.execute("""
                                INSERT INTO user_habits (user_id, action_type, preference_key, preference_value, frequency)
                                VALUES (?, ?, ?, ?, 1)
                            """, (user_id, ctx, key, val))
                    
                    conn.commit()
                    print(f"✅ [PROFILER] {len(preferences)} hábitos atualizados no SQL.")
                except Exception as e:
                    print(f"❌ [PROFILER] Erro SQL: {e}")
                finally:
                    conn.close()

        except Exception as e:
            print(f"❌ [PROFILER] Erro Geral: {e}")

    def recall_context(self, user_id: str, query: str) -> str:
        """
        Retrieves relevant context for the Supervisor.
        Combines Vector Memory (Episodic) + SQL Habits (Semantic/Behavioral).
        """
        context_parts = []

        # 1. Vector Recall (Episodic)
        memories = self.episodic.recall(user_id, query)
        if memories:
            context_parts.append("📜 [EPISODIC MEMORY]:\n" + "\n".join([f"- {m}" for m in memories]))
            
        # 2. SQL Recall (Habits/Rules)
        try:
            from src.nexus.layer1_core.utils.db import get_db_connection
            conn = get_db_connection()
            c = conn.cursor()
            
            # Fetch top 5 habits by frequency
            c.execute("""
                SELECT action_type, preference_key, preference_value 
                FROM user_habits 
                WHERE user_id = ? 
                ORDER BY frequency DESC LIMIT 5
            """, (user_id,))
            
            rows = c.fetchall()
            if rows:
                habits_str = "\n".join([f"- [{row[0].upper()}] {row[1]}: {row[2]}" for row in rows])
                context_parts.append(f"🧠 [LEARNED HABITS]:\n{habits_str}")
                
            conn.close()
        except Exception as e:
            print(f"⚠️ [MEMORY RECALL ERROR]: {e}")

        if not context_parts:
            return ""
            
        return "\n\n".join(context_parts)
