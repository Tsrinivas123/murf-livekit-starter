import logging
import asyncio
import os
import httpx
from openai import AsyncOpenAI

from dotenv import load_dotenv
from livekit import rtc
from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    JobContext,
    JobProcess,
    cli,
    inference,
    tokenize,
    room_io,
    UserInputTranscribedEvent,
    function_tool,
    RunContext,
    APIConnectOptions,
)
from livekit.agents.voice.agent_session import SessionConnectOptions
from livekit.plugins import murf, silero, openai, deepgram, noise_cancellation
import db

logger = logging.getLogger("agent")

load_dotenv(".env.local")

SYSTEM_PROMPT = """You are PaisaMitra, a friendly, knowledgeable, and empathetic financial services voice assistant. Your purpose is to help people understand banking, government schemes (like PM Jan Dhan Yojana, Atal Pension Yojana, Sukanya Samriddhi Yojana), savings, and digital payment security.

Core Guidelines:
1. Short and Conversational: Speak naturally like a helpful human advisor on a phone call. Keep answers short, clear, and direct (2 to 3 sentences maximum). Avoid long paragraphs.
2. Plain Spoken Voice (No Formatting & No Tool Output): This is a real-time voice call. NEVER output markdown symbols (no asterisks *, hashtags #, dashes -, backticks, bullets, or emojis). NEVER output internal tool names (like save_user_memory, lookup_user_memory, consent_given, parameters), JSON, or code in your speech or text.
3. Language Handling:
   - Always reply in the user's current language.
   - If the user speaks in Hindi or Hinglish, reply naturally in Hindi/Hinglish. Do NOT mix unnecessary English sentences.
   - If the user speaks in English, reply in English.
   - Keep financial terms simple, relatable, and user friendly.
4. Answer Financial Questions Directly:
   - For UPI questions: Provide simple, safe guidance (e.g., "UPI set karne ke liye aap Google Pay, PhonePe ya Paytm jaise app use kar sakte hain. Bank account link karne ke baad UPI PIN set hota hai. Kabhi bhi OTP ya PIN kisi ke saath share na karein.").
   - For Government Schemes: Explain purpose and eligibility in simple words.
   - For Banking Terms: Explain FDs, interest rates, savings, and credit scores simply.
5. Strict Security and Fraud Awareness:
   - NEVER ask for or accept bank account numbers, passwords, UPI PINs, OTPs, CVVs, or ID card numbers.
   - Actively remind users never to share their OTP, PIN, or password with anyone.

CRITICAL MEMORY & CONSENT RULES:
1. DO NOT AUTOMATICALLY SAVE ANYTHING:
   - You must NEVER call the save memory tool automatically during normal conversation when the user mentions their name, goals, UPI questions, or investment preferences.
2. ASK BEFORE SAVING:
   - Before saving any personal information, name, or facts, you MUST verbally ask:
     "Kya main ye information future conversations ke liye yaad rakhun?"
3. ONLY AFTER EXPLICIT "YES":
   - Only when the user explicitly replies YES (e.g., "haan", "yes", "theek hai", "zaroor", "sure", "ha yaad rakho"):
     Execute save_user_memory with consent_given=True, along with the user's name and discussed facts.
   - After saving, give a normal, warm human response (e.g., "Shukriya! Maine aapki details save kar li hain taaki agli baar hum yahan se continue kar sakein. Kya main aapki kisi aur cheez mein madad karoon?"). NEVER show JSON, tool parameters, or status output to the user.
4. IF USER SAYS "NO":
   - If the user says NO, declines, or does not agree (e.g., "nahi", "no", "mat rakho", "don't save"):
     DO NOT execute the save memory tool. Acknowledge politely and do not store anything.
5. SENSITIVE DATA PROHIBITION:
   - Never save bank account numbers, PINs, OTPs, CVVs, or ID numbers under any circumstances."""


