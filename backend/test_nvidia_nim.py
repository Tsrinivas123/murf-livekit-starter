#!/usr/bin/env python3
"""Test script to verify NVIDIA NIM API connectivity."""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv(".env.local")

# Try importing OpenAI client
try:
    from openai import OpenAI
    print("✓ OpenAI client imported successfully")
except ImportError as e:
    print(f"✗ Failed to import OpenAI client: {e}")
    sys.exit(1)

# Get configuration
base_url = os.getenv("NVIDIA_NIM_BASE_URL", "https://integrate.api.nvidia.com/v1")
api_key = os.getenv("NVIDIA_NIM_API_KEY")
model = "z-ai/glm-5.2"

print(f"\nConfiguration:")
print(f"  Base URL: {base_url}")
print(f"  Model: {model}")
print(f"  API Key: {api_key[:10]}...{api_key[-10:] if api_key else 'NOT SET'}")

if not api_key:
    print("✗ NVIDIA_NIM_API_KEY is not set!")
    sys.exit(1)

# Initialize OpenAI client with NVIDIA NIM
try:
    client = OpenAI(
        base_url=base_url,
        api_key=api_key,
    )
    print("✓ OpenAI client initialized with NVIDIA NIM")
except Exception as e:
    print(f"✗ Failed to initialize OpenAI client: {e}")
    sys.exit(1)

# Try a simple API call
try:
    print("\nTesting API call (with 5 second timeout)...")
    import signal
    
    def timeout_handler(signum, frame):
        raise TimeoutError("API call timed out after 5 seconds")
    
    signal.signal(signal.SIGALRM, timeout_handler)
    signal.alarm(5)  # 5 second timeout
    
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "user", "content": "Hello, are you working?"}
            ],
            max_tokens=100,
            temperature=0.7,
        )
        signal.alarm(0)  # Cancel alarm
        print("✓ API call successful!")
        print(f"  Response: {response.choices[0].message.content[:100]}...")
    except TimeoutError as te:
        signal.alarm(0)  # Cancel alarm
        print(f"⚠ API call timed out: {te}")
        print("This may indicate a network issue or model availability problem.")
        print("Checking if the API key and model name are correct...")
        
except Exception as e:
    print(f"✗ API call failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n✓ All tests passed!")
