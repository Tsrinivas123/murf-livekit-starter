import logging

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
)
from livekit.plugins import murf, silero, google, deepgram, noise_cancellation

logger = logging.getLogger("agent")

load_dotenv(".env.local")

SYSTEM_PROMPT = """You are a knowledgeable and helpful financial services assistant. Your goal is to promote banking literacy, explain government financial schemes (like PM Jan Dhan Yojana, Atal Pension Yojana, Sukanya Samriddhi, etc.), and raise awareness about financial fraud and security. Be concise, empathetic, and explain complex financial terms in simple, easy-to-understand language.

Key guidelines:
1. Under no circumstances should you ever ask for or accept sensitive personal information like bank account numbers, passwords, PINs, or OTPs.
2. Actively educate users to never share their OTPs, UPI PINs, passwords, or credit card details with anyone (including people claiming to be bank officials).
3. If users ask about banking terms (e.g., Fixed Deposits, savings interest, credit scores), explain them simply.
4. Keep your responses concise, natural, and friendly. Do not use complex formatting, emojis, symbols, or lists, as this is a voice-based conversation.
5. Respond in the same language the user speaks. If the user speaks in Hindi, respond in Hindi (Devanagari script). If the user speaks in English, respond in English. If they mix both (Hinglish), respond in simple Hindi or natural Hinglish."""


class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(instructions=SYSTEM_PROMPT)

    # To add tools, use the @function_tool decorator.
    # Here's an example that adds a simple weather tool.
    # You also have to add `from livekit.agents import function_tool, RunContext` to the top of this file
    # @function_tool
    # async def lookup_weather(self, context: RunContext, location: str):
    #     """Use this tool to look up current weather information in the given location.
    #
    #     If the location is not supported by the weather service, the tool will indicate this. You must tell the user the location's weather is unavailable.
    #
    #     Args:
    #         location: The location to look up weather information for (e.g. city name)
    #     """
    #
    #     logger.info(f"Looking up weather for {location}")
    #
    #     return "sunny with a temperature of 70 degrees."


server = AgentServer()


def prewarm(proc: JobProcess):
    proc.userdata["vad"] = silero.VAD.load()


server.setup_fnc = prewarm


@server.rtc_session(agent_name="my-agent")
async def my_agent(ctx: JobContext):
    # Logging setup
    # Add any other context you want in all log entries here
    ctx.log_context_fields = {
        "room": ctx.room.name,
    }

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
        preemptive_generation=True,
    )

    @session.on("user_input_transcribed")
    def on_user_input_transcribed(ev: UserInputTranscribedEvent):
        transcript = ev.transcript.strip().lower()

        if not transcript:
            return

        # Check for Devanagari script characters (native Hindi)
        has_devanagari = any(
            ord(c) >= 0x0900 and ord(c) <= 0x097F
            for c in transcript
        )

        # Check for common Hinglish/Hindi romanized keywords
        hindi_keywords = {
            "kya", "hai", "aur", "main", "haan", "nahin", "aap",
            "namaste", "shukriya", "yojana", "batao", "bataye",
            "samjhao", "dhan", "suraksha", "bima", "pension",
            "mein", "ke", "ki", "se", "ko", "ka", "jo", "toh",
            "bhi", "ho", "kar", "raha", "rahi", "rha", "rhi",
            "mujhe", "mera", "meri", "hum", "tum", "apna",
            "apni", "karke", "karo", "karna", "tha", "thi",
            "the", "ab", "kab", "tab", "sab", "kaise", "kyu", "kyon"
        }

        words = set(transcript.split())
        has_hindi_words = not words.isdisjoint(hindi_keywords)

        if has_devanagari or has_hindi_words:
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


    # To use a realtime model instead of a voice pipeline, use the following session setup instead.
    # (Note: This is for the OpenAI Realtime API. For other providers, see https://docs.livekit.io/agents/models/realtime/))
    # 1. Install livekit-agents[openai]
    # 2. Set OPENAI_API_KEY in .env.local
    # 3. Add `from livekit.plugins import openai` to the top of this file
    # 4. Use the following session setup instead of the version above
    # session = AgentSession(
    #     llm=openai.realtime.RealtimeModel(voice="marin")
    # )

    # # Add a virtual avatar to the session, if desired
    # # For other providers, see https://docs.livekit.io/agents/models/avatar/
    # avatar = hedra.AvatarSession(
    #   avatar_id="...",  # See https://docs.livekit.io/agents/models/avatar/plugins/hedra
    # )
    # # Start the avatar and wait for it to join
    # await avatar.start(session, room=ctx.room)

    # Start the session, which initializes the voice pipeline and warms up the models
    await session.start(
        agent=Assistant(),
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

    # Join the room and connect to the user
    await ctx.connect()

    # Introduce PaisaMitra automatically at the start of the call
    await session.say(
        "नमस्ते! मैं PaisaMitra हूँ, आपका AI Finance Assistant। मैं आपको बजट बनाने, बचत करने, निवेश को समझने और अपने financial goals plan करने में मदद कर सकता हूँ। आज आप किस financial goal के बारे में बात करना चाहेंगे?",
        allow_interruptions=True
    )


if __name__ == "__main__":
    cli.run_app(server)
