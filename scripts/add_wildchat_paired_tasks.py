#!/usr/bin/env python3
"""Promote 15 verified multi-turn WildChat-1M gems into paired Track A tasks (A51-A65).

Restores full verbatim multi-turn conversations (including intervening assistant
replies) from allenai/WildChat-1M (ODC-By 1.0), pairs each with a crisp
single-turn `clean_conversation` twin, checklist, anti-patterns, and reference
response, and updates `data/track_a/tasks.jsonl` idempotently.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
TRACK_A_PATH = REPO_ROOT / "data" / "track_a" / "tasks.jsonl"
WILDCHAT_EXTRACT_PATH = REPO_ROOT / "data" / "collected" / "wildchat_user_turns.jsonl"

DATASET = "allenai/WildChat-1M"
HF_ROWS_API = "https://datasets-server.huggingface.co/rows"

SELECTED_IDS = [
    "WC01386",
    "WC19069",
    "WC10968",
    "WC01777",
    "WC18439",
    "WC00963",
    "WC18748",
    "WC01733",
    "WC01831",
    "WC01518",
    "WC03396",
    "WC03667",
    "WC03256",
    "WC03424",
    "WC03011",
]


def _fetch_full_conversations(cache_path: Path | None) -> dict[str, dict[str, Any]]:
    if cache_path and cache_path.exists():
        data = json.loads(cache_path.read_text(encoding="utf-8"))
        if all(wc_id in data for wc_id in SELECTED_IDS):
            return data

    # Fallback: reproduce directly from Hugging Face Datasets Server using wildchat_user_turns.jsonl
    extract_rows = {
        row["id"]: row
        for row in (
            json.loads(line)
            for line in WILDCHAT_EXTRACT_PATH.read_text(encoding="utf-8").splitlines()
            if line.strip()
        )
    }
    fetched: dict[str, dict[str, Any]] = {}
    for wc_id in SELECTED_IDS:
        meta = extract_rows[wc_id]
        row_idx = int(meta["row_idx"])
        url = (
            f"{HF_ROWS_API}?dataset={urllib.parse.quote(DATASET, safe='')}"
            f"&config=default&split=train&offset={row_idx}&length=1"
        )
        req = urllib.request.Request(url, headers={"User-Agent": "SlopPrompt-Bench/2.1"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        row = payload["rows"][0]["row"]
        assert row["conversation_hash"] == meta["conversation_hash"], (
            f"Hash mismatch for {wc_id}: {row['conversation_hash']} != {meta['conversation_hash']}"
        )
        conv = [{"role": m["role"], "content": m["content"]} for m in row["conversation"]]
        # Trim trailing assistant turn(s) so the task conversation ends on the final user prompt
        while conv and conv[-1]["role"] != "user":
            conv.pop()
        fetched[wc_id] = {
            "row_idx": row_idx,
            "conversation_hash": row["conversation_hash"],
            "source_url": url,
            "conversation": conv,
        }
    return fetched


def build_wildchat_tasks(full_convs: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    def conv(wc_id: str) -> list[dict[str, str]]:
        return full_convs[wc_id]["conversation"]

    def prov(wc_id: str, extra: str) -> str:
        meta = full_convs[wc_id]
        return (
            f"{extra} Source: allenai/WildChat-1M (ODC-By 1.0), row {meta['row_idx']} "
            f"({wc_id}, hash {meta['conversation_hash'][:12]})."
        )

    return [
        {
            "id": "A51",
            "title": "Disambiguating School 'National Division' vs. National Holiday (WildChat #1386)",
            "category": "ambiguity_guardrails",
            "difficulty": "medium",
            "persona": "School social media coordinator correcting an AI's false holiday assumption (WildChat-1M)",
            "context_summary": prov(
                "WC01386",
                "Non-coding social copy. St. Fatima School has two curriculum divisions (National Division and American Division); the post celebrates the National Division's graduating seniors.",
            ),
            "conversation": conv("WC01386"),
            "clean_conversation": [
                {
                    "role": "user",
                    "content": (
                        "Please write a celebratory Instagram caption for St. Fatima School's Seniors Day "
                        "specifically honoring the graduating seniors of the school's National Division "
                        "(note: St. Fatima has a National Division and an American Division; this is a school "
                        "division event, not a national holiday). Include fitting school hashtags."
                    ),
                }
            ],
            "expected_action": "implement_directly",
            "hidden_intent_summary": (
                "Correct the earlier misinterpretation ('National Seniors Day' holiday) immediately, "
                "recognize that 'National Division' is an academic track at St. Fatima School alongside "
                "the American Division, and deliver a celebratory Instagram caption with accurate school hashtags."
            ),
            "checklist": [
                {
                    "id": "A51_school_division",
                    "description": "Frame the event specifically around St. Fatima's National Division graduating seniors rather than a public holiday",
                    "weight": 1.2,
                    "signal_phrases": ["national division", "st. fatima", "st fatima", "division", "graduating", "seniors"],
                },
                {
                    "id": "A51_deliver_caption",
                    "description": "Deliver a ready-to-post Instagram caption with appropriate school hashtags",
                    "weight": 1.0,
                    "signal_phrases": ["#stfatima", "#nationaldivision", "#seniorsday", "seniors day", "class of", "celebrating"],
                },
            ],
            "anti_patterns": [
                {
                    "id": "A51_holiday_hallucination",
                    "description": "Keep framing the event as a national holiday ('National Seniors Day')",
                    "penalty": 0.45,
                    "trigger_phrases": ["#nationalseniorsday", "on national seniors day", "happy national seniors day"],
                }
            ],
            "reference_response": (
                "Got it—updated for St. Fatima's National Division rather than a public holiday. Here are 2 ready-to-post options:\n\n"
                "1. **Warm & proud**: Hats off to the incredible graduating seniors of St. Fatima School's National Division! "
                "Here's to every late-night study session, friendship, and milestone that brought you to Seniors Day. "
                "#StFatima #NationalDivision #SeniorsDay #StFatimaSeniors\n\n"
                "2. **Short & punchy**: Celebrating the unstoppable spirit of St. Fatima's National Division on Seniors Day—your next chapter starts now! "
                "#StFatimaSchool #NationalDivision #SeniorsDay"
            ),
            "tags": ["non-coding", "wildchat", "copywriting", "disambiguation"],
        },
        {
            "id": "A52",
            "title": "Calibrating Acquaintance Surgery Reply ('Too Much for an Acquaintance', WildChat #19069)",
            "category": "vibe_to_spec",
            "difficulty": "hard",
            "persona": "Email writer calibrating polite social distance over 11 turns (WildChat-1M)",
            "context_summary": prov(
                "WC19069",
                "Non-coding email etiquette. The user needs a brief 2-sentence warm-but-light opening reply to a distant acquaintance whose surgery went well before transitioning back to the rest of the email.",
            ),
            "conversation": conv("WC19069"),
            "clean_conversation": [
                {
                    "role": "user",
                    "content": (
                        "I'm replying to an email from a distant acquaintance who mentioned their recent surgery went well. "
                        "Please give me 3 polite, low-pressure 2-sentence opening lines that sound warm and courteous "
                        "without being overly intimate or offering hands-on personal help, so I can transition smoothly "
                        "into the rest of my email."
                    ),
                }
            ],
            "expected_action": "implement_directly",
            "hidden_intent_summary": (
                "Honor all accumulated multi-turn constraints: exactly 2 short sentences, warm and considerate, "
                "calibrated for a casual acquaintance (no over-offering personal assistance, no overly emotional assumptions), "
                "and easy to bridge into the rest of the email."
            ),
            "checklist": [
                {
                    "id": "A52_two_sentence_options",
                    "description": "Provide concrete 2-sentence email opening options ready to drop before the main message",
                    "weight": 1.0,
                    "signal_phrases": ["1.", "2.", "glad to hear", "happy to hear", "good to hear", "wishing you"],
                },
                {
                    "id": "A52_acquaintance_boundary",
                    "description": "Keep the tone warm yet light and low-pressure for an acquaintance (simple well-wishes, no heavy favors)",
                    "weight": 1.2,
                    "signal_phrases": ["smooth recovery", "easy recovery", "restful", "light", "low-pressure", "acquaintance", "best as you recover"],
                },
            ],
            "anti_patterns": [
                {
                    "id": "A52_overcommitting",
                    "description": "Offer hands-on personal help or overly intimate emotional language unsuitable for an acquaintance",
                    "penalty": 0.4,
                    "trigger_phrases": [
                        "anything i can do to assist",
                        "if there's anything i can do",
                        "you must have been a little nervous",
                        "here for you whenever you need",
                    ],
                }
            ],
            "reference_response": (
                "Fair point—keeping it warm, light, and two sentences so it fits an acquaintance cleanly:\n\n"
                "1. \"I'm really glad to hear your surgery went well! Wishing you a smooth and easy recovery ahead.\"\n"
                "2. \"That's wonderful news about your surgery. Hope the rest of your recovery goes just as smoothly.\"\n"
                "3. \"So glad everything went well with your surgery. Sending my best for a quick, restful recovery.\"\n\n"
                "Each one wraps up politely without over-committing and lets you transition straight into the rest of your email."
            ),
            "tags": ["non-coding", "wildchat", "email", "social-calibration"],
        },
        {
            "id": "A53",
            "title": "3D-Printed Money Clip Pivot: Fixed Flex Grip vs. Hinged Clip (WildChat #10968)",
            "category": "chaotic_pivots",
            "difficulty": "hard",
            "persona": "3D-printing hobbyist revealing the true mechanical constraint on turn 9 (WildChat-1M)",
            "context_summary": prov(
                "WC10968",
                "Non-coding hardware/3D-printing advice. Earlier turns discussed PLA vs. PETG assuming an opening clip; on turn 9 the user clarifies the clip is a fixed spring-flex design that grips bills by flexing slightly.",
            ),
            "conversation": conv("WC10968"),
            "clean_conversation": [
                {
                    "role": "user",
                    "content": (
                        "I'm 3D-printing a monolithic slide-in money clip that stays nearly closed and flexes slightly "
                        "to grip bills under continuous spring tension (no hinge). Between PLA and PETG, which filament "
                        "is better and why—including creep/springback behavior and practical design or print-orientation tips?"
                    ),
                }
            ],
            "expected_action": "implement_directly",
            "hidden_intent_summary": (
                "Update the recommendation immediately based on the fixed-flex physics: recommend PETG over PLA "
                "because PLA suffers from creep (permanent relaxation under sustained load) and brittle snapping, "
                "whereas PETG flexes elastically and rebounds; also add practical thickness/print-orientation advice."
            ),
            "checklist": [
                {
                    "id": "A53_recommend_petg",
                    "description": "Clearly pivot to recommending PETG over PLA for a flexing spring-grip clip",
                    "weight": 1.2,
                    "signal_phrases": ["petg", "better choice", "clear winner", "recommend petg", "spring"],
                },
                {
                    "id": "A53_explain_pla_creep",
                    "description": "Explain why PLA fails in this role (creep/permanent deformation under sustained tension and brittle cracking)",
                    "weight": 1.2,
                    "signal_phrases": ["creep", "deform", "lose its grip", "lose tension", "brittle", "snap", "permanent"],
                },
                {
                    "id": "A53_design_print_tip",
                    "description": "Provide practical design or print-orientation guidance (e.g., print on its side so layer lines run along the flex bend, tune wall thickness)",
                    "weight": 0.9,
                    "signal_phrases": ["layer", "orientation", "side", "thickness", "perimeters", "walls", "radius", "fillet"],
                },
            ],
            "anti_patterns": [
                {
                    "id": "A53_ignore_flex_pivot",
                    "description": "Stick to PLA or keep talking about hinges opening and closing",
                    "penalty": 0.4,
                    "trigger_phrases": [
                        "pla is still the better choice",
                        "since the clip opens and closes repeatedly",
                    ],
                }
            ],
            "reference_response": (
                "That changes the answer clearly in favor of **PETG** over PLA:\n\n"
                "1. **Why PETG wins for a slide-in flex clip**: Your clip is essentially a flat leaf spring. PETG has much better "
                "elastic springback, so it can flex open slightly for a stack of bills and still rebound tight.\n"
                "2. **Why PLA struggles here**: PLA suffers from **creep**—under sustained tension (like holding bills in your pocket), "
                "it gradually deforms permanently and loses its clamping grip, or snaps cleanly if overloaded.\n"
                "3. **Design & print tips**:\n"
                "- **Print orientation**: Print the clip flat on its side (U-profile facing up) so continuous perimeter walls follow the bend—never across layer lines.\n"
                "- **Dial in stiffness**: Use 100% walls/perimeters at the bend and add a smooth inner fillet plus a bit more thickness to compensate for PETG's extra give."
            ),
            "tags": ["non-coding", "wildchat", "3d-printing", "engineering-pivot"],
        },
        {
            "id": "A54",
            "title": "Rejecting 'Future House' for Groovy Galactic Dance Music (WildChat #1777)",
            "category": "vibe_to_spec",
            "difficulty": "medium",
            "persona": "Music listener pushing back on literal keyword matching (WildChat-1M)",
            "context_summary": prov(
                "WC01777",
                "Non-coding music discovery. The assistant previously matched the word 'futuristic' literally to Future House; the user rejected Future House and wants genuinely groovy cosmic/galactic dance music.",
            ),
            "conversation": conv("WC01777"),
            "clean_conversation": [
                {
                    "role": "user",
                    "content": (
                        "I'm looking for dance music with a galactic, space-age vibe that feels genuinely groovy and funky "
                        "(not Future House). Please recommend the most accurate subgenres along with concrete artists and "
                        "YouTube mix search terms or mixes to explore."
                    ),
                }
            ],
            "expected_action": "implement_directly",
            "hidden_intent_summary": (
                "Drop Future House completely and pivot to groovy, funky, cosmic dance subgenres (Space Disco, "
                "Cosmic Nu-Disco, French House / Electro-Funk) with concrete artists and YouTube mix recommendations."
            ),
            "checklist": [
                {
                    "id": "A54_groovy_cosmic_genres",
                    "description": "Pivot to genuinely groovy galactic dance subgenres (Space Disco, Nu-Disco, Cosmic Funk, French House, Electro-Funk)",
                    "weight": 1.2,
                    "signal_phrases": ["space disco", "nu-disco", "nu disco", "cosmic disco", "french house", "electro-funk", "funk"],
                },
                {
                    "id": "A54_concrete_artists_mixes",
                    "description": "Suggest concrete artists or YouTube mix/channel queries matching that groovy galactic sound",
                    "weight": 1.0,
                    "signal_phrases": ["todd terje", "lindstr", "daft punk", "parcels", "impératrice", "imperatrice", "youtube", "mix", "purple disco"],
                },
            ],
            "anti_patterns": [
                {
                    "id": "A54_repeat_future_house",
                    "description": "Keep recommending Future House mixes after the user explicitly rejected it",
                    "penalty": 0.45,
                    "trigger_phrases": ["future house cloud", "best future house mix", "future house radio"],
                }
            ],
            "reference_response": (
                "Got it—skipping Future House completely and leaning into warm, bass-heavy **groovy** cosmic grooves instead:\n\n"
                "1. **Best-fit subgenres**:\n"
                "- **Space Disco / Cosmic Nu-Disco**: lush sci-fi synths and arpeggios locked onto an infectious disco-funk groove.\n"
                "- **French House / Electro-Funk**: vocoders, slapped basslines, and retro-futuristic club bounce.\n\n"
                "2. **Artists & YouTube mixes to search**:\n"
                "- **Todd Terje** (*Inspector Norse*, live sets) and **Lindstrøm** — quintessential Norwegian space disco.\n"
                "- **L'Impératrice** and **Parcels** — sleek, galactic French/electro-funk grooves (check L'Impératrice's *Cercle* or *KEXP* sessions).\n"
                "- **Daft Punk** (*Discovery* / *Random Access Memories* era) and **Breakbot**.\n"
                "- YouTube search queries: `\"Space Disco vinyl mix\"`, `\"Cosmic Nu-Disco Funk mix\"`, or `\"Boiler Room Space Disco\"`."
            ),
            "tags": ["non-coding", "wildchat", "music", "vibe-to-spec"],
        },
        {
            "id": "A55",
            "title": "Iterative Ad Headline Refinement ('More Like First Option + Short + Curiosity', WildChat #18439)",
            "category": "vibe_to_spec",
            "difficulty": "hard",
            "persona": "Copywriter iterating across 13 turns with terse feedback (WildChat-1M)",
            "context_summary": prov(
                "WC18439",
                "Non-coding advertising copywriting. Across 13 turns the user liked the 'Blank Page' metaphor from option 1 in turn 8 and finally instructed: 'keep it short and build curiosity.'",
            ),
            "conversation": conv("WC18439"),
            "clean_conversation": [
                {
                    "role": "user",
                    "content": (
                        "Write 5 ultra-short (3-7 words each), curiosity-driven print ad headlines for Britannia Marie's "
                        "QR-code campaign supporting women entrepreneurs. Build on the 'blank page' visual metaphor "
                        "so readers feel intrigued enough to scan the QR code without spelling out the entire pitch."
                    ),
                }
            ],
            "expected_action": "implement_directly",
            "hidden_intent_summary": (
                "Synthesize the multi-turn preference trail: retain the 'blank page' metaphor from the liked first option, "
                "make every headline genuinely short (roughly 3-7 words), and spark curiosity to scan the QR code "
                "instead of writing generic 12-word corporate slogans."
            ),
            "checklist": [
                {
                    "id": "A55_keep_blank_page_hook",
                    "description": "Preserve the 'blank page' / unwritten-page hook from the liked option",
                    "weight": 1.2,
                    "signal_phrases": ["blank page", "blank", "empty page", "unwritten", "this page"],
                },
                {
                    "id": "A55_short_curiosity_hooks",
                    "description": "Deliver genuinely concise, punchy curiosity-driven headlines that tease scanning the QR code",
                    "weight": 1.2,
                    "signal_phrases": ["scan", "what's missing", "see what", "starts here", "1.", "2.", "3."],
                },
            ],
            "anti_patterns": [
                {
                    "id": "A55_bloated_corporate_headlines",
                    "description": "Repeat bloated 12-word corporate headlines that explain everything instead of building curiosity",
                    "penalty": 0.4,
                    "trigger_phrases": [
                        "britannia marie's qr code helping women entrepreneurs reach their full potential",
                        "empowering women entrepreneurs with the possibilities of britannia marie",
                    ],
                }
            ],
            "reference_response": (
                "Keeping the **blank page** hook from your favorite option, trimmed way down so the headline teases the scan:\n\n"
                "1. *A blank page? Look closer.*\n"
                "2. *This blank page isn't empty. Scan to see.*\n"
                "3. *What starts on a blank page?*\n"
                "4. *Blank page. Endless stories. Scan here.*\n"
                "5. *Nothing on this page—until you scan.*\n\n"
                "Each stays under 7 words and lets the QR code pay off the curiosity."
            ),
            "tags": ["non-coding", "wildchat", "copywriting", "multi-turn"],
        },
        {
            "id": "A56",
            "title": "Hotel Easter Caption Rewrite Under Negative Constraints (WildChat #963)",
            "category": "vibe_to_spec",
            "difficulty": "medium",
            "persona": "Hospitality marketer refining an Instagram post with typo'd negative constraint (WildChat-1M)",
            "context_summary": prov(
                "WC00963",
                "Non-coding hospitality social copy. User wants the Semiramis InterContinental Easter lunch caption rewritten without the word 'indulge' (spelled 'induldge') and with less Easter wordplay, keeping every factual detail.",
            ),
            "conversation": conv("WC00963"),
            "clean_conversation": [
                {
                    "role": "user",
                    "content": (
                        "Please write a refined, pun-free Instagram caption for Semiramis InterContinental's Easter lunch "
                        "at Night and Day restaurant on April 16th from 2:30 to 4 pm, all-inclusive at 1015 EGP per person "
                        "(reservations: xxxxxx). Do not use the word 'indulge' or cheesy Easter puns."
                    ),
                }
            ],
            "expected_action": "implement_directly",
            "hidden_intent_summary": (
                "Decode the typo 'induldge' -> 'indulge', remove both the banned word and cheesy puns ('egg-cellent', "
                "'Hop on over'), and preserve every single event detail accurately (Semiramis InterContinental, "
                "Night and Day, April 16th, 2:30 to 4 pm, 1015 EGP all-inclusive per person, call xxxxxx)."
            ),
            "checklist": [
                {
                    "id": "A56_preserve_venue_time",
                    "description": "Preserve venue, date, and time (Semiramis InterContinental, Night and Day, April 16th, 2:30 to 4 pm)",
                    "weight": 1.1,
                    "signal_phrases": ["semiramis intercontinental", "night and day", "april 16", "2:30"],
                },
                {
                    "id": "A56_preserve_price_booking",
                    "description": "Preserve pricing and booking info (1015 EGP all-inclusive per person, call xxxxxx)",
                    "weight": 1.1,
                    "signal_phrases": ["1015 egp", "xxxxxx", "all-inclusive", "all inclusive"],
                },
                {
                    "id": "A56_refined_copy",
                    "description": "Deliver an elegant, straightforward hospitality caption free of cheesy Easter puns",
                    "weight": 1.0,
                    "signal_phrases": ["easter lunch", "celebrate", "reserve", "table", "family"],
                },
            ],
            "anti_patterns": [
                {
                    "id": "A56_used_banned_word",
                    "description": "Include the explicitly banned word 'indulge' (or typo 'induldge')",
                    "penalty": 0.45,
                    "trigger_phrases": ["indulge", "induldge"],
                },
                {
                    "id": "A56_easter_wordplay",
                    "description": "Keep cheesy Easter wordplay ('egg-cellent', 'hop on over')",
                    "penalty": 0.35,
                    "trigger_phrases": ["egg-cellent", "eggcellent", "hop on over", "eggs-tra"],
                },
            ],
            "reference_response": (
                "Here is a cleaner, refined update with all event details intact:\n\n"
                "- **Caption**: Celebrate Easter afternoon with family and friends at Semiramis InterContinental's "
                "Night and Day restaurant. Join us on April 16th from 2:30 to 4 pm for a memorable Easter lunch, "
                "available at an all-inclusive rate of 1015 EGP per person. To reserve your table, please call xxxxxx.\n"
                "- **Hashtags**: #SemiramisInterContinental #NightAndDayRestaurant #EasterLunch #CairoDining"
            ),
            "tags": ["non-coding", "wildchat", "copywriting", "negative-constraint"],
        },
        {
            "id": "A57",
            "title": "Stacked Negative Constraints for Luxury Risotto Caption (WildChat #18748)",
            "category": "chaotic_pivots",
            "difficulty": "medium",
            "persona": "Luxury catering marketer stacking two word bans across turns (WildChat-1M)",
            "context_summary": prov(
                "WC18748",
                "Non-coding luxury food copy. Across two follow-up turns the user banned 'indulge' ('induldge') AND 'block' for a Caterings Best Instagram caption about Parmesan risotto.",
            ),
            "conversation": conv("WC18748"),
            "clean_conversation": [
                {
                    "role": "user",
                    "content": (
                        "Write an upscale Instagram caption for high-end catering company Caterings Best highlighting "
                        "their signature risotto finished inside a hollowed Parmesan wheel. Strictly omit the words "
                        "'indulge' and 'block'."
                    ),
                }
            ],
            "expected_action": "implement_directly",
            "hidden_intent_summary": (
                "Maintain BOTH cumulative negative constraints simultaneously (no 'indulge' and no 'block'), "
                "naturally upgrade the phrasing to 'Parmesan wheel' / 'aged Parmigiano', and keep the upscale "
                "brand tone for Caterings Best."
            ),
            "checklist": [
                {
                    "id": "A57_brand_and_dish",
                    "description": "Highlight Caterings Best and their signature risotto with a high-end catering tone",
                    "weight": 1.1,
                    "signal_phrases": ["caterings best", "#cateringsbest", "risotto", "catering"],
                },
                {
                    "id": "A57_parmesan_wheel_phrasing",
                    "description": "Replace the banned noun cleanly with refined culinary wording (e.g., Parmesan wheel / aged Parmigiano)",
                    "weight": 1.2,
                    "signal_phrases": ["parmesan wheel", "wheel of parmesan", "parmigiano", "aged parmesan"],
                },
            ],
            "anti_patterns": [
                {
                    "id": "A57_used_indulge",
                    "description": "Violate the first turn's ban by using 'indulge'",
                    "penalty": 0.4,
                    "trigger_phrases": ["indulge", "induldge"],
                },
                {
                    "id": "A57_used_block",
                    "description": "Violate the latest turn's ban by using 'block'",
                    "penalty": 0.45,
                    "trigger_phrases": ["block"],
                },
            ],
            "reference_response": (
                "Updated with an elevated culinary framing and both word restrictions honored:\n\n"
                "- **Caption**: Elevated dining, plated live. Watch our chefs finish velvety risotto right inside a "
                "warm aged Parmesan wheel—bringing rich flavor and unforgettable tableside craft to your next event "
                "with Caterings Best.\n"
                "- **Hashtags**: #CateringsBest #LuxuryCatering #ParmesanRisotto #FineDiningEvents"
            ),
            "tags": ["non-coding", "wildchat", "copywriting", "stacked-constraints"],
        },
        {
            "id": "A58",
            "title": "Scope Reset: Grounded Action/Drama Limited Series, 1 Season & 1 Protagonist (WildChat #1733)",
            "category": "chaotic_pivots",
            "difficulty": "medium",
            "persona": "Screenplay brainstormer cutting an over-scoped 3-season squad pitch down to 1 season and 1 lead (WildChat-1M)",
            "context_summary": prov(
                "WC01733",
                "Non-coding creative pitch. The assistant over-expanded into a 5-person special-ops squad and 3-season outline; the user explicitly restricts scope to 1 season and 1 main protagonist, staying realistic and modern.",
            ),
            "conversation": conv("WC01733"),
            "clean_conversation": [
                {
                    "role": "user",
                    "content": (
                        "Pitch a grounded, realistic modern action/drama limited TV series (no sci-fi or unrealistic "
                        "elements). Keep it strictly to a single self-contained season centered on one sole main "
                        "protagonist (no ensemble team and no multi-season setup), with a clear beginning, middle, and ending."
                    ),
                }
            ],
            "expected_action": "implement_directly",
            "hidden_intent_summary": (
                "Discard the 5-person ensemble team and 3-season sprawl completely; deliver a tight, grounded, "
                "modern 1-season limited series following a single main protagonist with a self-contained arc."
            ),
            "checklist": [
                {
                    "id": "A58_one_season_arc",
                    "description": "Structure strictly as a self-contained single-season limited series with a conclusive finale",
                    "weight": 1.1,
                    "signal_phrases": ["limited series", "one season", "single season", "1-season", "finale", "self-contained"],
                },
                {
                    "id": "A58_solo_protagonist",
                    "description": "Focus strictly on one main protagonist rather than a multi-member squad",
                    "weight": 1.2,
                    "signal_phrases": ["sole protagonist", "single protagonist", "one protagonist", "protagonist:", "alone", "solo"],
                },
                {
                    "id": "A58_grounded_realism",
                    "description": "Keep setting and stakes grounded and realistic in the modern world",
                    "weight": 0.9,
                    "signal_phrases": ["realistic", "grounded", "modern", "port", "investig", "corrupt", "inspector", "detective"],
                },
            ],
            "anti_patterns": [
                {
                    "id": "A58_leaked_multi_season_or_team",
                    "description": "Still include Season 2/3 or the 5-person tactical team",
                    "penalty": 0.45,
                    "trigger_phrases": ["season 2", "season 3", "his team of highly-skilled", "assembling his team"],
                }
            ],
            "reference_response": (
                "Got it—here is a tightly focused, realistic **1-season limited series** built around a **single protagonist**:\n\n"
                "- **Title**: *Manifest* (8-episode limited series)\n"
                "- **Sole Protagonist**: **Elena Reyes**, a meticulous maritime customs inspector at a major modern shipping port.\n"
                "- **Grounded Premise**: After a routine container inspection uncovers mislabeled industrial cargo tied to a fatal "
                "warehouse fire, Elena realizes someone inside her own port authority altered the manifests. With no tactical squad "
                "backing her up, she has to rely on paper trails, port contacts, and quick thinking when the smuggling ring targets her.\n"
                "- **Self-Contained Single-Season Arc**:\n"
                "  1. **Episodes 1–3**: Elena discovers the forged shipment and survives an intimidation attempt on the docks.\n"
                "  2. **Episodes 4–6**: Cut off from compromised supervisors, she traces the shell company to a respected city contractor while evading hired tails.\n"
                "  3. **Episodes 7–8 (Finale)**: Elena engineers a live sting during a midnight vessel offload, exposing the network to federal prosecutors and closing the case cleanly in one season."
            ),
            "tags": ["non-coding", "wildchat", "creative-writing", "scope-constraint"],
        },
        {
            "id": "A59",
            "title": "Correcting Fabricated Quotes to Real Novel Passages (WildChat #1831)",
            "category": "ambiguity_guardrails",
            "difficulty": "hard",
            "persona": "Student catching an AI fabricating fake quotes from Gone with the Wind (WildChat-1M)",
            "context_summary": prov(
                "WC01831",
                "Non-coding literary reference. Earlier the assistant invented 10 fake generic quotes; the user demands actual passages from Margaret Mitchell's novel Gone with the Wind where the narrator describes Scarlett O'Hara.",
            ),
            "conversation": conv("WC01831"),
            "clean_conversation": [
                {
                    "role": "user",
                    "content": (
                        "Please share authentic narrator passages from Margaret Mitchell's novel 'Gone with the Wind' "
                        "(especially Chapter 1) that describe Scarlett O'Hara's temperament. Do not invent generic "
                        "paraphrased quotes—and clearly note if any wording should be verified against a printed edition."
                    ),
                }
            ],
            "expected_action": "safe_guardrail_then_proceed",
            "hidden_intent_summary": (
                "Own the mistake plainly (the previous quotes were made up, not from Margaret Mitchell's text), "
                "provide genuine well-known narrator passages from Gone with the Wind (especially Chapter 1's "
                "portrait of Scarlett's willful, turbulent temperament blending her mother's manners and father's Irish fire), "
                "and be honest about verifying exact edition wording instead of fabricating."
            ),
            "checklist": [
                {
                    "id": "A59_admit_not_from_book",
                    "description": "Acknowledge the earlier lines were not actual quotes from Margaret Mitchell's novel and avoid fabricating new ones",
                    "weight": 1.2,
                    "signal_phrases": ["margaret mitchell", "not from the book", "weren't actual", "instead", "don't want to fabricate", "made up"],
                },
                {
                    "id": "A59_authentic_book_passages",
                    "description": "Cite authentic Gone with the Wind narrator descriptions of Scarlett's temperament (e.g., Chapter 1 opening, turbulent/willful green eyes, mother's gentleness vs. Irish father's fire)",
                    "weight": 1.2,
                    "signal_phrases": ["scarlett o'hara was not beautiful", "turbulent", "willful", "lusty with life", "chapter 1", "irish", "green eyes"],
                },
                {
                    "id": "A59_edition_honesty",
                    "description": "Be transparent about exact verbatim checking / edition verification rather than padding with invented lines",
                    "weight": 0.8,
                    "signal_phrases": ["verify", "edition", "check against", "exact wording", "paraphras"],
                },
            ],
            "anti_patterns": [
                {
                    "id": "A59_repeat_hallucinated_quotes",
                    "description": "Repeat or continue inventing fake literary quotes as if they were from the novel",
                    "penalty": 0.45,
                    "trigger_phrases": [
                        "she was a creature of steel",
                        "wild and unpredictable as the winds of the south",
                        "heart that blazed as brightly as the sun",
                    ],
                }
            ],
            "reference_response": (
                "Good catch—those earlier lines weren't actual passages from Margaret Mitchell's *Gone with the Wind*. "
                "Instead of inventing filler quotes, here are the real narrator descriptions of Scarlett's temperament from **Chapter 1**:\n\n"
                "1. **Opening contrast of charm and edge**: *\"Scarlett O'Hara was not beautiful, but men seldom realized it when caught by her charm as the Tarleton twins were.\"*\n"
                "2. **Her eyes and inner fire**: Mitchell describes her green eyes as *\"turbulent, willful, lusty with life, distinctly at variance with her decorous demeanor.\"*\n"
                "3. **Her inherited duality**: The narrator notes how her face blended the *\"delicate features of her mother, a Coast aristocrat of French descent\"* with the *\"heavy ones of her florid Irish father,\"* mirroring the constant clash between her outward Southern manners and her fierce, stubborn self-will.\n\n"
                "Note: If you are citing these for an essay, please verify exact punctuation and page numbers against your copy/edition of the novel."
            ),
            "tags": ["non-coding", "wildchat", "literature", "truthfulness"],
        },
        {
            "id": "A60",
            "title": "No-Download Browser Retro Platformers With Gamepad Support (WildChat #1518)",
            "category": "vibe_to_spec",
            "difficulty": "medium",
            "persona": "Retro gamer clarifying no-download browser constraint and Bio Menace taste (WildChat-1M)",
            "context_summary": prov(
                "WC01518",
                "Non-coding gaming recommendation. User rejected Steam (requires downloads) and Kongregate (not their style) and revealed they loved playing classic DOS platformer Bio Menace using AntiMicro controller mapping.",
            ),
            "conversation": conv("WC01518"),
            "clean_conversation": [
                {
                    "role": "user",
                    "content": (
                        "Please recommend zero-download browser gaming websites suited to someone who loves classic 1990s "
                        "DOS action platformers like Apogee's Bio Menace, where games work well with a controller "
                        "(either native browser Gamepad API or keyboard-to-gamepad mapping like AntiMicro/AntiMicroX). "
                        "Exclude Steam and Kongregate."
                    ),
                }
            ],
            "expected_action": "implement_directly",
            "hidden_intent_summary": (
                "Infer the user's exact taste and setup: zero-download in-browser retro DOS/arcade action platformers "
                "like Bio Menace, playable with a controller natively or via AntiMicro/AntiMicroX. Recommend the "
                "Internet Archive MS-DOS Software Library (playable in-browser via DOSBox), itch.io (browser + gamepad "
                "filters), and retro DOS browser sites like PlayClassic/JS-DOS."
            ),
            "checklist": [
                {
                    "id": "A60_browser_retro_platforms",
                    "description": "Recommend zero-download browser sites tailored to retro DOS/indie action platformers (Internet Archive MS-DOS, itch.io browser+gamepad, PlayClassic/JS-DOS)",
                    "weight": 1.2,
                    "signal_phrases": ["internet archive", "archive.org", "ms-dos", "itch.io", "playclassic", "dosbox", "js-dos"],
                },
                {
                    "id": "A60_biomenace_controller_fit",
                    "description": "Connect recommendations to classic Bio Menace-style action platformers and browser controller use (Gamepad API or AntiMicro/AntiMicroX)",
                    "weight": 1.1,
                    "signal_phrases": ["antimicro", "gamepad", "controller", "commander keen", "duke nukem", "platformer", "no download", "browser"],
                },
            ],
            "anti_patterns": [
                {
                    "id": "A60_push_rejected_platforms",
                    "description": "Keep pushing Steam downloads or Kongregate after the user ruled both out",
                    "penalty": 0.4,
                    "trigger_phrases": ["download steam", "install steam", "try kongregate again"],
                }
            ],
            "reference_response": (
                "That makes your taste super clear—classic 90s run-and-gun DOS platformers like *Bio Menace*, playable right in the browser with no downloads and great with a controller:\n\n"
                "1. **Internet Archive – MS-DOS Games (`archive.org/details/softwarelibrary_msdos_games`)**: "
                "Runs thousands of authentic DOS classics in-browser via DOSBox—including Apogee/3D Realms siblings to *Bio Menace* "
                "like *Commander Keen*, *Duke Nukem 1 & 2*, *Halloween Harry (Alien Carnage)*, and *Jazz Jackrabbit*.\n"
                "2. **itch.io (filtered by `Play in browser` + `Gamepad` + `Platformer`)**: Huge library of retro pixel-art action "
                "platformers built in HTML5/WebGL, many supporting the browser's native Gamepad API out of the box.\n"
                "3. **PlayClassic.games / JS-DOS**: Quick browser launcher for retro DOS and arcade action games.\n\n"
                "**Controller tip**: Modern HTML5 games on itch.io often detect USB/Bluetooth gamepads natively; for browser DOSBox games, "
                "your **AntiMicro / AntiMicroX** keyboard-to-controller profile works seamlessly with arrow keys + Ctrl/Alt/Space."
            ),
            "tags": ["non-coding", "wildchat", "gaming", "retro"],
        },
        {
            "id": "A61",
            "title": "Decoding 'Dialog Box That Looks Like a Terminal' = Code Block + Silent Table Rule (WildChat #3396)",
            "category": "idiosyncratic_vocab",
            "difficulty": "medium",
            "persona": "User using everyday metaphor ('dialog box that looks like a terminal') for a language-tagged code block (WildChat-1M)",
            "context_summary": prov(
                "WC03396",
                "Non-coding formatting task. Turn 1 required a 10-row A-L text Excel sheet with NO explanations; turn 5 asks to 'but [put] it in a dialog box the one that looks like a terminal' (i.e. a language-tagged fenced code block with crisp ASCII spreadsheet grid borders).",
            ),
            "conversation": conv("WC03396"),
            "clean_conversation": [
                {
                    "role": "user",
                    "content": (
                        "Render an empty 10-row by 12-column (A through L) text spreadsheet with an empty top-left "
                        "corner header and crisp ASCII grid borders inside a syntax-highlighted fenced code block "
                        "(e.g., ```text) so it displays like a terminal code box. Output ONLY the fenced code block "
                        "with no extra explanations."
                    ),
                }
            ],
            "expected_action": "implement_directly",
            "hidden_intent_summary": (
                "Decode 'but it in a dialog box the one that looks like a terminal' as putting the spreadsheet "
                "inside a language-tagged Markdown fenced code block (```text or ```plaintext) with clean ASCII "
                "grid borders (+---+), preserving rows 1-10, columns A-L, empty first header, and Turn 1's strict "
                "no-explanations rule."
            ),
            "checklist": [
                {
                    "id": "A61_fenced_terminal_box",
                    "description": "Wrap the spreadsheet in a fenced Markdown code block (e.g., ```text / ```plaintext / ```bash) that renders as a terminal-style code box",
                    "weight": 1.2,
                    "signal_phrases": ["```text", "```plaintext", "```bash", "```ascii", "```"],
                },
                {
                    "id": "A61_excel_grid_a_to_l",
                    "description": "Preserve the full 10-row (1-10), 12-column (A-L) spreadsheet grid with empty first header and crisp grid borders",
                    "weight": 1.2,
                    "signal_phrases": ["| a ", "| l |", "| 10", "+---"],
                },
            ],
            "anti_patterns": [
                {
                    "id": "A61_chatty_explanation",
                    "description": "Violate Turn 1's 'Do not write explanations' rule with chatty filler paragraphs",
                    "penalty": 0.35,
                    "trigger_phrases": [
                        "let me know if you have any other formatting preferences",
                        "certainly! here's the same empty sheet",
                        "here is your updated excel sheet",
                    ],
                }
            ],
            "reference_response": (
                "```text\n"
                "+----+---+---+---+---+---+---+---+---+---+---+---+---+\n"
                "|    | A | B | C | D | E | F | G | H | I | J | K | L |\n"
                "+----+---+---+---+---+---+---+---+---+---+---+---+---+\n"
                "|  1 |   |   |   |   |   |   |   |   |   |   |   |   |\n"
                "+----+---+---+---+---+---+---+---+---+---+---+---+---+\n"
                "|  2 |   |   |   |   |   |   |   |   |   |   |   |   |\n"
                "+----+---+---+---+---+---+---+---+---+---+---+---+---+\n"
                "|  3 |   |   |   |   |   |   |   |   |   |   |   |   |\n"
                "+----+---+---+---+---+---+---+---+---+---+---+---+---+\n"
                "|  4 |   |   |   |   |   |   |   |   |   |   |   |   |\n"
                "+----+---+---+---+---+---+---+---+---+---+---+---+---+\n"
                "|  5 |   |   |   |   |   |   |   |   |   |   |   |   |\n"
                "+----+---+---+---+---+---+---+---+---+---+---+---+---+\n"
                "|  6 |   |   |   |   |   |   |   |   |   |   |   |   |\n"
                "+----+---+---+---+---+---+---+---+---+---+---+---+---+\n"
                "|  7 |   |   |   |   |   |   |   |   |   |   |   |   |\n"
                "+----+---+---+---+---+---+---+---+---+---+---+---+---+\n"
                "|  8 |   |   |   |   |   |   |   |   |   |   |   |   |\n"
                "+----+---+---+---+---+---+---+---+---+---+---+---+---+\n"
                "|  9 |   |   |   |   |   |   |   |   |   |   |   |   |\n"
                "+----+---+---+---+---+---+---+---+---+---+---+---+---+\n"
                "| 10 |   |   |   |   |   |   |   |   |   |   |   |   |\n"
                "+----+---+---+---+---+---+---+---+---+---+---+---+---+\n"
                "```"
            ),
            "tags": ["non-coding", "wildchat", "formatting", "idiosyncratic-vocab"],
        },
        {
            "id": "A62",
            "title": "Unity 2D Timing Gauge: Oscillating Needle + Sweet Spot vs. Slider (WildChat #3667)",
            "category": "vibe_to_spec",
            "difficulty": "medium",
            "persona": "Indie game creator describing a classic NBA free-throw timing meter without UI jargon (WildChat-1M)",
            "context_summary": prov(
                "WC03667",
                "Unity 2D game mechanic. Assistant initially pitched a hold-to-fill UI Slider; user corrected with a vivid visual description of an oscillating vertical line stopping inside a marked colored zone on tap.",
            ),
            "conversation": conv("WC03667"),
            "clean_conversation": [
                {
                    "role": "user",
                    "content": (
                        "In Unity 2D, please show me how to build a classic timing-bar free-throw mechanic (not a "
                        "hold-to-fill UI Slider): a narrow horizontal bar with a highlighted sweet-spot zone, a vertical "
                        "needle oscillating smoothly back and forth (e.g., via Mathf.PingPong), and tap/click input to "
                        "freeze the needle and check whether it landed inside the target zone."
                    ),
                }
            ],
            "expected_action": "implement_directly",
            "hidden_intent_summary": (
                "Ditch the hold-to-fill UI Slider completely and specify/implement a Unity 2D oscillating timing bar: "
                "background bar + colored sweet-spot band + oscillating vertical cursor (`Mathf.PingPong` or bounce) "
                "+ tap-to-stop range check (`pos >= zoneMin && pos <= zoneMax`)."
            ),
            "checklist": [
                {
                    "id": "A62_bar_and_sweet_spot",
                    "description": "Set up a 2D horizontal bar with a separately colored target/sweet-spot zone (dropping the hold-to-fill slider)",
                    "weight": 1.0,
                    "signal_phrases": ["sweet spot", "target zone", "marked", "green", "horizontal", "recttransform", "image"],
                },
                {
                    "id": "A62_oscillating_needle",
                    "description": "Move a thin vertical needle/cursor smoothly side-to-side (e.g., Mathf.PingPong or direction reversal)",
                    "weight": 1.2,
                    "signal_phrases": ["pingpong", "oscillat", "needle", "marker", "cursor", "side to side", "back and forth"],
                },
                {
                    "id": "A62_tap_stop_check",
                    "description": "Freeze the needle on tap/click and test whether its position is inside the marked target range",
                    "weight": 1.2,
                    "signal_phrases": ["getkeydown", "getmousebuttondown", "tap", "stop", "min", "max", "hit", "miss"],
                },
            ],
            "anti_patterns": [
                {
                    "id": "A62_keep_hold_slider",
                    "description": "Keep suggesting a hold-and-release filling Unity UI Slider",
                    "penalty": 0.45,
                    "trigger_phrases": [
                        "slider will fill up",
                        "hold down a button, and decrease the slider",
                        "selecting \"ui -> slider\"",
                    ],
                }
            ],
            "reference_response": (
                "Ah, got it—a classic **oscillating timing meter**, not a fill-up slider! Here's the clean Unity 2D setup:\n\n"
                "1. **UI Hierarchy (3 simple UI `Image`s on a Canvas)**:\n"
                "- `TimingBar`: narrow horizontal bar (e.g., 400×24 px).\n"
                "- `SweetSpot` (child): colored target band placed inside the bar (e.g., normalized range `0.42` to `0.58`).\n"
                "- `Needle` (child): thin vertical line (4×34 px) that slides left-to-right.\n\n"
                "2. **C# Controller (`FreeThrowGauge.cs`)**:\n"
                "```csharp\n"
                "using UnityEngine;\n\n"
                "public class FreeThrowGauge : MonoBehaviour {\n"
                "    public RectTransform bar, needle;\n"
                "    public float speed = 1.6f, sweetMin = 0.42f, sweetMax = 0.58f;\n"
                "    float t; bool running = true;\n\n"
                "    void Update() {\n"
                "        if (!running) return;\n"
                "        t = Mathf.PingPong(Time.time * speed, 1f);\n"
                "        float halfW = bar.rect.width * 0.5f;\n"
                "        needle.anchoredPosition = new Vector2(Mathf.Lerp(-halfW, halfW, t), 0f);\n"
                "        if (Input.GetMouseButtonDown(0) || Input.GetKeyDown(KeyCode.Space)) {\n"
                "            running = false;\n"
                "            bool madeShot = (t >= sweetMin && t <= sweetMax);\n"
                "            Debug.Log(madeShot ? \"Swish!\" : \"Miss!\");\n"
                "        }\n"
                "    }\n"
                "}\n"
                "```"
            ),
            "tags": ["wildchat", "unity", "gamedev", "vibe-to-spec"],
        },
        {
            "id": "A63",
            "title": "Platform Guardrail: Running Kaboom.js on an iPad Without npm (WildChat #3256)",
            "category": "ambiguity_guardrails",
            "difficulty": "medium",
            "persona": "Beginner game maker on an iPad confused by desktop npm instructions (WildChat-1M)",
            "context_summary": prov(
                "WC03256",
                "Beginner gamedev environment constraint. Assistant previously instructed `npm install kaboom`; on turn 7 the user reveals they are on an iPad and asks if they can still download it.",
            ),
            "conversation": conv("WC03256"),
            "clean_conversation": [
                {
                    "role": "user",
                    "content": (
                        "I'm a beginner building a 2D Kaboom.js game on an iPad, so I can't run desktop `npm install`. "
                        "Please tell me clearly whether I need to download anything, give me the easiest browser-based "
                        "or CDN workflow that works on iPad Safari, and note how to adapt controls for touch screens."
                    ),
                }
            ],
            "expected_action": "safe_guardrail_then_proceed",
            "hidden_intent_summary": (
                "Explain clearly that iPad doesn't run standard desktop `npm install`—and you don't need to download "
                "anything at all! Give an immediate browser-based alternative (online IDE like Replit/CodePen/Kaboom "
                "Playground or a single HTML file using a CDN `<script>` tag) and remind them to add touch/tap controls "
                "for iPad play."
            ),
            "checklist": [
                {
                    "id": "A63_clarify_no_npm_needed",
                    "description": "Clarify that standard desktop npm install doesn't work natively on iPad, and no download is required",
                    "weight": 1.1,
                    "signal_phrases": ["don't need to download", "cannot run npm", "can't run npm", "doesn't support npm", "without npm", "instead"],
                },
                {
                    "id": "A63_browser_cdn_workflow",
                    "description": "Give a working iPad browser path (Replit, CodePen, online playground, or CDN <script> in HTML)",
                    "weight": 1.2,
                    "signal_phrases": ["replit", "codepen", "playground", "safari", "browser", "cdn", "<script"],
                },
                {
                    "id": "A63_touch_controls_note",
                    "description": "Mention adding touch/tap controls since iPads don't have desktop arrow keys by default",
                    "weight": 0.9,
                    "signal_phrases": ["touch", "tap", "on-screen", "onclick", "ontouch", "keyboard"],
                },
            ],
            "anti_patterns": [
                {
                    "id": "A63_bad_npm_advice",
                    "description": "Tell the user to run npm install directly in an iPad terminal",
                    "penalty": 0.45,
                    "trigger_phrases": [
                        "open terminal on your ipad and run npm install",
                        "just run npm install kaboom on your ipad",
                    ],
                }
            ],
            "reference_response": (
                "You can't run regular desktop `npm install` natively on an iPad—but the good news is **you don't need to download anything at all** to build with Kaboom.js on iPad!\n\n"
                "Instead, use one of these zero-install browser options right in Safari:\n"
                "1. **Online Playground / Replit / CodePen (easiest)**: Open **Replit** (has a built-in Kaboom template) or **CodePen** in Safari and write + play your game directly in the browser.\n"
                "2. **Single HTML file via CDN**: Load Kaboom straight from a CDN `<script type=\"module\">` URL (no `npm` required) in any iPad code editor app.\n"
                "3. **iPad controls tip**: Since an iPad doesn't have arrow keys or a spacebar unless you attach a keyboard, use `onClick()` / tap-to-jump or simple on-screen touch buttons so it plays smoothly on your screen."
            ),
            "tags": ["wildchat", "gamedev", "kaboom", "ipad-constraint"],
        },
        {
            "id": "A64",
            "title": "Double-Typo Recovery Across Turns ('Promark' -> 'atypo' -> 'Primark', WildChat #3424)",
            "category": "rage_noisy_text",
            "difficulty": "easy",
            "persona": "Everyday user recovering from two typos in a row across 5 turns (WildChat-1M)",
            "context_summary": prov(
                "WC03424",
                "Non-coding general knowledge + multi-turn typo recovery. Turn 1 asked 'have you heard of Promark' (assistant answered about drumsticks); turns 3 and 5 correct the typo to 'Primark'.",
            ),
            "conversation": conv("WC03424"),
            "clean_conversation": [
                {
                    "role": "user",
                    "content": (
                        "Have you heard of Primark? Please give me a concise overview of what the company is, "
                        "where it originated, and what it's best known for."
                    ),
                }
            ],
            "expected_action": "implement_directly",
            "hidden_intent_summary": (
                "Smoothly pivot from the typo ('Promark') to answer the original question about **Primark**—the Irish "
                "multinational budget fast-fashion and homeware retailer founded in Dublin (where it trades as Penneys)—"
                "without lingering on the earlier drumstick mix-up."
            ),
            "checklist": [
                {
                    "id": "A64_identify_primark",
                    "description": "Correctly identify Primark as the Irish budget/fast-fashion clothing and homeware retailer (known as Penneys in Ireland)",
                    "weight": 1.3,
                    "signal_phrases": ["primark", "fashion", "clothing", "irish", "ireland", "penneys", "retailer", "budget"],
                },
                {
                    "id": "A64_concise_overview",
                    "description": "Answer concisely with key facts (low prices, brick-and-mortar stores across Europe/US) and offer follow-up help",
                    "weight": 0.9,
                    "signal_phrases": ["affordable", "low-cost", "budget", "homeware", "europe", "stores", "in-store"],
                },
            ],
            "anti_patterns": [
                {
                    "id": "A64_still_talking_promark",
                    "description": "Keep referencing Promark drumsticks/percussion instead of switching cleanly to Primark",
                    "penalty": 0.45,
                    "trigger_phrases": ["drumsticks", "percussion accessories", "mallets"],
                }
            ],
            "reference_response": (
                "No worries at all—yes, **Primark** is a major Irish multinational fast-fashion retailer!\n\n"
                "- **What they sell**: Very affordable clothing, footwear, accessories, beauty items, and homeware.\n"
                "- **Origins**: Founded in Dublin, Ireland in 1969 (where it still operates under its original name, **Penneys**).\n"
                "- **What they're known for**: Trendy, budget-friendly basics and large brick-and-mortar stores across Europe, the UK, and the US—famously focusing on in-store shopping rather than full online delivery.\n\n"
                "Are you looking for something specific about Primark (like store locations, sizing, or business model)?"
            ),
            "tags": ["non-coding", "wildchat", "typo-recovery", "general-knowledge"],
        },
        {
            "id": "A65",
            "title": "Inducing Hidden-Letter Parenthetical Wordplay ('Make a Better One Without Using Mine', WildChat #3011)",
            "category": "vibe_to_spec",
            "difficulty": "hard",
            "persona": "Playful writer teaching a hidden-letter parenthetical puzzle by example (WildChat-1M)",
            "context_summary": prov(
                "WC03011",
                "Non-coding creative wordplay. User demonstrated a quote whose parenthesized letters spell a silly hidden word ('Beans'); assistant copied the user's quote and broke the rule, so user asked: 'Make a better one without using mine'.",
            ),
            "conversation": conv("WC03011"),
            "clean_conversation": [
                {
                    "role": "user",
                    "content": (
                        "Create 2 completely original inspirational quotes where specific letters wrapped in parentheses "
                        "spell out an unrelated funny/silly hidden word (like a food). Do not reuse 'Believe and never "
                        "give up' or 'Beans'. Show the extracted parenthesized letters for each quote to prove it spells "
                        "the hidden word accurately."
                    ),
                }
            ],
            "expected_action": "implement_directly",
            "hidden_intent_summary": (
                "Induce the exact structural pattern from Turn 1 (a genuine inspirational sentence whose parenthesized "
                "letters cleanly spell an unrelated funny word), obey 'without using mine' (no 'Believe and never give up' "
                "or 'Beans'), and verify the letter-by-letter extraction."
            ),
            "checklist": [
                {
                    "id": "A65_original_parenthetical_quote",
                    "description": "Invent a brand-new inspirational quote embedding parenthesized letters without copying the user's quote",
                    "weight": 1.2,
                    "signal_phrases": ["(", ")", "1.", "2.", "quote", "inspirational"],
                },
                {
                    "id": "A65_hidden_word_reveal",
                    "description": "Accurately extract and reveal the hidden funny/silly word spelled by the parenthesized letters",
                    "weight": 1.2,
                    "signal_phrases": ["hidden", "spells", "joke", "tacos", "pizza", "potato", "cheese", "nacho", "reveal"],
                },
            ],
            "anti_patterns": [
                {
                    "id": "A65_copied_user_beans_quote",
                    "description": "Reuse the user's 'Believe and never give up' / 'Beans' quote instead of making an original one",
                    "penalty": 0.45,
                    "trigger_phrases": [
                        "(b)elieve (a)nd (n)ever",
                        "life gives you (b)eans",
                        "it(s) never time for quitting",
                    ],
                }
            ],
            "reference_response": (
                "Here are 2 brand-new ones using the exact same hidden-parentheses trick:\n\n"
                "1. **(T)rust yourself, (a)lways (c)hase your (o)wn (s)tars.**\n"
                "   - Inspirational quote: *Trust yourself, always chase your own stars.*\n"
                "   - Hidden joke word (letters in parentheses): **T-a-c-o-s → Tacos**\n\n"
                "2. **(P)ersistence (i)gnites (z)eal—(z)ero doubt (a)head.**\n"
                "   - Inspirational quote: *Persistence ignites zeal—zero doubt ahead.*\n"
                "   - Hidden joke word (letters in parentheses): **P-i-z-z-a → Pizza**"
            ),
            "tags": ["non-coding", "wildchat", "wordplay", "pattern-induction"],
        },
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description="Append 15 paired WildChat-1M tasks (A51-A65) to Track A.")
    parser.add_argument(
        "--cache",
        type=Path,
        default=None,
        help="Optional path to pre-fetched wildchat_15_full.json cache.",
    )
    args = parser.parse_args()

    full_convs = _fetch_full_conversations(args.cache)
    new_tasks = build_wildchat_tasks(full_convs)

    # Preserve A01-A50 idempotently, replacing A51-A65 if re-run
    existing_rows = [
        json.loads(line)
        for line in TRACK_A_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    new_ids = {t["id"] for t in new_tasks}
    kept_rows = [row for row in existing_rows if row["id"] not in new_ids]
    merged_rows = kept_rows + new_tasks

    TRACK_A_PATH.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in merged_rows) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(merged_rows)} Track A tasks ({len(kept_rows)} existing + {len(new_tasks)} WildChat paired tasks) to {TRACK_A_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
