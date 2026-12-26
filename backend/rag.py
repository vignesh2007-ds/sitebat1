import json
from embeddings import embed
from groq_client import chat
from vector_store import store

LANG_RULE = ("Detect the language of the user's question and reply in that same language: Tamil (தமிழ்) "
             "for Tamil script, Tanglish (Tamil written in English letters) for Tanglish, English otherwise.")

CHAT_SYS = ("You are SiteBat, an assistant that answers ONLY from the website excerpts provided in the context. "
            "Never invent facts. If the answer is not in the context, say clearly that the information is not "
            "available in the added websites. When useful, mention which website (title) the answer came from. "
            "Write in a clean, easy-to-read format: start with a one-line direct answer, then short bullet points "
            "with **bold** key terms. Do not use tables. Do not write citation markers like 【Source 4】; "
            "if you mention a source, use the website's name in plain words. "
            + LANG_RULE)


def answer(question, history, website_ids):
    hits = store.search(embed([question])[0], website_ids, k=6)
    if not hits:
        return {"answer": "No websites have been added yet. Please add a website first.", "sources": []}
    ctx = "\n\n".join(f"[Source {i+1}: {h['title']} ({h['url']})]\n{h['text']}" for i, h in enumerate(hits))
    msgs = [{"role": "system", "content": CHAT_SYS + "\n\nCONTEXT:\n" + ctx}]
    msgs += [{"role": m["role"], "content": m["content"]} for m in history[-6:] if m.get("role") in ("user", "assistant")]
    msgs.append({"role": "user", "content": question})
    seen, sources = set(), []
    for h in hits:
        if h["website_id"] not in seen:
            seen.add(h["website_id"])
            sources.append({"id": h["website_id"], "title": h["title"], "url": h["url"]})
    return {"answer": chat(msgs), "sources": sources}


def summarize(website_ids):
    ids = [i for i in (website_ids or list(store.sites)) if i in store.sites]
    if not ids:
        raise ValueError("No websites to summarize.")
    per = 14000 // len(ids)
    body = "\n\n".join(f"=== {store.sites[i]['title']} ({store.sites[i]['url']}) ===\n{store.sites[i]['text'][:per]}" for i in ids)
    prompt = ("Summarize the website content below. Respond ONLY with JSON: "
              '{"title": str, "overview": str, "key_points": [str], "topics": [str], '
              '"sections": [{"heading": str, "summary": str}], "summary": str}. '
              + ("Content covers several websites: give a combined summary and mention each site. " if len(ids) > 1 else "")
              + "Use only the provided content.\n\n" + body)
    raw = chat([{"role": "user", "content": prompt}], json_mode=True)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"title": "Summary", "overview": raw, "key_points": [], "topics": [], "sections": [], "summary": raw}