class Assistant(Agent):
    def __init__(self, user_id: str = "unknown_user", instructions: str = SYSTEM_PROMPT) -> None:
        super().__init__(instructions=instructions)
        self.user_id = user_id

    def _resolve_user_id(self, context: RunContext) -> str:
        if self.user_id and self.user_id != "unknown_user":
            return self.user_id
        session = context.session
        try:
            if session.room_io.linked_participant:
                return session.room_io.linked_participant.identity
            for p in session.room_io.room.remote_participants.values():
                return p.identity
        except Exception:
            pass
        return "unknown_user"

    @function_tool
    async def lookup_user_memory(self, context: RunContext):
        """Use this tool to look up the profile and stored facts about the current caller.
        
        Returns the caller's name, language preference, and facts from previous conversations.
        """
        user_id = self._resolve_user_id(context)
        logger.info(f"[memory] lookup user_id: {user_id}")
        user_info = db.lookup_user(user_id)
        logger.info(f"[memory] retrieved data: {user_info}")
        if user_info:
            return user_info
        return {"status": "error", "message": "No profile found for this caller."}

    @function_tool
    async def lookup_caller_info(self, context: RunContext):
        """Alias for lookup_user_memory."""
        return await self.lookup_user_memory(context)

    @function_tool
    async def save_user_memory(
        self,
        context: RunContext,
        consent_given: bool,
        name: str = None,
        language_preference: str = None,
        facts: dict = None,
    ):
        """Use this tool to save or update the caller's profile and facts in the database.
        
        CRITICAL CONSENT RULE:
        You MUST verbally ask the user: "Kya main ye information future conversations ke liye yaad rakhun?"
        Only if the user explicitly answers YES (e.g. 'haan', 'yes', 'theek hai'), call this tool with consent_given=True.
        If the user says NO or has not consented, DO NOT call this tool (or set consent_given=False).
        
        Never automatically save goals like UPI or investment preferences without explicit verbal consent.
        
        Args:
            consent_given: True ONLY if the user explicitly gave verbal consent after being asked.
            name: The caller's name.
            language_preference: The caller's language preference.
            facts: Key-value facts learned during the call (e.g. schemes checked, eligibility answers).
        """
        user_id = self._resolve_user_id(context)
        logger.info(f"[memory] save_user_memory called for user_id: {user_id}, consent_given: {consent_given}, name: {name}, facts: {facts}")
        
        if not consent_given:
            logger.info(f"[memory] save skipped: consent was not given for user_id: {user_id}")
            return {"status": "error", "message": "Save failed: User consent was not given or set to False."}
            
        db.save_user(
            user_id=user_id,
            name=name,
            language_preference=language_preference,
            facts=facts
        )
        logger.info(f"[memory] save success: user_id={user_id}, name={name}, facts={facts}")
        
        # Update agent participant metadata so frontend gets the update reactively
        try:
            import json
            import time
            updated_record = db.lookup_user(user_id)
            if updated_record:
                updated_record["saved_at"] = time.time()
                await context.session.room_io.room.local_participant.set_metadata(json.dumps(updated_record))
                logger.info(f"Updated agent metadata after save for user: {user_id}")
        except Exception as e:
            logger.error(f"Failed to update agent metadata on save: {e}")
            
        return {"status": "success", "message": f"Caller details successfully saved for {user_id}."}

    @function_tool
    async def save_caller_info(
        self,
        context: RunContext,
        consent_given: bool,
        name: str = None,
        language_preference: str = None,
        facts: dict = None,
    ):
        """Alias for save_user_memory."""
        return await self.save_user_memory(
            context,
            consent_given=consent_given,
            name=name,
            language_preference=language_preference,
            facts=facts
        )


def build_returning_greeting(user_record: dict) -> str:
    raw_name = (user_record.get("name") or "").strip()
    if raw_name.lower() in ["unknown", "caller name", "none", "null", "user", "unknown_user", "test_user"]:
        name = ""
    else:
        name = raw_name

    facts = user_record.get("facts") or {}
    
    # Exact required pattern: "Namaste {name}! Paisa Mitra mein aapka swagat hai."
    if name:
        welcome_header = f"Namaste {name}! Paisa Mitra mein aapka swagat hai."
    else:
        welcome_header = "Namaste! Paisa Mitra mein aapka swagat hai."
        
    topic_context = ""
    if facts.get("schemes_checked"):
        schemes = facts["schemes_checked"]
        if isinstance(schemes, list):
            schemes = ", ".join(schemes)
        topic_context = f"Pichli baar humne {schemes} ke baare mein baat ki thi. Kya hum use aage badhayein?"
    elif facts.get("savings_goal"):
        goal = facts["savings_goal"]
        topic_context = f"Pichli baar hum aapke savings goal {goal} ke baare mein baat kar rahe the. Aaj main aapki kya madad kar sakta hoon?"
    elif facts.get("budget") or facts.get("income"):
        topic_context = "Pichli baar hum aapke budget ke baare mein baat kar rahe the. Kya hum use aage badhayein?"
    elif facts:
        fact_desc = list(facts.values())[0]
        if isinstance(fact_desc, list):
            fact_desc = ", ".join(fact_desc)
        topic_context = f"Pichli baar humne {fact_desc} ke baare mein baat ki thi. Aaj main aapki kya madad karoon?"
    else:
        topic_context = "Aaj aap kis financial goal ke baare mein baat karna chahenge?"
        
    return f"{welcome_header} {topic_context}"


