"""Conversational tool agent and grounded follow-ups."""
import re
import sys
from langchain.agents import create_agent
from setting import model, generate, failure
from tools import TOOLS
from summarizer import chunk_text


from prompts import MAIN_AGENT_PROMPT, FOLLOW_UP_PROMPT, localized


def build_agent():
    return create_agent(model(), TOOLS, system_prompt=MAIN_AGENT_PROMPT)


def ask_agent(question, history=()):
    agent = build_agent()
    messages = [*history, {"role": "user", "content": question}]
    return agent.invoke({"messages": messages}, {"recursion_limit": 16})["messages"][-1].text


def follow_up(question, results, history, language):
    """Retrieve relevant passages from each original document for the current chat."""
    terms = set(re.findall(r"\w+", question.lower()))
    evidence = []
    for i, result in enumerate(results, 1):
        text = result.get("transcript_text") or result.get("combined_text", "")
        passages = list(chunk_text(text, 2400))
        passages.sort(key=lambda p: len(terms.intersection(re.findall(r"\w+", p.lower()))), reverse=True)
        evidence.append(f"Document {i}: {result.get('sources')}\n" + "\n".join(passages[:3]))
    content = "\n".join(evidence) + f"\nPrevious messages: {history[-6:]}\nQuestion: {question}"
    return generate(content, system_prompt=localized(FOLLOW_UP_PROMPT, language))


if __name__ == "__main__":
    try:
        print(ask_agent(" ".join(sys.argv[1:]) or input("Ask me anything: ")))
    except Exception as exc:
        raise SystemExit(failure({}, "Agent", exc)["errors"][0])