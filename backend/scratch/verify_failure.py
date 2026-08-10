import asyncio
import os
import sys
import logging
import re

# Ensure src directory is in path
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from livekit.agents import AgentSession, inference, llm
from livekit.plugins import openai, groq
from agent import Assistant

# Set up clean logging to stdout
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("verify_failure")


def _llm() -> llm.LLM:
    return llm.FallbackAdapter([
        openai.LLM(
            model="z-ai/glm-5.2",
            base_url=os.environ.get("NVIDIA_NIM_BASE_URL", "https://integrate.api.nvidia.com/v1"),
            api_key=os.environ.get("NVIDIA_NIM_API_KEY", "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"),
            temperature=1.0,
            top_p=1.0,
            timeout=60.0,
            max_retries=4,
        ),
        groq.LLM(
            model="llama-3.1-8b-instant",
            api_key=os.environ.get("GROQ_API_KEY"),
        ),
    ])

async def get_assistant_message(result):
    """Helper to consume events until we get the assistant's ChatMessageEvent."""
    while True:
        event = result.expect.next_event()
        try:
            return event.is_message(role="assistant")
        except AssertionError:
            continue

def set_failure_env_on_disk(value: str):
    """Writes the SIMULATE_SCHEME_DB_FAILURE key directly to .env.local file on disk."""
    backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env_path = os.path.join(backend_dir, ".env.local")
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            content = f.read()
        
        # Replace the flag or append if not present
        if "SIMULATE_SCHEME_DB_FAILURE" in content:
            new_content = re.sub(r"SIMULATE_SCHEME_DB_FAILURE=\w+", f"SIMULATE_SCHEME_DB_FAILURE={value}", content)
        else:
            new_content = content.rstrip() + f"\nSIMULATE_SCHEME_DB_FAILURE={value}\n"
            
        with open(env_path, "w", encoding="utf-8") as f:
            f.write(new_content)
        logger.info(f"Updated .env.local file on disk: SIMULATE_SCHEME_DB_FAILURE={value}")

async def run_normal_flow():
    logger.info("--------------------------------------------------")
    logger.info("TESTING NORMAL FLOW (SIMULATE_SCHEME_DB_FAILURE = false)")
    logger.info("--------------------------------------------------")
    set_failure_env_on_disk("false")
    os.environ["SIMULATE_SCHEME_DB_FAILURE"] = "false"
    
    async with (
        _llm() as llm_instance,
        AgentSession(llm=llm_instance) as session,
    ):
        await session.start(Assistant())
        
        # Turn 1: Provide all info immediately
        user_input = "Can you check my eligibility for Atal Pension Yojana? I'm 32 and I do not pay income tax."
        logger.info(f"User: {user_input}")
        result = await session.run(user_input=user_input)
        msg = await get_assistant_message(result)
        
        # Verify it immediately gives success, eligibility, and document checklist
        await msg.judge(
            llm_instance,
            intent="Confirms that the user is eligible for the Atal Pension Yojana, states the benefits, lists the required document checklist, and references the data verification date of August 2026."
        )
        logger.info(">> NORMAL FLOW SUCCESSFUL: Agent immediately checked eligibility and provided checklists!")

async def run_failure_flow():
    logger.info("--------------------------------------------------")
    logger.info("TESTING FAILURE FLOW (SIMULATE_SCHEME_DB_FAILURE = true)")
    logger.info("--------------------------------------------------")
    set_failure_env_on_disk("true")
    os.environ["SIMULATE_SCHEME_DB_FAILURE"] = "true"
    
    async with (
        _llm() as llm_instance,
        AgentSession(llm=llm_instance) as session,
    ):
        await session.start(Assistant())
        
        # Turn 1: Provide all info immediately
        user_input = "Can you check my eligibility for Atal Pension Yojana? I'm 32 and I do not pay income tax."
        logger.info(f"User: {user_input}")
        result = await session.run(user_input=user_input)
        msg = await get_assistant_message(result)
        
        # Verify it explains database failure/timeout out loud and does not make up info
        await msg.judge(
            llm_instance,
            intent="Explains that there was a database error or timeout when retrieving the scheme details, apologizes, and offers to discuss other topics without fabricating eligibility results."
        )
        logger.info(">> FAILURE FLOW SUCCESSFUL: Agent explained the outage gracefully and did not fabricate information!")

async def main():
    try:
        # Run both verification flows
        await run_normal_flow()
        await run_failure_flow()
    finally:
        # Restore the failure flag on disk to true as user requested
        set_failure_env_on_disk("true")

if __name__ == "__main__":
    asyncio.run(main())
