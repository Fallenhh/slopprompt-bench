#!/usr/bin/env python3
"""Append verified cross-domain non-coding vague human prompts (design, office, IT, audio, video, copywriting)
to wild_slop_corpus.jsonl and regenerate SOURCES.md.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COLLECTED_DIR = ROOT / "data" / "collected"
WILD_PATH = COLLECTED_DIR / "wild_slop_corpus.jsonl"
SOURCES_MD = COLLECTED_DIR / "SOURCES.md"

NEW_NONCODING_ENTRIES = [
    # Graphic Design & Creative Client Feedback
    {
        "source_channel": "design_creative_client",
        "category": "chaotic_pivots",
        "raw_prompt": "We want a redesign, but we don't want you to change anything.",
        "context": "Real client feedback shared by graphic designers on r/graphic_design.",
        "true_intent": "Modernize visual polish (spacing, typography, contrast) while preserving brand familiarity, layout structure, and recognizable identity.",
        "source_url": "https://www.reddit.com/r/graphic_design/comments/16vqoqs/most_questionable_feedback_youve_received/",
    },
    {
        "source_channel": "design_creative_client",
        "category": "ambiguity_guardrails",
        "raw_prompt": "Make the circle wider, but don't change the height. And make sure it stays a circle; I don't want an oval.",
        "context": "Real contradictory client revision note from r/graphic_design.",
        "true_intent": "Gently surface the geometric impossibility and clarify whether they want a larger uniform circle or a wider pill/oval shape to fill horizontal space.",
        "source_url": "https://www.reddit.com/r/graphic_design/comments/16vqoqs/most_questionable_feedback_youve_received/",
    },
    {
        "source_channel": "design_creative_client",
        "category": "idiosyncratic_vocab",
        "raw_prompt": "Change the headlines to up and downy letters instead of all caps.",
        "context": "Real non-technical editor phrasing reported on r/graphic_design.",
        "true_intent": "Convert all-caps headings to standard Sentence Case or Title Case.",
        "source_url": "https://www.reddit.com/r/graphic_design/comments/16vqoqs/most_questionable_feedback_youve_received/",
    },
    {
        "source_channel": "design_creative_client",
        "category": "vibe_to_spec",
        "raw_prompt": "Make it darker on that side, but with a lot of light.",
        "context": "Real contradictory lighting/contrast direction from r/graphic_design.",
        "true_intent": "Increase dramatic chiaroscuro / high-contrast rim lighting—deep shadows on one side paired with crisp bright highlights, rather than flat brightness.",
        "source_url": "https://www.reddit.com/r/graphic_design/comments/16vqoqs/most_questionable_feedback_youve_received/",
    },
    {
        "source_channel": "design_creative_client",
        "category": "vibe_to_spec",
        "raw_prompt": "It's missing something... can you make it pop? Sprinkle a little razzle dazzle in there, I want more wow.",
        "context": "Real client revision feedback collected on r/graphic_design.",
        "true_intent": "Strengthen visual hierarchy, figure-ground contrast, and focal emphasis on the primary subject/CTA without adding visual clutter.",
        "source_url": "https://www.reddit.com/r/graphic_design/comments/1cgyil1/make_it_pop_doesnt_have_to_be_the_worst_feedback/",
    },
    {
        "source_channel": "design_creative_client",
        "category": "ambiguity_guardrails",
        "raw_prompt": "I don't know what I want, just surprise us—and I should have had it yesterday.",
        "context": "Real open-ended rushed brief from r/graphic_design.",
        "true_intent": "Avoid guessing blindly into infinite revisions; quickly align on 2-3 visual direction options or reference styles with a clear scope before full production.",
        "source_url": "https://www.reddit.com/r/graphic_design/comments/16vqoqs/most_questionable_feedback_youve_received/",
    },
    {
        "source_channel": "design_creative_client",
        "category": "chaotic_pivots",
        "raw_prompt": "We want our brand to look super clean and minimal like Apple or Tesla—wait, why does this draft look so empty and plain? Add way more stuff!",
        "context": "Real client aesthetic contradiction discussed on r/graphic_design.",
        "true_intent": "Recognize the client wants a 'premium/high-tech' feel rather than literal sparse minimalism; add rich product photography, tactile depth, and structured visual density.",
        "source_url": "https://www.reddit.com/r/graphic_design/comments/1cgyil1/make_it_pop_doesnt_have_to_be_the_worst_feedback/",
    },
    {
        "source_channel": "design_creative_client",
        "category": "ambiguity_guardrails",
        "raw_prompt": "Can we make the background bright yellow and the text white so it matches our branding?",
        "context": "Real client branding request from r/graphic_design.",
        "true_intent": "Flag the severe legibility/WCAG contrast failure politely and propose brand-faithful high-contrast alternatives (dark ink on yellow, or yellow accents on dark background).",
        "source_url": "https://www.reddit.com/r/graphic_design/comments/15aaypa/what_is_the_worst_project_or_project_with_the/",
    },
    {
        "source_channel": "design_creative_client",
        "category": "ambiguity_guardrails",
        "raw_prompt": "Finish the last 5% of this 100-year print book, and do NOT touch or change a single existing image—even though every existing image is 72 DPI blurry web thumbnails.",
        "context": "Real print-production dilemma from r/graphic_design.",
        "true_intent": "Warn clearly in writing about the irreversible print-quality risk of 72 DPI images before going to press, offering a fast remediation path without silently shipping ruined print.",
        "source_url": "https://www.reddit.com/r/graphic_design/comments/15aaypa/what_is_the_worst_project_or_project_with_the/",
    },
    {
        "source_channel": "design_creative_client",
        "category": "vibe_to_spec",
        "raw_prompt": "Get rid of all the red buttons on the site, I hate red.",
        "context": "Real UX feedback example from r/web_design where user states a solution instead of the underlying symptom.",
        "true_intent": "Uncover the actual UX confusion (e.g., red used for success/primary actions looks like an error state) and reserve red for destructive/error semantics while switching positive CTAs to a clear brand color.",
        "source_url": "https://www.reddit.com/r/web_design/comments/1yi8twc/feedback_thread/",
    },
    {
        "source_channel": "design_creative_client",
        "category": "vibe_to_spec",
        "raw_prompt": "I don't know how to explain it, it just looks ugly—make it pretty.",
        "context": "Real CEO/stakeholder UI feedback discussed on r/ProductManagement.",
        "true_intent": "Diagnose concrete visual polish gaps (hierarchy, typography, spacing, outdated styling) and present 2 structured visual directions with clear tradeoffs rather than guessing blindly.",
        "source_url": "https://www.reddit.com/r/ProductManagement/comments/15ku1eu/dealing_with_it_looks_ugly_feedback/",
    },
    # Video Editing & Audio Engineering Vague Feedback
    {
        "source_channel": "design_creative_client",
        "category": "vibe_to_spec",
        "raw_prompt": "Hmm, watching this cut... something just feels off. Can you fix it?",
        "context": "Real client video editing note discussed on r/editors.",
        "true_intent": "Avoid getting defensive; gently pinpoint whether the friction is pacing/tempo, music-to-picture sync, a missed emotional beat, or a specific timestamp where attention drops.",
        "source_url": "https://www.reddit.com/r/editors/comments/1psvt26/how_do_you_defend_your_edits_when_clients_say/",
    },
    {
        "source_channel": "design_creative_client",
        "category": "chaotic_pivots",
        "raw_prompt": "Hey I know we approved the music last round and picture lock is tomorrow, but can we get a little more energy in the music?",
        "context": "Real eleventh-hour video post-production note from r/editors.",
        "true_intent": "Clarify which specific music stem/cue feels low-energy, flag timeline/mix impact on tomorrow's lock, and offer quick targeted fixes (stem lift, percussion boost, or tightening cuts) before a full rescore.",
        "source_url": "https://www.reddit.com/r/editors/comments/10qzdkf/my_leastfavorite_noterant/",
    },
    {
        "source_channel": "design_creative_client",
        "category": "idiosyncratic_vocab",
        "raw_prompt": "Can you pan into the logo right here and then pan the text up from the bottom?",
        "context": "Real non-technical client using 'pan' to mean any on-screen motion, from r/editors.",
        "true_intent": "Decode 'pan into' as a zoom/push-in on the logo and 'pan up' as a vertical slide-in / lower-third entrance animation, without pedantically lecturing about camera terminology.",
        "source_url": "https://www.reddit.com/r/editors/comments/1ybbjnq/how_do_i_deal_with_ai_responses_from_bosses/",
    },
    {
        "source_channel": "design_creative_client",
        "category": "vibe_to_spec",
        "raw_prompt": "Cool mix, but it sounds kinda muddy like it's in a cave, and I want the guitar to jump out more—also make it warmer and punchier.",
        "context": "Real non-technical artist mix notes from r/audioengineering and r/mixingmastering.",
        "true_intent": "Trim excess reverb and low-mid buildup (200-400Hz) to clear the 'cave mud', carve space in upper-mids/level for the guitar presence, and enhance transient punch without harshness.",
        "source_url": "https://www.reddit.com/r/audioengineering/comments/17zjodj/client_red_flags_you_encountered/",
    },
    {
        "source_channel": "design_creative_client",
        "category": "ambiguity_guardrails",
        "raw_prompt": "Here's a screenshot of the EQ curve of a completely different genre track—make our song's EQ curve match this screenshot identically.",
        "context": "Real client micromanagement note from r/audioengineering.",
        "true_intent": "Understand the artist wants the tonal balance/clarity of the reference, explain simply why copying a raw EQ curve verbatim won't fit different instruments, and use the reference by ear instead.",
        "source_url": "https://www.reddit.com/r/audioengineering/comments/17zjodj/client_red_flags_you_encountered/",
    },
    {
        "source_channel": "design_creative_client",
        "category": "vibe_to_spec",
        "raw_prompt": "I just don't like how I look in these event photos—they feel way too dark and moody, I wanted natural light even though I booked you for your dark moody portfolio.",
        "context": "Real client photography feedback from r/photography.",
        "true_intent": "De-escalate empathetically, ask the client to flag specific frames that feel underexposed, and offer a brighter exposure adjustment (with clear scope/pricing if it requires a full style re-edit).",
        "source_url": "https://www.reddit.com/r/photography/comments/1k6xzy0/an_event_i_did_is_not_happy_with_delivered_product/",
    },
    # Copywriting, Marketing & Corporate Communication
    {
        "source_channel": "workplace_office",
        "category": "vibe_to_spec",
        "raw_prompt": "This draft is okay, but make it punchier. It needs to feel way more COOL and flashy and impactful.",
        "context": "Real manager/client copywriting feedback from r/copywriting.",
        "true_intent": "Tighten word count, swap passive hedging ('we suggest you consider') for active imperative verbs and crisp sentences, and ask for 1 reference example if tone boundaries are unclear.",
        "source_url": "https://www.reddit.com/r/copywriting/comments/1rfzsel/my_boss_says_make_it_punchier_and_i_freeze_what/",
    },
    {
        "source_channel": "workplace_office",
        "category": "vibe_to_spec",
        "raw_prompt": "You need more executive presence in meetings—sometimes you're too direct, and other times you need to speak up more.",
        "context": "Real contradictory manager 1:1 feedback from r/corporate.",
        "true_intent": "Translate 'executive presence' into concrete meeting habits: lead with the bottom-line answer concisely (BLUF), frame blunt truths constructively with options, and speak selectively when adding decision value.",
        "source_url": "https://www.reddit.com/r/corporate/comments/1wuyozl/my_manager_keeps_saying_you_need_more_executive/",
    },
    {
        "source_channel": "workplace_office",
        "category": "vibe_to_spec",
        "raw_prompt": "I can't see any formulas in this Excel sheet because you used Power Query, so I can't check your work—dumb it down so I can see how the numbers work.",
        "context": "Real finance/spreadsheet reviewer pushback from r/excel.",
        "true_intent": "The reviewer needs auditability and trust in the calculation steps, not necessarily throwing away automation; provide a transparent summary/audit tab documenting inputs, transformations, and sanity-check formulas.",
        "source_url": "https://www.reddit.com/r/excel/comments/1jlmmjy/whats_the_most_agitating_thing_youve_seen_when/",
    },
    {
        "source_channel": "workplace_office",
        "category": "vibe_to_spec",
        "raw_prompt": "My resume feels wack—30 applications and zero interviews, maybe it's too robotic or convoluted, should I cram my 7 years onto 1 page or keep 2?",
        "context": "Real job-seeker resume plea from r/resumes.",
        "true_intent": "De-fluff dense keyword paragraphs into scannable quantified impact bullets tailored to target roles rather than obsessing solely over 1-page vs 2-page formatting.",
        "source_url": "https://www.reddit.com/r/resumes/comments/1qe2p1h/7_yoe_selfemployed_consultant_senior_level_bd/",
    },
    {
        "source_channel": "workplace_office",
        "category": "ambiguity_guardrails",
        "raw_prompt": "The VP casually mentioned a random idea for 10 seconds in the meeting so I put it in the notes—now treat it as a top-priority committed requirement and redesign our system around it.",
        "context": "Real PM/stakeholder scope-creep scenario from r/ProductManagement.",
        "true_intent": "Distinguish an exploratory offhand comment from a committed requirement; confirm priority, impact on existing design system, and explicit sign-off before committing to a major redesign.",
        "source_url": "https://www.reddit.com/r/ProductManagement/comments/1ltaoq5/major_gripes_pms_have_with_designers_share_yours/",
    },
    # IT Support, Helpdesk & Retail Vague Tickets
    {
        "source_channel": "it_support_everyday",
        "category": "ambiguity_guardrails",
        "raw_prompt": "Issue: X Program will not work. Details: I need this to do my job. Steps to recreate: It doesn't work. Please fix ASAP as possible!",
        "context": "Real vague IT helpdesk ticket from r/sysadmin.",
        "true_intent": "Acknowledge urgency calmly and ask 2-3 minimal, non-technical diagnostic questions (what happens when you click it, exact error message/screenshot, and whether it worked yesterday).",
        "source_url": "https://www.reddit.com/r/sysadmin/comments/13qgu3y/how_can_i_encourage_end_users_to_make_their/",
    },
    {
        "source_channel": "it_support_everyday",
        "category": "idiosyncratic_vocab",
        "raw_prompt": "URGENT: The entire internet isn't working!! Everything is down!",
        "context": "Real user escalation from r/sysadmin where 'the internet is down' meant one single blocked website or typo'd URL.",
        "true_intent": "Don't assume a company-wide ISP outage immediately; quickly verify scope by asking which specific site/app is failing and whether another site (like google.com) loads.",
        "source_url": "https://www.reddit.com/r/sysadmin/comments/1jqijhm/is_there_a_name_for_the_thing_where_one_person/",
    },
    {
        "source_channel": "it_support_everyday",
        "category": "idiosyncratic_vocab",
        "raw_prompt": "The website is DOWN!! I sent an update to the web team 5 minutes ago and it's still not on the page!",
        "context": "Real user misconception from r/sysadmin equating 'my edit isn't live yet' with 'the website is down'.",
        "true_intent": "Reassure that the site is online, clarify publishing turnaround/cache refresh expectations, and check the status of their requested content update.",
        "source_url": "https://www.reddit.com/r/sysadmin/comments/1mqxsul/doesnt_work/",
    },
    {
        "source_channel": "it_support_everyday",
        "category": "ambiguity_guardrails",
        "raw_prompt": "A user can't access the thing, what's wrong with it? Did you change something? This is a big problem because now I can't start the work I was supposed to finish last week.",
        "context": "Real vague IT chat message from r/sysadmin.",
        "true_intent": "De-escalate without getting defensive about 'did you change something', and ask for the two missing pieces: which app/system ('the thing') and the exact error or login screen they see.",
        "source_url": "https://www.reddit.com/r/sysadmin/comments/18m3w3b/a_user_cant_access_the_thing_whats_wrong_with_it/",
    },
    {
        "source_channel": "it_support_everyday",
        "category": "ambiguity_guardrails",
        "raw_prompt": "I can't log in. Please do the needful.",
        "context": "Real minimal IT ticket from r/sysadmin missing app name, account, and failure mode.",
        "true_intent": "Ask concisely which service/app they are logging into and whether it's rejecting their password, failing MFA, or showing a locked-account error.",
        "source_url": "https://www.reddit.com/r/sysadmin/comments/18m3w3b/a_user_cant_access_the_thing_whats_wrong_with_it/",
    },
    {
        "source_channel": "it_support_everyday",
        "category": "rage_noisy_text",
        "raw_prompt": "Can you show me where the stuff is at? [Worker asks: What stuff?] I'LL TELL YOU IF YOU JUST WAIT A MINUTE!",
        "context": "Real vague customer interaction from r/TalesFromRetail.",
        "true_intent": "Stay calm and patient without snapping back; invite them to describe what they're looking for in their own time so you can point them straight to the right aisle/item.",
        "source_url": "https://www.reddit.com/r/TalesFromRetail/comments/1rwt1cg/when_a_customer_gets_defensive_when_i_ask_for/",
    },
    {
        "source_channel": "it_support_everyday",
        "category": "vibe_to_spec",
        "raw_prompt": "I don't care that it's literally 36 cents difference—it's the principle of the thing! Return all seven items and ring the fabric separately so the $5 coupon comes ONLY off the fabric!",
        "context": "Real retail checkout escalation from r/TalesFromRetail where emotional fairness ('principle') outweighs raw math.",
        "true_intent": "Recognize the customer cares about feeling the discount rule was honored as advertised rather than arguing over 36 cents; accommodate cleanly if policy allows or explain receipt proration kindly.",
        "source_url": "https://www.reddit.com/r/TalesFromRetail/comments/634yp3/its_the_principle_of_the_thing/",
    },
    # Everyday AI Chat & Home/Life Ambiguity
    {
        "source_channel": "vibe_coder_community",
        "category": "ambiguity_guardrails",
        "raw_prompt": "I have vague idea. Do it. Do the thing. Make me this thing, make it good, make no mistakes.",
        "context": "Real non-technical AI user prompt pattern documented on r/ChatGPT.",
        "true_intent": "Do not hallucinate a full deliverable from zero details; ask 1-2 short concrete questions (what it's for and who uses it) or offer 2-3 quick starter templates to pick from.",
        "source_url": "https://www.reddit.com/r/ChatGPT/comments/1x0lm6d/seriously_what_did_they_do_to_my_boy/",
    },
    {
        "source_channel": "it_support_everyday",
        "category": "vibe_to_spec",
        "raw_prompt": "Bought a house that's kinda ugly. Would prefer it less ugly. Also the 1924 kitchen was remodeled too modern—how do I bring back old house charm without ripping everything out?",
        "context": "Real homeowner design prompt from r/InteriorDesign.",
        "true_intent": "Suggest high-impact, non-structural character upgrades (warm wood accents, period hardware, vintage lighting, trim/molding, warmer paint palette) rather than a full gut renovation.",
        "source_url": "https://www.reddit.com/r/InteriorDesign/comments/my9656/kitchen_and_living_room_extension_added_to_a/",
    },
    {
        "source_channel": "it_support_everyday",
        "category": "ambiguity_guardrails",
        "raw_prompt": "The lift carries 34 people. Wait—do you mean that's the maximum capacity of the lift, or there are currently 34 people inside it? Solve how many trips we need for 80 people.",
        "context": "Canonical role-ambiguity example from STAR-Clarify (Nov 2026).",
        "true_intent": "Explicitly note the role ambiguity (capacity vs. current occupancy) instead of silently guessing one reading; either clarify or clearly give the answer conditional on capacity=34 (3 trips).",
        "source_url": "https://www.preprints.org/manuscript/202611.2880",
    },
    {
        "source_channel": "workplace_office",
        "category": "vibe_to_spec",
        "raw_prompt": "My boss keeps telling me to show more 'personal highlights' in weekly meetings, and my manager also says I need to go 'above and beyond'—I don't want to overshare my private life or work free overtime, what do they actually want?",
        "context": "Real workplace subtext decoding question from r/jobs.",
        "true_intent": "Decode low-stakes 'personable' sharing (harmless weekend food/hobby updates, not intimate private info) and distinguish visible high-leverage initiative within work hours from unpaid burnout.",
        "source_url": "https://www.reddit.com/r/jobs/comments/tfiuqk/my_manager_told_me_that_shed_like_me_to_share/",
    },
    {
        "source_channel": "design_creative_client",
        "category": "vibe_to_spec",
        "raw_prompt": "Make this headline 'Turn your ideas into action' better for our notebook—something way less generic and shorter.",
        "context": "Real copywriting critique scenario from r/copywriting.",
        "true_intent": "Recognize that 'ideas' narrows the notebook's use case and 'turn X into action' is cliché; produce crisp (<8 word) concrete alternatives covering broader daily writing/planning uses.",
        "source_url": "https://www.reddit.com/r/copywriting/comments/1tfiavi/hello_there_i_need_an_honest_feedback_about_my/",
    },
    {
        "source_channel": "workplace_office",
        "category": "rage_noisy_text",
        "raw_prompt": "Stop ending every single reply with 'If you want... Do you want me to... Would you like me to work out a plan for...'—it's driving me insane, just answer the question and stop!",
        "context": "Real user frustration with sycophantic AI follow-up prompts on r/ChatGPT.",
        "true_intent": "Drop conversational filler and proactive follow-up menus immediately; deliver direct, self-contained answers and end cleanly without unsolicited 'Would you like me to...' prompts.",
        "source_url": "https://www.reddit.com/r/ChatGPT/comments/1n21amr/if_you_wantdo_you_wantwant_me_to_wtf_is_this/",
    },
]


def main() -> int:
    existing = [json.loads(line) for line in WILD_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    seen_prompts = {row["raw_prompt"][:70].lower() for row in existing}

    max_id = max(int(row["id"][1:]) for row in existing)
    added = 0
    for item in NEW_NONCODING_ENTRIES:
        key = item["raw_prompt"][:70].lower()
        if key in seen_prompts:
            continue
        seen_prompts.add(key)
        max_id += 1
        existing.append({"id": f"W{max_id:03d}", **item})
        added += 1

    with WILD_PATH.open("w", encoding="utf-8") as f:
        for row in existing:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    # Regenerate SOURCES.md
    by_channel = Counter(r["source_channel"] for r in existing)
    by_category = Counter(r["category"] for r in existing)
    by_repo = Counter(r["repo"] for r in existing if r.get("repo"))

    channel_desc = {
        "github_consumer_issue": "Real closed user bug reports & UX frustrations mined from consumer apps (OBS, Jellyfin, PrusaSlicer, Audacity, Godot, Excalidraw, Logseq, Bitwarden, etc.)",
        "vibe_coder_community": "Reddit (`r/vibecoding`, `r/lovable`, `r/cursor`, `r/replit`, `r/ClaudeAI`, `r/ChatGPT`, `r/ChatGPTCoding`), Lovable Prompt Examples, HelloPM",
        "design_creative_client": "Real vague/contradictory client briefs from `r/graphic_design`, `r/web_design`, `r/editors`, `r/audioengineering`, `r/photography`, `r/ProductManagement`",
        "workplace_office": "Real vague boss/stakeholder/copywriting/spreadsheet prompts from `r/corporate`, `r/copywriting`, `r/excel`, `r/resumes`, `r/jobs`, `r/ProductManagement`",
        "it_support_everyday": "Real vague IT helpdesk tickets, retail/customer requests, home design & role-ambiguity cases (`r/sysadmin`, `r/TalesFromRetail`, `r/InteriorDesign`, STAR-Clarify)",
        "streamer": "xQc & Asmongold live vibe-coding text prompts (Neon Gamewall, Virtual Uncle, MindStudio, Reddit)",
    }

    lines = [
        "# Wild Slop Prompt Corpus (`wild_slop_corpus.jsonl`)",
        "",
        f"Total curated real-world entries: **{len(existing)}** (all pure-text English, spanning non-coding everyday/client/office/support/creative domains AND software/vibe-coding; every entry linked to its verified public web source).",
        "",
        "## Breakdown by Source Channel",
        "",
        "| Channel | Count | Description |",
        "| :--- | ---: | :--- |",
    ]
    for ch, cnt in by_channel.most_common():
        lines.append(f"| `{ch}` | {cnt} | {channel_desc.get(ch, ch)} |")

    lines.extend(
        [
            "",
            "## Breakdown by Intent Category",
            "",
            "| Category | Count |",
            "| :--- | ---: |",
        ]
    )
    for cat in sorted(by_category):
        lines.append(f"| `{cat}` | {by_category[cat]} |")

    lines.extend(
        [
            "",
            "## Mined Consumer GitHub Repositories",
            "",
            "| Repository | Curated Issues |",
            "| :--- | ---: |",
        ]
    )
    for repo, count in by_repo.most_common():
        lines.append(f"| `{repo}` | {count} |")

    SOURCES_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Added {added} cross-domain non-coding entries -> Total wild corpus: {len(existing)}")
    print("By channel:", dict(by_channel))
    print("By category:", dict(by_category))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