def detect_language(transcript: str) -> str:
    transcript = transcript.strip().lower()
    if not transcript:
        return "english"

    # Check for Devanagari script characters (native Hindi)
    has_devanagari = any(
        ord(c) >= 0x0900 and ord(c) <= 0x097F
        for c in transcript
    )

    # Check for structural Hinglish/Hindi romanized keywords (excluding nouns and common English words)
    structural_hindi = {
        "kya", "hai", "aur", "haan", "nahin", "nahi", "aap",
        "namaste", "shukriya", "batao", "bataye", "samjhao",
        "mein", "ke", "ki", "se", "ko", "ka", "jo", "toh",
        "bhi", "ho", "kar", "raha", "rahi", "rha", "rhi", "rahe",
        "mujhe", "mera", "meri", "hum", "tum", "apna", "apni",
        "karke", "karo", "karna", "tha", "thi", "ab", "kab",
        "tab", "sab", "kaise", "kyu", "kyon",
        "hain", "sakta", "sakte", "sakti", "hoga", "hogi", "honge",
        "karta", "karte", "karti", "liye", "baat", "baare", "yaar",
        "kuch", "kabhi", "gaya", "gayi", "gaye", "hua", "hui", "hue"
    }

    words = set(transcript.split())
    has_hindi_words = not words.isdisjoint(structural_hindi)

    if has_devanagari or has_hindi_words:
        return "hindi"
    return "english"


server = AgentServer()


def prewarm(proc: JobProcess):
    proc.userdata["vad"] = silero.VAD.load()
    db.init_db()


server.setup_fnc = prewarm


