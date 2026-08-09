import sqlite3
import json
import os
import logging
from datetime import datetime

logger = logging.getLogger("agent")

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "database.db")

def init_db():
    logger.info(f"Initializing SQLite database at: {DB_PATH}")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            name TEXT,
            language_preference TEXT,
            facts TEXT,
            last_interaction TEXT
        )
    """)
    conn.commit()
    conn.close()

def lookup_user(user_id: str):
    logger.info(f"Looking up user: {user_id}")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT name, language_preference, facts, last_interaction FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        name, lang_pref, facts_json, last_interaction = row
        try:
            facts = json.loads(facts_json)
        except Exception:
            facts = {}
        return {
            "user_id": user_id,
            "name": name,
            "language_preference": lang_pref,
            "facts": facts,
            "last_interaction": last_interaction
        }
    return None

def save_user(user_id: str, name: str = None, language_preference: str = None, facts: dict = None, last_interaction: str = None):
    logger.info(f"Saving user record for user_id={user_id}, name={name}, lang={language_preference}, facts={facts}")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Check if user exists
    cursor.execute("SELECT name, language_preference, facts, last_interaction FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    
    if not last_interaction:
        last_interaction = datetime.now().isoformat()
        
    if row:
        db_name, db_lang, db_facts_json, db_last_interaction = row
        try:
            db_facts = json.loads(db_facts_json) if db_facts_json else {}
        except Exception:
            db_facts = {}
            
        final_name = name if name is not None else db_name
        final_lang = language_preference if language_preference is not None else db_lang
        
        # Merge facts if they are provided
        if facts:
            db_facts.update(facts)
        final_facts_json = json.dumps(db_facts)
        
        cursor.execute("""
            UPDATE users 
            SET name = ?, language_preference = ?, facts = ?, last_interaction = ?
            WHERE user_id = ?
        """, (final_name, final_lang, final_facts_json, last_interaction, user_id))
    else:
        final_name = name or ""
        final_lang = language_preference or "English"
        final_facts_json = json.dumps(facts or {})
        
        cursor.execute("""
            INSERT INTO users (user_id, name, language_preference, facts, last_interaction)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, final_name, final_lang, final_facts_json, last_interaction))
        
    conn.commit()
    conn.close()
    logger.info("User record saved successfully.")
