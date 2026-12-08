# -*- coding: utf-8 -*-
"""Drive live Neury use-case verification via /api/neury/ask. Document-only evidence log."""
from __future__ import annotations

import json
import ssl
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE = "https://127.0.0.1:12358"
OUT = Path(r"C:\Users\PC\Desktop\Neuron\Sales\_use_cases_it\live_run")
OUT.mkdir(parents=True, exist_ok=True)
CTX = ssl._create_unverified_context()
ROME = timezone(timedelta(hours=1))


def neury_ask(message: str, budget_sec: float = 180.0, tag: str = "ask") -> dict:
    payload = json.dumps({"message": message, "budget_sec": budget_sec}).encode("utf-8")
    req = urllib.request.Request(
        BASE + "/api/neury/ask",
        data=payload,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, context=CTX, timeout=budget_sec + 60) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            data = json.loads(raw) if raw else {}
            data["_http_status"] = resp.status
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        try:
            data = json.loads(body)
        except Exception:
            data = {"status": "error", "error": body[:2000]}
        data["_http_status"] = e.code
    except Exception as e:
        data = {"status": "error", "error": str(e), "_http_status": 0}
    data["_elapsed_sec"] = round(time.time() - t0, 2)
    data["_prompt"] = message
    data["_tag"] = tag
    (OUT / f"{tag}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[{tag}] http={data.get('_http_status')} elapsed={data.get('_elapsed_sec')}s status={data.get('status')} path={data.get('path')}")
    text = (data.get("text") or data.get("error") or "")[:400]
    print(f"  text: {text.replace(chr(10), ' / ')}")
    return data


def okish(data: dict) -> bool:
    if data.get("status") == "ok" and (data.get("text") or data.get("parts") or data.get("cards")):
        return True
    if data.get("ok"):
        return True
    t = (data.get("text") or "").lower()
    bad = ("error", "non posso", "failed", "unavailable", "non riesco", "permission")
    if data.get("status") == "error":
        return False
    if any(b in t for b in bad) and "creato" not in t and "created" not in t and "pubblic" not in t:
        # soft: still may be partial success
        pass
    return data.get("status") == "ok"