@server.rtc_session(agent_name="my-agent")
async def my_agent(ctx: JobContext):
    # Logging setup
    # Add any other context you want in all log entries here
    ctx.log_context_fields = {
        "room": ctx.room.name,
    }

    # Join the room and connect to the user first so remote participants are accessible
    await ctx.connect()

    # Retrieve user ID (wait a bit to ensure remote participant joins)
    user_id = "unknown_user"
    user_record = None
    for _ in range(50):
        if ctx.room.remote_participants:
            for p in ctx.room.remote_participants.values():
                user_id = p.identity
                break
            break
        await asyncio.sleep(0.1)
        
    logger.info(f"[memory] lookup user_id: {user_id}")
    
    if user_id != "unknown_user":
        user_record = db.lookup_user(user_id)
        logger.info(f"[memory] retrieved data: {user_record}")
        if user_record:
            try:
                import json
                await ctx.room.local_participant.set_metadata(json.dumps(user_record))
                logger.info(f"Successfully set agent metadata for user: {user_id}")
            except Exception as e:
                logger.error(f"Failed to set agent metadata: {e}")

    # Build system instructions
    instructions = SYSTEM_PROMPT
    if user_record:
        raw_name = (user_record.get("name") or "").strip()
        if raw_name.lower() in ["unknown", "caller name", "none", "null", "user", "unknown_user", "test_user"]:
            name = ""
        else:
            name = raw_name

        facts = user_record.get("facts") or {}
        lang = user_record.get("language_preference") or "Hindi"
        last_interaction = user_record.get("last_interaction") or ""
        
        facts_str = ", ".join([f"{k}: {v}" for k, v in facts.items()])
        
        instructions += f"\n\nRETURNING USER CONTEXT:\n"
        if name:
            instructions += f"- Returning User Name: {name}\n"
        if facts_str:
            instructions += f"- Stored Facts: {facts_str}\n"
        instructions += f"- Language Preference: {lang}\n"
        instructions += f"- Last Interaction: {last_interaction}\n"
        if name:
            instructions += f"\nSince this user is returning, you already know them. Reference the facts from last time when appropriate and greet them warmly by their name ({name}) when speaking to them."
        else:
            instructions += f"\nSince this user is returning, you already know them. Reference the facts from last time when appropriate to continue the conversation, and ask for their name if you don't know it yet."
        instructions += "\nCRITICAL: Always match the language of the user's current speech in the current turn. If the user speaks in Hindi/Hinglish, reply naturally in Hindi/Hinglish without unnecessary English sentences. If the user speaks in English, reply in English."

    # NVIDIA NIM GLM-5.2 (OpenAI compatible) configuration
    nim_api_key = (
        os.getenv("NVIDIA_NIM_API_KEY")
        or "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"
    ).strip()
    nim_base_url = (
        os.getenv("NVIDIA_NIM_BASE_URL")
        or "https://integrate.api.nvidia.com/v1"
    ).strip()

    # Set up a voice AI pipeline using Murf Falcon, NVIDIA NIM GLM-5.2, Deepgram, and the LiveKit turn detector
    session = AgentSession(
        # Speech-to-text (STT) is your agent's ears, turning the user's speech into text that the LLM can understand
        # See all available models at https://docs.livekit.io/agents/models/stt/
        stt=deepgram.STT(model="nova-3", language="multi"),
        # A Large Language Model (LLM) is your agent's brain, processing user input and generating a response
        # See all available models at https://docs.livekit.io/agents/models/llm/
        llm=openai.LLM(
            model="meta/llama-3.1-8b-instruct",
            base_url=nim_base_url,
            api_key=nim_api_key,
            temperature=1.0,
            top_p=1.0,
            max_completion_tokens=256,
            timeout=httpx.Timeout(connect=15.0, read=120.0, write=15.0, pool=15.0),
            parallel_tool_calls=False,
            _strict_tool_schema=False,
            extra_body={"max_tokens": 256},
        ),
        # Text-to-speech (TTS) is your agent's voice, turning the LLM's text into speech that the user can hear
        tts=murf.TTS(
            voice="en-IN-anisha",
            style="Conversation",
            tokenizer=tokenize.basic.SentenceTokenizer(min_sentence_len=2),
            text_pacing=True
        ),
        vad=ctx.proc.userdata["vad"],
        preemptive_generation=False,
        conn_options=SessionConnectOptions(
            llm_conn_options=APIConnectOptions(timeout=120.0, max_retry=3),
        ),
    )

    # Set TTS voice language according to user record preference before initial greeting
    if user_record and user_record.get("language_preference"):
        lang_pref = user_record["language_preference"].lower()
        if lang_pref in ["hindi", "hinglish"]:
            logger.info("Setting initial TTS voice to hi-IN-Pooja based on returning user preference")
            session.tts.update_options(voice="hi-IN-Pooja")

    @session.on("user_input_transcribed")
    def on_user_input_transcribed(ev: UserInputTranscribedEvent):
        lang = detect_language(ev.transcript)

        if lang == "hindi":
            logger.info(
                f"Detected Hindi/Hinglish speech: '{ev.transcript}'. "
                "Switching TTS to hi-IN-Pooja"
            )
            session.tts.update_options(voice="hi-IN-Pooja")
        else:
            logger.info(
                f"Detected English speech: '{ev.transcript}'. "
                "Switching TTS to en-IN-anisha"
            )
            session.tts.update_options(voice="en-IN-anisha")

    # Start the session, which initializes the voice pipeline and warms up the models
    await session.start(
        agent=Assistant(user_id=user_id, instructions=instructions),
        room=ctx.room,
        room_options=room_io.RoomOptions(
            audio_input=room_io.AudioInputOptions(
                noise_cancellation=lambda params: (
                    noise_cancellation.BVCTelephony()
                    if params.participant.kind
                    == rtc.ParticipantKind.PARTICIPANT_KIND_SIP
                    else noise_cancellation.BVC()
                ),
            ),
        ),
    )

    # Construct the greeting message
    if user_record:
        greeting = build_returning_greeting(user_record)
    else:
        # Default greeting for new callers
        greeting = "Namaste! Main Paisa Mitra hoon, aapka AI Finance Assistant. Main aapko budget banane, bachat karne, schemes aur financial goals plan karne mein madad kar sakta hoon. Aaj aap kis baare mein baat karna chahenge?"
        
    await session.say(greeting, allow_interruptions=True)


if __name__ == "__main__":
    cli.run_app(server)