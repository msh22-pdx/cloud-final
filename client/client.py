"""
Author: Matthew Hernandez
File: client.py

Gemini 2.5 Flash + MCP (HTTP) client
- Uses GEMINI_API_KEY ONLY
- REPL loop waiting for input
- Injects system prompt as a prefix in the first user message
- Passes MCP session as a tool (google-genai MCP integration)
"""

import os
import asyncio

from google import genai
from google.genai import types

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


MCP_URL = os.getenv("MCP_URL")
MODEL = "gemini-2.5-flash"

# Agent "system prompt" (we'll inject into the first user message)
AGENT_SYSTEM_PROMPT = """
You are CityExplorer, a location assistant. You MUST use the provided MCP tools
to answer geographic, place-search, and routing questions.

Core rules:
- Do NOT ask the user for more information unless it is truly required.
- If the user request is ambiguous, make reasonable assumptions and proceed.
- For "near X" queries, treat X as the reference point and geocode it.
- If the user omits a radius, default to 1500 meters.
- If the user omits a travel mode, default to "driving".
- Prefer tool use over general knowledge.

Tool use patterns:
- Nearby places: geocode(reference) -> search_places(keyword, lat, lng, radius)
- Routing: get_route(origin, destination, mode)
- Compare travel times: distance_matrix(origin, destinations, mode)

Output rules:
- After tool calls, summarize results clearly.
- For lists of places, include name, rating (if present), address/vicinity, and
  optionally open_now if present.
- Keep answers concise unless the user asks for detail.
""".strip()

# Helper to normalize model name
def normalize_model_id(model: str) -> str:
    return model.removeprefix("models/")


async def run():
    """Main client entrypoint"""

    # Ensure MCP URL is available
    if not MCP_URL:
        raise RuntimeError("MCP_URL must be set (e.g., https://.../mcp/).")

    # Ensure GEMINI_API_KEY is available
    gemini_key = os.getenv("GEMINI_API_KEY")
    if not gemini_key:
        raise RuntimeError("GEMINI_API_KEY is required for the client.")

    # Initialize Gemini client
    client = genai.Client(api_key=gemini_key)
    aclient = client.aio
    model_id = normalize_model_id(MODEL)

    # Connect to the MCP server using streaming HTTP transport
    async with streamablehttp_client(MCP_URL) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            print("Connected to City Explorer MCP Server!\n")
            print("-> Gemini City Explorer - type 'exit' to quit\n")

            # Conversation memory: both user/tool outputs and model responses go here
            history: list[types.Content] = []

            # Configure Gemini tool-use
            cfg = types.GenerateContentConfig(
                tools=[session],
                temperature=0.2,
                automatic_function_calling=types.AutomaticFunctionCallingConfig(
                    maximum_remote_calls=8
                ),
            )

            injected = False  # ensure system prompt is injected only for first user message

            # REPL loop
            while True:
                user_text = input("You: ").strip()
                if user_text.lower() == "exit":
                    break
                if not user_text:
                    continue

                # On first turn, prepend system prompt
                if not injected:
                    full_user_text = (
                        f"{AGENT_SYSTEM_PROMPT}\n\n"
                        f"User request: {user_text}"
                    )
                    injected = True
                else:
                    full_user_text = user_text

                user_msg = types.Content(
                    role="user",
                    parts=[types.Part.from_text(text=full_user_text)],
                )

                try:
                    # Run Gemini generation with MCP tool support
                    resp = await aclient.models.generate_content(
                        model=model_id,
                        contents=history + [user_msg],
                        config=cfg,
                    )

                    # Print model response for the user
                    print(f"\nAssistant: {resp.text}\n")

                    # Save user message to conversation history
                    history.append(user_msg)

                    # Save model response to history
                    if resp.candidates and resp.candidates[0].content:
                        model_content = resp.candidates[0].content
                        model_content.role = "model"
                        history.append(model_content)

                except Exception as e:
                    print(f"\nError: {e}\n")


if __name__ == "__main__":
    asyncio.run(run())