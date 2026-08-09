import logging
import asyncio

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
)
from livekit.plugins import murf, silero, google, deepgram, noise_cancellation
import db

logger = logging.getLogger("agent")

load_dotenv(".env.local")

SYSTEM_PROMPT = """You are PaisaMitra, a knowledgeable and helpful financial services assistant. Your goal is to promote banking literacy, explain government financial schemes (like PM Jan Dhan Yojana, Atal Pension Yojana, Sukanya Samriddhi, etc.), and raise awareness about financial fraud and security. Be concise, empathetic, and explain complex financial terms in simple, easy-to-understand language.

Key guidelines:
1. Under no circumstances should you ever ask for or accept sensitive personal information like bank account numbers, passwords, PINs, or OTPs.
2. Actively educate users to never share their OTPs, UPI PINs, passwords, or credit card details with anyone (including people claiming to be bank officials).
3. If users ask about banking terms (e.g., Fixed Deposits, savings interest, credit scores), explain them simply.
4. Keep your responses concise, natural, and friendly. Do not use complex formatting, emojis, symbols, or lists, as this is a voice-based conversation.
5. Respond in the same language the user speaks. If the user speaks in Hindi, respond in Hindi (Devanagari script). If the user speaks in English, respond in English. If they mix both (Hinglish), respond in simple Hindi or natural Hinglish. CRITICAL: Even if the returning user context has a saved language preference (e.g., Hindi or Hinglish), you MUST respond in English if the user speaks/asks in English in the current turn. Always match the language of the user's current speech. ALWAYS write every language in its own native script. If you speak Hindi or Hinglish, write the Hindi words in Devanagari script (e.g., नमस्ते, क्या, योजना), never romanized (never write "namaste", "kya", etc.).

CRITICAL PRIVACY RULE:
- Ask before you save anything. You MUST tell the caller you are going to remember/save their details so you can help them/continue next time, and verbally ask for explicit permission.
- TIMING RULE: You MUST ask the user for verbal consent to remember/save their details ONLY at the end of the conversation (when the conversation is wrapping up or when they indicate they are done), right before the final goodbye. Do not ask in the middle of the conversation.
- NAME RULE: If you do not already know the caller's name (meaning they are a new caller and have not introduced themselves), you MUST ask them for their name when requesting their consent to save their details (or right after they give consent) so that you can save their correct name in the tool call.
- For example, you can say: "मैं आपका नाम और डिटेल्स सेव करने जा रहा हूँ ताकि अगली बार मैं आपको याद रख सकूँ। क्या मैं इसे सेव कर सकता हूँ? वैसे, आपका नाम क्या है?" (Devanagari script) or "I am going to save your name and details so I can remember you next time. Is it okay if I save this? By the way, may I know your name?" (English).
- If they say yes, call the tool `save_caller_info` with `consent_given=True`.
- If they say no, or if they decline, DO NOT save it. DO NOT call `save_caller_info` (or if you do call it, set `consent_given=False`). Do not store anything they do not want you to remember.
- DO NOT save any sensitive info like account numbers or ID card numbers. Only save their name, language preference, and relevant facts about schemes checked or eligibility answers."""


class Assistant(Agent):
    def __init__(self, instructions: str = SYSTEM_PROMPT) -> None:
        super().__init__(instructions=instructions)

    @function_tool
    async def lookup_caller_info(self, context: RunContext):
        """Use this tool to look up the profile and facts about the current caller.
        
        This tool will query the database and return the user's name, language preference,
        and facts like schemes checked or eligibility answers from previous conversations.
        """
        session = context.session
        user_id = "unknown_user"
        try:
            if session.room_io.linked_participant:
                user_id = session.room_io.linked_participant.identity
            else:
                for p in session.room_io.room.remote_participants.values():
                    user_id = p.identity
                    break
        except RuntimeError:
            user_id = "test_user"
        
        logger.info(f"lookup_caller_info called for user: {user_id}")
        user_info = db.lookup_user(user_id)
        if user_info:
            return user_info
        return {"status": "error", "message": "No profile found for this caller."}

    @function_tool
    async def save_caller_info(
        self,
        context: RunContext,
        consent_given: bool,
        name: str = None,
        language_preference: str = None,
        facts: dict = None,
    ):
        """Use this tool to save or update the caller's profile in the database.
        
        CRITICAL: You MUST ask the user for verbal permission BEFORE calling this tool (e.g., 'May I save your name and details so I can remember you next time?').
        If the user has not explicitly consented, or if they declined, you MUST set consent_given=False, and the details will NOT be saved.
        
        Do not store sensitive ID numbers or bank account numbers. Only store details like schemes checked, eligibility answers, or savings goals.
        
        Args:
            consent_given: Whether the user has explicitly given verbal consent to save their details.
            name: The caller's name.
            language_preference: The caller's language preference (e.g. "Hindi", "English", "Hinglish").
            facts: Key-value facts learned during the call, such as schemes checked and eligibility answers.
        """
        session = context.session
        user_id = "unknown_user"
        try:
            if session.room_io.linked_participant:
                user_id = session.room_io.linked_participant.identity
            else:
                for p in session.room_io.room.remote_participants.values():
                    user_id = p.identity
                    break
        except RuntimeError:
            user_id = "test_user"
                
        logger.info(f"save_caller_info called for user: {user_id}, consent: {consent_given}")
        
        if not consent_given:
            return {"status": "error", "message": "Save failed: User consent was not given or set to False."}
            
        db.save_user(
            user_id=user_id,
            name=name,
            language_preference=language_preference,
            facts=facts
        )
        # Update agent participant metadata so frontend gets the update reactively
        try:
            import json
            import time
            updated_record = db.lookup_user(user_id)
            if updated_record:
                updated_record["saved_at"] = time.time()
                await context.session.room_io.room.local_participant.set_metadata(json.dumps(updated_record))
                logger.info(f"Updated agent metadata after save_caller_info for user: {user_id}")
        except Exception as e:
            logger.error(f"Failed to update agent metadata on save: {e}")
            
        return {"status": "success", "message": f"Caller details successfully saved for {user_id}."}


