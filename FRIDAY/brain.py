# The thinking part: sends your words to the local AI and runs any skill it picks.
import ollama

import config
import memory
import skills

# Map each skill's name to its function.
TOOLS = {f.__name__: f for f in skills.ALL_SKILLS}


def think(command):
    # Instructions that set the personality and reply length.
    system = (
        f"You are {config.NAME}, a friendly voice assistant. "
        "Answer in one or two short sentences. "
        "Use a tool only when the user asks for that action."
    )
    # Add remembered notes so the AI knows about them.
    saved = memory.notes()
    if saved:
        system += " Things the user asked you to remember: " + "; ".join(saved)

    question = {"role": "user", "content": command}
    # Send instructions, recent history, the new question and the skill list.
    reply = ollama.chat(
        model=config.LLM_MODEL,
        messages=[{"role": "system", "content": system},
                  *memory.recent_messages(), question],
        tools=list(TOOLS.values()),
    ).message

    # If the AI chose a skill, run it and speak its result.
    for call in reply.tool_calls or []:
        tool = TOOLS.get(call.function.name)
        if tool:
            return tool(**call.function.arguments)

    # Otherwise it is a normal answer: save the exchange for follow-ups.
    answer = reply.content or "Sorry, I don't have an answer for that."
    memory.add_message("user", command)
    memory.add_message("assistant", answer)
    return answer