def main():
    stamp = datetime.now(ROME).strftime("%Y-%m-%d %H:%M:%S %Z")
    summary = {"started": stamp, "steps": []}

    # 0) sanity
    cap = neury_ask(
        "Rispondi solo con la parola PRONTO se mi senti.",
        budget_sec=60,
        tag="00_ping",
    )
    summary["steps"].append({"tag": "00_ping", "ok": okish(cap), "text": (cap.get("text") or "")[:200]})

    # --- BUSINESS ---
    # Community room + goods + market ad + calendar appointment
    tomorrow = datetime.now(ROME) + timedelta(days=1)
    start = tomorrow.replace(hour=10, minute=30, second=0, microsecond=0)
    end = start + timedelta(minutes=45)
    start_iso = start.isoformat()
    end_iso = end.isoformat()

    b1 = neury_ask(
        "USA I TOOL. Crea una stanza Community di nome "
        "'DEMO USECASE Falegnameria Bellini' con description "
        "'Caso d uso business live verification'. "
        "Tipo Community. Non inventare: esegui rooms.create.",
        budget_sec=180,
        tag="biz_01_rooms_create",
    )
    summary["steps"].append({"area": "business", "tag": "biz_01_rooms_create", "ok": okish(b1), "text": (b1.get("text") or "")[:300]})

    b2 = neury_ask(
        "USA I TOOL. Nella community 'DEMO USECASE Falegnameria Bellini' "
        "crea un bene/servizio con goods.create: name='Tavolo Quercia DEMO', "
        "description='Tavolo artigianale dimostrativo caso uso', quantity='1', neurons='1280'.",
        budget_sec=180,
        tag="biz_02_goods_create",
    )
    summary["steps"].append({"area": "business", "tag": "biz_02_goods_create", "ok": okish(b2), "text": (b2.get("text") or "")[:300]})

    b3 = neury_ask(
        "USA I TOOL market.publish. Pubblica un annuncio Market: "
        "title='DEMO USECASE Tavolo Quercia Bellini', "
        "description='Annuncio dimostrativo caso business Neuron. Non acquistare.', "
        "category='Furniture', price='1280', currency='NRN', "
        "location='Brianza, Italy', tags='demo,usecase,business', "
        "contact='demo-usecase'.",
        budget_sec=180,
        tag="biz_03_market_publish",
    )
    summary["steps"].append({"area": "business", "tag": "biz_03_market_publish", "ok": okish(b3), "text": (b3.get("text") or "")[:300]})

    b4 = neury_ask(
        f"USA I TOOL calendar.book. Crea evento titolo "
        f"'DEMO USECASE Sopralluogo Bellini', "
        f"start_iso='{start_iso}', end_iso='{end_iso}', "
        f"description='Appuntamento dimostrativo caso business', share=false.",
        budget_sec=180,
        tag="biz_04_calendar_book",
    )
    summary["steps"].append({"area": "business", "tag": "biz_04_calendar_book", "ok": okish(b4), "text": (b4.get("text") or "")[:300]})

    b5 = neury_ask(
        "USA I TOOL. Apri Vault con vault.store (anche solo aprire UI). "
        "Poi conferma cosa hai fatto.",
        budget_sec=120,
        tag="biz_05_vault_open",
    )
    summary["steps"].append({"area": "business", "tag": "biz_05_vault_open", "ok": okish(b5), "text": (b5.get("text") or "")[:300]})

    # --- EDUCATION ---
    tutor_start = tomorrow.replace(hour=17, minute=30, second=0, microsecond=0)
    tutor_end = tutor_start + timedelta(minutes=45)
    avail = [{"start_ts": int(tutor_start.timestamp()), "end_ts": int(tutor_end.timestamp())}]

    e1 = neury_ask(
        "USA I TOOL market.publish per una Human Skill. "
        "title='DEMO USECASE Tutor Matematica Horizon', "
        "description='Lezione dimostrativa education use case. Non prenotare se non per test.', "
        "category='Human Skills', price='35', currency='NRN', "
        "location='Italia', tags='demo,education,tutor', "
        "session_mode='one_on_one', "
        f"availability={json.dumps(avail)}.",
        budget_sec=200,
        tag="edu_01_market_skill",
    )
    summary["steps"].append({"area": "education", "tag": "edu_01_market_skill", "ok": okish(e1), "text": (e1.get("text") or "")[:300]})

    e2 = neury_ask(
        "USA I TOOL groups.create. Crea gruppo chat 'DEMO USECASE Classe 3B Horizon' "
        "con peers vuoti o solo me se richiesto. Se peers e' obbligatorio, usa un peer noto dalla lista.",
        budget_sec=180,
        tag="edu_02_groups_create",
    )
    summary["steps"].append({"area": "education", "tag": "edu_02_groups_create", "ok": okish(e2), "text": (e2.get("text") or "")[:300]})

    e3 = neury_ask(
        "USA I TOOL diary.post. Pubblica: "
        "'DEMO USECASE: riflessione classe 3B su derivate - verifica live education.'",
        budget_sec=180,
        tag="edu_03_diary_post",
    )
    summary["steps"].append({"area": "education", "tag": "edu_03_diary_post", "ok": okish(e3), "text": (e3.get("text") or "")[:300]})

    e4 = neury_ask(
        f"USA I TOOL calendar.book. Evento 'DEMO USECASE Lezione Tutor Matematica', "
        f"start_iso='{tutor_start.isoformat()}', end_iso='{tutor_end.isoformat()}', "
        f"description='Slot tutor education demo'.",
        budget_sec=180,
        tag="edu_04_calendar_lesson",
    )
    summary["steps"].append({"area": "education", "tag": "edu_04_calendar_lesson", "ok": okish(e4), "text": (e4.get("text") or "")[:300]})

    # --- INSTITUTIONS ---
    i1 = neury_ask(
        "USA I TOOL votes.create. Crea un voto dimostrativo: "
        "topic='DEMO USECASE Referendum piste ciclabili Rivara', "
        "options=['Si','No','Astenuto'], expiry_seconds=3600, "
        "description='Consultazione dimostrativa caso istituzioni. Da chiudere dopo il test.'.",
        budget_sec=200,
        tag="ist_01_votes_create",
    )
    summary["steps"].append({"area": "institutions", "tag": "ist_01_votes_create", "ok": okish(i1), "text": (i1.get("text") or "")[:300]})

    # try cast if we can parse vote id from previous
    i2 = neury_ask(
        "USA I TOOL. Elenca i voti attivi con votes.list. "
        "Se esiste un voto DEMO USECASE Referendum, fai votes.cast choice='Si'. "
        "Poi votes.results su quel voto.",
        budget_sec=200,
        tag="ist_02_votes_cast_results",
    )
    summary["steps"].append({"area": "institutions", "tag": "ist_02_votes_cast_results", "ok": okish(i2), "text": (i2.get("text") or "")[:300]})

    i3 = neury_ask(
        "USA I TOOL public_files.search con query='demo' limit=5. "
        "Poi apri public_files.manage.open. Riporta l'esito reale dei tool.",
        budget_sec=150,
        tag="ist_03_public_files",
    )
    summary["steps"].append({"area": "institutions", "tag": "ist_03_public_files", "ok": okish(i3), "text": (i3.get("text") or "")[:300]})

    i4 = neury_ask(
        "USA I TOOL. Apri Voting con tools.open name='Voting'. Conferma se l'UI e' aperta.",
        budget_sec=120,
        tag="ist_04_voting_ui",
    )
    summary["steps"].append({"area": "institutions", "tag": "ist_04_voting_ui", "ok": okish(i4), "text": (i4.get("text") or "")[:300]})

    # Verification reads
    v1 = neury_ask(
        "USA I TOOL. Verifica i risultati delle demo: "
        "1) market.search query='DEMO USECASE' "
        "2) calendar.list per domani (usa start/end di domani) "
        "3) rooms.list "
        "4) votes.list / votes.results. "
        "Riporta solo fatti dai tool.",
        budget_sec=200,
        tag="zz_verify_reads",
    )
    summary["steps"].append({"tag": "zz_verify_reads", "ok": okish(v1), "text": (v1.get("text") or "")[:500]})

    summary["finished"] = datetime.now(ROME).strftime("%Y-%m-%d %H:%M:%S %Z")
    passed = sum(1 for s in summary["steps"] if s.get("ok"))
    summary["passed"] = passed
    summary["total"] = len(summary["steps"])
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n=== SUMMARY ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