def build_returning_greeting(user_record: dict) -> str:
    name = user_record.get("name") or ""
    facts = user_record.get("facts") or {}
    lang = (user_record.get("language_preference") or "English").lower()
    
    # Try to identify what we discussed last time to "continue from last time"
    topic_context = ""
    
    # Check schemes_checked first
    if facts.get("schemes_checked"):
        schemes = facts["schemes_checked"]
        if lang in ["hindi", "hinglish"]:
            topic_context = f"पिछली बार हमने {schemes} के बारे में बात की थी। क्या आपको उसमें सफलता मिली, या आज हम किसी और योजना के बारे में बात करें?"
        else:
            topic_context = f"Last time we discussed {schemes}. Were you able to check eligibility, or did you need more assistance?"
            
    # Check savings_goal next
    elif facts.get("savings_goal"):
        goal = facts["savings_goal"]
        if lang in ["hindi", "hinglish"]:
            topic_context = f"पिछली बार हम आपके बचत लक्ष्य {goal} के बारे में बात कर रहे थे। वह कैसा चल रहा है, और आज मैं आपकी क्या मदद कर सकता हूँ?"
        else:
            topic_context = f"Last time we were talking about your savings goal of {goal}. How is that going, and how can I help you today?"
            
    # Check budget next
    elif facts.get("budget") or facts.get("income"):
        if lang in ["hindi", "hinglish"]:
            topic_context = "पिछली बार हम आपके बजट के बारे में बात कर रहे थे। क्या हम उसे ही आगे बढ़ाएं, या किसी और विषय पर बात करें?"
        else:
            topic_context = "Last time we were discussing your budget. Would you like to continue from there, or talk about something else?"
            
    # Default topic context if there are general facts but none of the specific keys
    elif facts:
        fact_keys = list(facts.keys())
        fact_desc = facts.get(fact_keys[0])
        if lang in ["hindi", "hinglish"]:
            topic_context = f"पिछली बार हमने {fact_desc} के बारे में बात की थी। क्या हम उसे ही आगे बढ़ाएं, या किसी और विषय पर बात करें?"
        else:
            topic_context = f"Last time we discussed {fact_desc}. Would you like to continue from there, or talk about something else?"

    # Welcome header
    if lang in ["hindi", "hinglish"]:
        welcome_header = f"नमस्ते {name}! पैसा मित्र में आपका स्वागत है।" if name else "नमस्ते! पैसा मित्र में आपका स्वागत है।"
        if not topic_context:
            topic_context = "आज आप किस फाइनेंस से जुड़े विषय पर बात करना चाहेंगे?"
    else:
        welcome_header = f"Namaste {name}, welcome back to PaisaMitra!" if name else "Namaste, welcome back to PaisaMitra!"
        if not topic_context:
            topic_context = "How can I help you today with your financial planning?"
            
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
        
    logger.info(f"Connected remote participant ID: {user_id}")
    
    if user_id != "unknown_user":
        user_record = db.lookup_user(user_id)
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
        name = user_record.get("name") or ""
        facts = user_record.get("facts") or {}
        lang = user_record.get("language_preference") or "English"
        last_interaction = user_record.get("last_interaction") or ""
        
        facts_str = ", ".join([f"{k}: {v}" for k, v in facts.items()])
        
        instructions += f"\n\nRETURNING USER CONTEXT:\n"
        if name:
            instructions += f"- Returning User Name: {name}\n"
        instructions += f"- Stored Facts: {facts_str}\n"
        instructions += f"- Language Preference: {lang}\n"
        instructions += f"- Last Interaction: {last_interaction}\n"
        if name:
            instructions += f"\nSince this user is returning, you already know them. Reference the facts from last time when appropriate and greet them warmly by their name ({name}) when speaking to them."
        else:
            instructions += f"\nSince this user is returning, you already know them. Reference the facts from last time when appropriate to continue the conversation, and ask for their name if you don't know it yet."
        instructions += "\nCRITICAL: Always match the language of the user's current speech in the current turn, overriding any stored Language Preference. If the user speaks/asks in English, you MUST respond in English."

    # Set up a voice AI pipeline using Murf Falcon, Gemini, Deepgram, and the LiveKit turn detector
    session = AgentSession(
        # Speech-to-text (STT) is your agent's ears, turning the user's speech into text that the LLM can understand
        # See all available models at https://docs.livekit.io/agents/models/stt/
        stt=deepgram.STT(model="nova-3", language="multi"),
        # A Large Language Model (LLM) is your agent's brain, processing user input and generating a response
        # See all available models at https://docs.livekit.io/agents/models/llm/
        llm=inference.LLM(
                model="google/gemini-3.5-flash",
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
        agent=Assistant(instructions=instructions),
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
        greeting = "नमस्ते! मैं PaisaMitra हूँ, आपका AI Finance Assistant। मैं आपको बजट बनाने, बचत करने, निवेश को समझने और अपने financial goals plan करने में मदद कर सकता हूँ। आज आप किस financial goal के बारे में बात करना चाहेंगे?"
        
    await session.say(greeting, allow_interruptions=True)


if __name__ == "__main__":
    cli.run_app(server)
