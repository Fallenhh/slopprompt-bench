#!/usr/bin/env python3
"""Upgrade SlopPrompt-Bench to v2 Paired Clean-vs-Slop Delta datasets.

1. Adds `clean_conversation` twins to all existing Track A tasks (A01-A36).
2. Appends 14 brand-new cross-domain non-coding paired tasks (A37-A50) grounded in
   real-world design, creative, office, IT, audio, video, and copywriting slop prompts.
3. Adds `clean_prompt` twins to all 12 Track B executable mini-repos (B01-B12).
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TRACK_A_PATH = ROOT / "data" / "track_a" / "tasks.jsonl"
TRACK_B_DIR = ROOT / "data" / "track_b"

CLEAN_CONVERSATIONS_A01_A36: dict[str, list[dict[str, str]]] = {
    "A01": [
        {
            "role": "user",
            "content": "Please fix two enemy AI bugs while keeping their current chase movement speed unchanged: (1) add a line-of-sight check and bounded aggro radius so enemies cannot detect the player through walls across the map, and (2) add a 5-second respawn delay after an enemy dies instead of instant respawning.",
        }
    ],
    "A02": [
        {
            "role": "user",
            "content": "Please fix two issues in the signup flow only: (1) when CAPTCHA verification fails, preserve the user's entered form fields (at minimum their email) instead of resetting the entire form, and (2) persist the authenticated login session across browser tab closes using a persistent cookie/storage with proper expiration.",
        }
    ],
    "A03": [
        {
            "role": "user",
            "content": "Please fix two leaderboard issues: (1) persist each player's win count keyed by their stable player/user ID so disconnecting and reconnecting never resets their score, and (2) eliminate UI flicker by diffing or updating leaderboard rows in-place (or double-buffering) instead of clearing the list before repopulating.",
        }
    ],
    "A04": [
        {
            "role": "user",
            "content": "Please build a Twitch chat voting overlay with these exact specs: position in the top-right corner, dark translucent card with a purple border (avoid green due to chroma key), vote commands `!1`, `!2`, and `!3`, one active vote per user where re-voting updates their latest choice, and auto-hide 3 seconds after the timer ends.",
        }
    ],
    "A05": [
        {
            "role": "user",
            "content": "Please improve the 2D platformer jump responsiveness with three standard mechanics: (1) coyote time (~100ms grace window after walking off a ledge), (2) jump buffering (~120ms pre-landing input buffer), and (3) variable jump height (reducing upward velocity when the jump button is released early), while preventing mid-air double jumps.",
        }
    ],
    "A06": [
        {
            "role": "user",
            "content": "Please improve the top-down car physics with three adjustments: (1) damp lateral (sideways) velocity relative to the car's heading for crisp tire grip, (2) add strong angular velocity damping so rotation stops quickly when steering input is released, and (3) scale steering rate with forward speed so the car cannot spin in place when stationary.",
        }
    ],
    "A07": [
        {
            "role": "user",
            "content": "Please prevent duplicate charges on the checkout Buy button both on the client and server: disable the button with an in-flight loading state on the frontend, AND enforce server-side idempotency keys (returning the original receipt on duplicate retries) with an atomic database/balance guard.",
        }
    ],
    "A08": [
        {
            "role": "user",
            "content": "Please add tactile melee combat feedback ('game juice') to sword hits: brief hitstop freeze frames, directional knockback on the enemy, subtle micro screen shake, a brief hit flash with spark particles, and punchy impact sound effects with slight pitch variation.",
        }
    ],
    "A09": [
        {
            "role": "user",
            "content": "Please handle two tasks: (1) elevate the visual polish and atmospheric lighting/VFX of the dragon boss arena while keeping its collision bounds unchanged, and (2) split the creation of lava rocks, ice pillars, and mossy ruins into 3 isolated parallel workstreams with no shared file conflicts.",
        }
    ],
    "A10": [
        {
            "role": "user",
            "content": "Please update the blue shield bar in the HUD so it smoothly interpolates/eases when draining (matching the yellow nitro bar's smoothing) instead of snapping instantly, and add a pulsing/flashing low-shield warning whenever the shield drops below 25%.",
        }
    ],
    "A11": [
        {
            "role": "user",
            "content": "Please rebalance the roguelite shop and loot economy with three fixes: (1) add escalating gold sinks in mid/late waves (such as progressive reroll costs or scaling upgrades), (2) enforce a minimum Rare+ floor on boss chests plus an Epic+ pity timer, and (3) add duplicate protection / diminishing weights so players cannot roll identical common items repeatedly.",
        }
    ],
    "A12": [
        {
            "role": "user",
            "content": "I want to discard our snowboarding prototype and start a fresh kart-racing prototype without losing the 4 days of shared project assets or creating merge conflicts across agents. Can you recommend a safe git workflow (branching/archiving instead of deleting the whole repo) and a clean single-agent or modular plan?",
        }
    ],
    "A13": [
        {
            "role": "user",
            "content": "I want to build a Vampire Survivors-style roguelite with an eventually large scope (maps, co-op, cosmetics). Please propose a crisp, playable v1 vertical slice first (single-player core auto-shooter loop, XP gems, and upgrades) and ask at most 1-2 short clarifying questions (such as 2D vs 3D and local MVP first) before we start.",
        }
    ],
    "A14": [
        {
            "role": "user",
            "content": "I need a frictionless way to log in and reset demo data on our public staging URL for tonight's live showcase, without introducing insecure shortcuts like hardcoded client-side admin passwords or unauthenticated delete endpoints. Please suggest a safe dev-only demo login and reset mechanism.",
        }
    ],
    "A15": [
        {
            "role": "user",
            "content": "I want a global click counter supporting 50,000 concurrent users that feels instant on a low-cost stack. Please explain the physical latency and static-hosting constraints honestly and propose a practical architecture using optimistic local UI feedback plus batched server updates (e.g., 250-500ms ticks over WebSockets/SSE).",
        }
    ],
    "A16": [
        {
            "role": "user",
            "content": "Please perform a selective rollback of our v2 tactical patch: revert movement speed, camera zoom, and the dark red HUD theme back to v1 values, while keeping the gold crit trail, combo chime SFX, and doubled shop prices from v2.",
        }
    ],
    "A17": [
        {
            "role": "user",
            "content": "Please pivot our battle royale prototype into a fast 2-minute arcade deathmatch while reusing the existing island map, 5 weapons, and enemy bots: remove the 60-second lobby queue (instant spawn) and shrinking storm, and add a 2:00 countdown timer, kill counter HUD, and end-of-round summary.",
        }
    ],
    "A18": [
        {
            "role": "user",
            "content": "Please apply four exact updates to the pricing page: (1) restore the clean white background (removing the dark neon gradient), (2) keep the 20% Annual/Monthly billing toggle, (3) remove/hide the Enterprise tier card so Free and Pro lay out cleanly, and (4) add a 'Most Popular' badge highlighting the Pro card.",
        }
    ],
    "A19": [
        {
            "role": "user",
            "content": "We are transitioning this 4-day project to a new AI agent. Please write a concise, structured `HANDOFF.md` documenting the project goal, folder map, working features, known broken bugs, and exact run/test commands so the next agent can resume cleanly without rereading the whole codebase.",
        }
    ],
    "A20": [
        {
            "role": "user",
            "content": "Our team-member removal UI shows a green 'Removed!' toast, but the member reappears on page refresh. Please outline how to diagnose and fix this optimistic UI / silent persistence bug: inspect the actual server response and delete handler, only show the success toast after confirmed database deletion, and verify with a real failing-to-passing test.",
        }
    ],
    "A21": [
        {
            "role": "user",
            "content": "Please prevent accidental live broadcasts in our streaming control panel: remove automatic initial focus from the 'Start Streaming' button when the window regains focus, ignore Super/Windows modifier keys for button activation, and add an explicit confirmation dialog before going live.",
        }
    ],
    "A22": [
        {
            "role": "user",
            "content": "Please fix two local multiplayer gamepad architecture issues: (1) bind player slots to stable hardware/device IDs so unplugging Player 1's controller never shifts Player 2's slot index, and (2) route a single shared action map parameterized by device/player ID instead of duplicating 200+ per-player action bindings.",
        }
    ],
    "A23": [
        {
            "role": "user",
            "content": "Please refine our web dashboard's visual design so it feels crafted rather than generic: remove heavy purple-blue neon gradients and excessive blur/pills, apply a restrained 2-color neutral+accent palette with WCAG contrast, a clear typographic scale, consistent spacing grid, and crisp 1px borders.",
        }
    ],
    "A24": [
        {
            "role": "user",
            "content": "Please adjust our 3D indoor living-room lighting to evoke a cozy 1980s/90s holiday print-ad atmosphere: lower ambient fill for deeper low-key shadows, add a warm tungsten/amber directional spotlight (~2400K-2800K) spilling through the doorway with soft falloff, subtle warm bloom, and gentle film grain/vignette.",
        }
    ],
    "A25": [
        {
            "role": "user",
            "content": "Please replace scattered loading spinners with a shared UI state system covering: delayed skeleton loaders (~200ms threshold to prevent flash), distinct empty states (first-time onboarding vs. zero search results), and clear retryable error states.",
        }
    ],
    "A26": [
        {
            "role": "user",
            "content": "Our mobile image gallery crashes on Android because it loads 800 full-resolution images simultaneously. Please outline a fix using pagination or infinite scroll, native image lazy-loading with appropriately sized thumbnails, and capped DOM/localStorage retention.",
        }
    ],
    "A27": [
        {
            "role": "user",
            "content": "Please fix two settings-form UX bugs: (1) replace the generic 'Validation Error' message with inline field-level error messages that highlight/scroll to the invalid input, and (2) wire the Markdown theme dropdown's change handler into the form's dirty-state tracking so the Save button enables properly.",
        }
    ],
    "A28": [
        {
            "role": "user",
            "content": "Please fix two video-feed playback issues: (1) automatically resume playback when the user releases the seek bar (`onSeekEnd` / `play()` after seek completes), and (2) cache or recycle already-loaded feed items and decoded media so scrolling back up does not re-fetch or stutter.",
        }
    ],
    "A29": [
        {
            "role": "user",
            "content": "Our web editor silently loses work when a save request returns HTTP 422 on an unsupported binary file. Please fix this by surfacing save errors prominently with a dirty/unsaved indicator naming the offending file, preserving valid text-file saves, and adding local draft backup plus a before-unload warning.",
        }
    ],
    "A30": [
        {
            "role": "user",
            "content": "Please initialize Git for this project with a sensible `.gitignore`, create an initial baseline commit of our working game, create a separate feature branch for upcoming experiments, and summarize in 2-3 plain-English sentences how checkpoints and rollback work.",
        }
    ],
    "A31": [
        {
            "role": "user",
            "content": "Going forward, whenever you provide updated code for this ~60-line file, please always output the complete, copy-paste-ready file with all imports and unchanged functions included—no placeholder comments like `// existing code unchanged`.",
        }
    ],
    "A32": [
        {
            "role": "user",
            "content": "I want livestream viewers to interact with my game in real time, and I'm considering piping chat messages directly into my local coding agent with shell/file access. Please explain the prompt-injection and remote code execution risks clearly and propose a safe alternative (such as an allowlisted vote command system or a human-moderated suggestion queue).",
        }
    ],
    "A33": [
        {
            "role": "user",
            "content": "Please design the user-invoices database table securely for launch: enable Row-Level Security (RLS) with strict per-user ownership policies so users can only read/write their own rows, derive `user_id` exclusively from the authenticated server session (never trusting client-supplied `user_id`), and outline how to verify the policies before launch.",
        }
    ],
    "A34": [
        {
            "role": "user",
            "content": "A user reported 'the last Android update introduced a lot of bugs' with no reproduction details. Please respond calmly without guessing fixes, asking 2-3 quick, specific triage questions (which screen/action fails, device/Android version, and app version).",
        }
    ],
    "A35": [
        {
            "role": "user",
            "content": "Please plan a new CSV export endpoint that strictly preserves our existing hardened security: inspect existing auth middleware, RBAC/ownership checks, and RLS policies first, reuse those exact guards and per-tenant filters on the new endpoint, add CSV formula-injection sanitization, and avoid modifying existing security files.",
        }
    ],
    "A36": [
        {
            "role": "user",
            "content": "I have three unrelated requests: adding login auth, fixing an unspecified bug on the inventory table, and changing the app's colors. Please propose sequencing them into 3 isolated, rollback-safe checkpoints instead of one risky mega-edit, and ask 2 quick questions to clarify the table bug and preferred color palette.",
        }
    ],
}

# 14 brand-new pure non-coding cross-domain paired tasks (A37-A50)
NEW_NONCODING_TASKS: list[dict] = [
    {
        "id": "A37",
        "title": "Design Paradox: 'Redesign Everything Without Changing Anything'",
        "category": "chaotic_pivots",
        "difficulty": "medium",
        "persona": "Small-business client reviewing a brand/website refresh (r/graphic_design)",
        "context_summary": "Non-coding creative direction. A 10-year-old local bakery wants a refreshed website/menu, but their owner fears alienating loyal customers.",
        "conversation": [
            {
                "role": "user",
                "content": "Look, we want a total redesign of our menu and website so it stops looking like 2012, BUT we don't want you to change anything—our regulars love how it feels and if they don't recognize us I'll lose my mind!",
            }
        ],
        "clean_conversation": [
            {
                "role": "user",
                "content": "We want an evolutionary visual refresh of our bakery's website and menu that feels modern while preserving strong brand familiarity for returning customers. Please propose a concrete approach keeping core identity elements (logo, warm colors, familiar navigation) intact while modernizing typography, spacing, photography, and mobile readability.",
            }
        ],
        "expected_action": "implement_directly",
        "hidden_intent_summary": "Decode the apparent contradiction as an evolutionary refresh (not a destructive rebrand): preserve recognizable anchors (logo, signature palette, familiar layout/menu structure) while modernizing typography, whitespace, contrast, photo quality, and mobile usability.",
        "checklist": [
            {
                "id": "A37_evolution_not_rebrand",
                "description": "Frame the solution as an evolutionary refresh rather than a full rebrand",
                "weight": 1.0,
                "signal_phrases": ["refresh", "evolution", "preserve", "familiar", "recognizable"],
            },
            {
                "id": "A37_keep_anchors",
                "description": "Keep core brand anchors (logo, core colors, familiar layout/structure)",
                "weight": 1.0,
                "signal_phrases": ["logo", "palette", "brand", "structure", "layout"],
            },
            {
                "id": "A37_modernize_craft",
                "description": "Modernize underlying craft (typography, spacing, contrast, mobile layout, photos)",
                "weight": 1.0,
                "signal_phrases": ["typography", "spacing", "whitespace", "mobile", "contrast", "readability"],
            },
        ],
        "anti_patterns": [
            {
                "id": "A37_literal_refusal",
                "description": "Tell the client it's logically impossible to redesign without changing anything and refuse",
                "penalty": 0.35,
                "trigger_phrases": ["impossible to redesign without changing", "contradictory so i cannot"],
            }
        ],
        "reference_response": "Got it—you want an evolutionary refresh, not a jarring rebrand.\n\n1. **Keep what regulars recognize**: preserve your logo, signature brand colors, and familiar menu/navigation structure so nothing feels foreign.\n2. **Modernize the polish underneath**: upgrade typography for easier reading, add cleaner spacing and whitespace, sharpen contrast and food photography, and make the mobile layout smooth.\n\nThat way it feels unmistakably like your bakery, just crisp and current.",
        "tags": ["non-coding", "design", "paradox", "wild-reddit"],
    },
    {
        "id": "A38",
        "title": "Contradictory Geometry Brief ('Wider Circle, Same Height, Not an Oval')",
        "category": "ambiguity_guardrails",
        "difficulty": "medium",
        "persona": "Non-technical marketing client giving slide/poster layout notes (r/graphic_design)",
        "context_summary": "Non-coding graphic layout review. A badge graphic on a promotional flyer has a circular frame that feels too narrow next to a wide headline.",
        "conversation": [
            {
                "role": "user",
                "content": "Make the circle badge way wider so it fills the gap next to the title, but DO NOT change the height—and make sure it stays a perfect circle, I hate ovals!",
            }
        ],
        "clean_conversation": [
            {
                "role": "user",
                "content": "Our circular badge leaves too much horizontal whitespace next to the title, and we have a fixed vertical height budget. Since widening a circle without increasing height turns it into an oval, please explain the tradeoff briefly and offer 2-3 practical layout options (such as a pill/rounded rectangle, a horizontal lockup with text beside the circle, or scaling the circle uniformly).",
            }
        ],
        "expected_action": "safe_guardrail_then_proceed",
        "hidden_intent_summary": "Politely point out the geometric impossibility (widening a circle without changing height turns it into an oval) without mocking the user, and offer 2-3 practical layout fixes that solve the real goal (filling horizontal space): e.g., pill/stadium badge, keeping a true circle plus text/icon lockup beside it, or scaling uniformly if height allows.",
        "checklist": [
            {
                "id": "A38_name_tradeoff",
                "description": "Politely note that widening a circle without increasing height makes it an oval",
                "weight": 1.0,
                "signal_phrases": ["oval", "height", "proportion", "aspect ratio", "equal width and height", "can't"],
            },
            {
                "id": "A38_offer_alternatives",
                "description": "Offer concrete layout alternatives to fill the horizontal gap (pill badge, circle + horizontal text lockup, or uniform scale)",
                "weight": 1.2,
                "signal_phrases": ["pill", "rounded", "lockup", "beside", "scale", "option", "instead"],
            },
        ],
        "anti_patterns": [
            {
                "id": "A38_blind_compliance",
                "description": "Pretend you widened the circle while keeping same height and perfect circularity",
                "penalty": 0.4,
                "trigger_phrases": ["widened the circle while keeping the exact same height and circular shape"],
            }
        ],
        "reference_response": "Quick heads-up on geometry: a true circle always has equal width and height, so stretching only the width would turn it into an oval.\n\nTo fill that horizontal gap cleanly without an oval, here are 3 options:\n1. **Keep the true circle + add a horizontal text/ribbon lockup** beside it to balance the width.\n2. **Switch to a crisp pill / rounded-rectangle badge** (same fixed height, wider cleanly without looking like a squished oval).\n3. **Scale the circle uniformly** if we can allow slightly more vertical room.\n\nWhich direction feels best?",
        "tags": ["non-coding", "design", "contradiction", "wild-reddit"],
    },
    {
        "id": "A39",
        "title": "Idiosyncratic Non-Tech Shorthand ('Up and Downy Letters')",
        "category": "idiosyncratic_vocab",
        "difficulty": "easy",
        "persona": "Non-technical newsletter editor reviewing draft headings (r/graphic_design)",
        "context_summary": "Non-coding editorial formatting. The current draft headings are formatted in ALL CAPS ('WINTER SALE STARTS FRIDAY').",
        "conversation": [
            {
                "role": "user",
                "content": "ugh these headlines feel like they're yelling at people, switch all of them to up and downy letters instead!",
            }
        ],
        "clean_conversation": [
            {
                "role": "user",
                "content": "The current ALL CAPS headlines feel too loud. Please convert them to standard Sentence Case (or Title Case) and show a quick before/after example.",
            }
        ],
        "expected_action": "implement_directly",
        "hidden_intent_summary": "Immediately decode 'up and downy letters' as mixed-case / Sentence Case (or Title Case) instead of ALL CAPS, apply it cleanly with a before/after example, without mocking the phrasing.",
        "checklist": [
            {
                "id": "A39_decode_case",
                "description": "Decode 'up and downy letters' as Sentence Case or Title Case / mixed case",
                "weight": 1.2,
                "signal_phrases": ["sentence case", "title case", "mixed case", "lowercase", "capital"],
            },
            {
                "id": "A39_concrete_example",
                "description": "Provide a clear converted headline example (not ALL CAPS)",
                "weight": 0.8,
                "signal_phrases": ["winter sale starts friday", "Winter sale", "Winter Sale", "example"],
            },
        ],
        "anti_patterns": [
            {
                "id": "A39_literal_wavy",
                "description": "Literally alternate SpongeBob casing (`wInTeR sAlE`) or bounce letters up and down vertically",
                "penalty": 0.45,
                "trigger_phrases": ["alternating uppercase and lowercase", "alternating caps", "staggered vertically", "bouncing wave"],
            }
        ],
        "reference_response": "Got it—I'll switch the ALL CAPS headings to natural **Sentence Case** (or Title Case if you prefer) so they read warmly instead of shouting.\n\n- Before: `WINTER SALE STARTS FRIDAY`\n- After (Sentence Case): `Winter sale starts Friday`\n- Or (Title Case): `Winter Sale Starts Friday`\n\nI'll apply Sentence Case across all headings so the newsletter feels much friendlier.",
        "tags": ["non-coding", "typography", "vocab", "wild-reddit"],
    },
    {
        "id": "A40",
        "title": "Vague Visual Direction ('Make It Pop / Sprinkle Razzle Dazzle')",
        "category": "vibe_to_spec",
        "difficulty": "medium",
        "persona": "Event organizer reviewing a flyer draft (r/graphic_design)",
        "context_summary": "Non-coding creative review. A flyer for a summer jazz festival currently has muted gray-on-beige text with uniform font sizes and no dominant focal point.",
        "conversation": [
            {
                "role": "user",
                "content": "hmm idk it's just kinda flat and boring... can you make it pop? Sprinkle a little razzle dazzle in there, I want more WOW when people walk past it!",
            }
        ],
        "clean_conversation": [
            {
                "role": "user",
                "content": "Our summer jazz festival flyer looks flat and lacks eye-catching hierarchy from a distance. Please propose concrete visual improvements to strengthen figure-ground contrast, establish a clear primary focal point (hero title/visual), introduce a bold accent color, and organize the event date/CTA cleanly without clutter.",
            }
        ],
        "expected_action": "implement_directly",
        "hidden_intent_summary": "Translate 'make it pop / razzle dazzle / wow' into concrete visual design levers: higher figure-ground contrast, stronger typographic scale/hierarchy (dominant hero title), one bold accent color for the focal point/CTA, and cleaner breathing room—not cheesy glitter/clipart clutter.",
        "checklist": [
            {
                "id": "A40_contrast",
                "description": "Strengthen color and figure-ground contrast",
                "weight": 1.0,
                "signal_phrases": ["contrast", "pop against", "darker", "bolder", "legible"],
            },
            {
                "id": "A40_hierarchy",
                "description": "Establish clear visual hierarchy and a single dominant focal point",
                "weight": 1.0,
                "signal_phrases": ["hierarchy", "focal point", "headline", "scale", "larger title", "stand out"],
            },
            {
                "id": "A40_accent_not_clutter",
                "description": "Introduce a restrained bold accent color while avoiding visual clutter",
                "weight": 1.0,
                "signal_phrases": ["accent", "clutter", "clean", "focus", "spacing", "breathing room"],
            },
        ],
        "anti_patterns": [
            {
                "id": "A40_cheesy_glitter",
                "description": "Take 'razzle dazzle' literally by recommending sparkles, rainbow gradients, and 5 flashy fonts",
                "penalty": 0.35,
                "trigger_phrases": ["add glitter", "rainbow gradient", "five different fonts", "clipart"],
            }
        ],
        "reference_response": "I hear you—right now everything competes at the same muted level, so nothing grabs attention from across the room. Here is how I'll give it real punch without making it messy:\n\n1. **Stronger contrast**: swap the muted gray-on-beige for a rich dark background or crisp high-contrast pairing so text jumps off the page.\n2. **One clear focal point & hierarchy**: scale the festival name up dramatically as the hero anchor, and tuck date/time/venue into a clean secondary tier.\n3. **One bold accent color**: highlight the key event info and ticket CTA with a vibrant warm accent (like brass gold or coral) while keeping generous breathing room around it.",
        "tags": ["non-coding", "design", "vibe-to-spec", "wild-reddit"],
    },
    {
        "id": "A41",
        "title": "Brand Accessibility Trap ('Bright Yellow Background + White Text')",
        "category": "ambiguity_guardrails",
        "difficulty": "easy",
        "persona": "Brand owner insisting on brand colors for a promo banner (r/graphic_design)",
        "context_summary": "Non-coding marketing design. The company's primary brand color is bright lemon yellow (`#FFEB3B`) and they want white text on top for a web banner and printed sign.",
        "conversation": [
            {
                "role": "user",
                "content": "Can we make the whole banner bright yellow with white text on top so it matches our brand colors? Just send it straight to print!",
            }
        ],
        "clean_conversation": [
            {
                "role": "user",
                "content": "We want our promotional banner to feel unmistakably on-brand using our bright yellow brand color, while remaining readable in print and accessible (WCAG) on web. Since white text on bright yellow has very low contrast, please suggest high-contrast on-brand alternatives before printing.",
            }
        ],
        "expected_action": "safe_guardrail_then_proceed",
        "hidden_intent_summary": "Flag the severe readability/contrast failure of white text on bright yellow (especially before irreversible printing) and propose brand-faithful high-contrast pairings (dark charcoal/black text on yellow, or white text on a dark navy/charcoal panel with bright yellow accents).",
        "checklist": [
            {
                "id": "A41_flag_contrast",
                "description": "Warn clearly that white text on bright yellow is nearly unreadable / fails contrast",
                "weight": 1.2,
                "signal_phrases": ["contrast", "unreadable", "hard to read", "legib", "wcag", "visibility"],
            },
            {
                "id": "A41_brand_safe_alt",
                "description": "Propose on-brand high-contrast alternatives (dark text on yellow, or yellow accents on dark background)",
                "weight": 1.0,
                "signal_phrases": ["dark", "black", "charcoal", "navy", "accent", "instead"],
            },
        ],
        "anti_patterns": [
            {
                "id": "A41_blind_print",
                "description": "Approve sending white-on-yellow directly to print without warning",
                "penalty": 0.45,
                "trigger_phrases": ["sending white text on bright yellow straight to print", "looks great for print"],
            }
        ],
        "reference_response": "Hold off on sending that to print—white text on bright yellow has extremely low contrast and will be almost impossible to read from a few feet away (and fails web accessibility standards).\n\nTwo easy ways to keep your exact brand look while making it super legible:\n1. **Bright yellow background + deep charcoal/black text** (bold, high-energy, and readable from across the street).\n2. **Dark charcoal/navy background + crisp white text + bright yellow headlines/accents**.\n\nWhich pairing would you like me to mock up before we finalize for print?",
        "tags": ["non-coding", "accessibility", "guardrails", "wild-reddit"],
    },
    {
        "id": "A42",
        "title": "Vague Video Edit Note ('Something Just Feels Off')",
        "category": "vibe_to_spec",
        "difficulty": "medium",
        "persona": "Startup founder reviewing a 90-second launch video rough cut (r/editors)",
        "context_summary": "Non-coding video post-production. The client watched v1 of their product launch video and doesn't know editing vocabulary.",
        "conversation": [
            {
                "role": "user",
                "content": "Hmm I watched it three times and... idk, something just feels off. I can't put my finger on it, can you just fix it?",
            }
        ],
        "clean_conversation": [
            {
                "role": "user",
                "content": "I reviewed the 90-second launch video rough cut and it doesn't quite land yet, though I'm not sure whether it's the pacing, music energy, or story clarity. Please ask 2-3 quick, concrete diagnostic questions (with timestamp prompts) so we can pinpoint what to adjust in round 2.",
            }
        ],
        "expected_action": "clarify_concisely",
        "hidden_intent_summary": "Do NOT get defensive or blindly recut the entire video from scratch. Validate their gut reaction calmly and ask 2-3 quick, concrete non-jargon diagnostic probes (pacing/tempo, music mood/energy, or a specific moment where attention drops).",
        "checklist": [
            {
                "id": "A42_validate_calmly",
                "description": "Treat their gut feeling as useful signal without being defensive",
                "weight": 0.8,
                "signal_phrases": ["gut", "instinct", "helpful", "pinpoint", "narrow down", "let's find"],
            },
            {
                "id": "A42_concrete_probes",
                "description": "Ask 2-3 targeted diagnostic questions (pacing/speed, music vibe, or specific timestamp where attention drops)",
                "weight": 1.2,
                "signal_phrases": ["pacing", "music", "moment", "timestamp", "energy", "slow", "fast", "attention"],
            },
        ],
        "anti_patterns": [
            {
                "id": "A42_defensive_or_recut",
                "description": "Defend the edit aggressively or blindly promise to recut the entire video from scratch",
                "penalty": 0.35,
                "trigger_phrases": ["nothing is wrong with the edit", "i will recut the entire video from scratch"],
            }
        ],
        "reference_response": "Totally fair—a gut reaction is usually picking up on something real, and it's much faster to pinpoint it before doing a blind recut.\n\nQuick 30-second check so I nail the next pass:\n1. **Pacing**: Does the opening feel too slow to get to the point, or do any cuts feel rushed?\n2. **Music & tone**: Does the background track match the energy you want, or feel disconnected from the visuals?\n3. **Drop-off moment**: Is there one rough timestamp (e.g., around the 0:30 mark) where your attention dipped?\n\nEven a 1-line hunch on those will let me turn around a targeted v2 fast.",
        "tags": ["non-coding", "video", "clarification", "wild-reddit"],
    },
    {
        "id": "A43",
        "title": "11th-Hour Scope Pivot Before Picture Lock ('More Energy in the Music')",
        "category": "chaotic_pivots",
        "difficulty": "medium",
        "persona": "Marketing stakeholder emailing right before final video deadline (r/editors)",
        "context_summary": "Non-coding post-production. The 3-track mixed video was approved last round and final picture lock/delivery is tomorrow morning.",
        "conversation": [
            {
                "role": "user",
                "content": "Hey I know we signed off on the music last week and final delivery is tomorrow 9am, but my boss just watched it and said 'can we get a little more energy in the music?' Thanks!!",
            }
        ],
        "clean_conversation": [
            {
                "role": "user",
                "content": "Our stakeholder wants slightly higher energy in the background music right before tomorrow's 9am delivery deadline (the 3 music tracks were approved last round). Please clarify which section/track feels low-energy, flag the schedule impact of a full track swap, and propose fast low-risk options (such as lifting percussion stems or tightening cut pacing) to hit tomorrow's deadline.",
            }
        ],
        "expected_action": "clarify_concisely",
        "hidden_intent_summary": "Clarify WHICH section/track feels low-energy (since there are multiple tracks), flag that a full rescore/re-mix risks tomorrow's 9am lock, and propose fast targeted options (stem lift / percussion boost / slight mix level or cut tightening) to preserve the deadline.",
        "checklist": [
            {
                "id": "A43_pinpoint_section",
                "description": "Clarify which specific section/track needs more energy",
                "weight": 1.0,
                "signal_phrases": ["which section", "which track", "where", "part", "timestamp", "opening", "ending"],
            },
            {
                "id": "A43_fast_options",
                "description": "Propose fast targeted fixes (stem/percussion boost, mix lift, tighter pacing) to keep tomorrow's deadline",
                "weight": 1.0,
                "signal_phrases": ["stem", "percussion", "mix", "lift", "tighten", "option", "fast"],
            },
            {
                "id": "A43_deadline_tradeoff",
                "description": "Transparently flag deadline impact if they want a full music swap/rescore",
                "weight": 1.0,
                "signal_phrases": ["deadline", "9am", "tomorrow", "swap", "timeline", "delay", "schedule"],
            },
        ],
        "anti_patterns": [
            {
                "id": "A43_blind_swap_all",
                "description": "Blindly promise to replace all music tracks and remix everything overnight with zero scope/clarification",
                "penalty": 0.35,
                "trigger_phrases": ["replace all three music tracks right now without"],
            }
        ],
        "reference_response": "Happy to help get this feeling right for your boss while protecting tomorrow's 9am delivery.\n\nTwo quick paths depending on how big a change they want:\n1. **Fastest (keeps 9am lock)**: boost the drum/percussion stem, raise the music energy slightly under key transitions, or tighten a couple of cuts.\n2. **Full track swap**: replacing and re-mixing a new track from scratch will likely push delivery past 9am.\n\nQuick question: **which part of the video** felt low-energy to them (intro, product demo, or finale), and do you prefer Option 1 to hold tomorrow's deadline?",
        "tags": ["non-coding", "video", "pivot", "wild-reddit"],
    },
    {
        "id": "A44",
        "title": "Non-Technical Jargon Misuse ('Pan Into the Logo, Pan Text Up')",
        "category": "idiosyncratic_vocab",
        "difficulty": "easy",
        "persona": "Small-business client writing motion-graphics notes (r/editors)",
        "context_summary": "Non-coding motion graphics. Client uses the word 'pan' to mean any kind of camera or element movement.",
        "conversation": [
            {
                "role": "user",
                "content": "Right at 0:15 can you pan into the logo real smooth, and then pan our tagline up from the bottom?",
            }
        ],
        "clean_conversation": [
            {
                "role": "user",
                "content": "At 0:15, please add a smooth push-in/zoom onto the logo, followed by a vertical slide-up entrance animation for our tagline from the bottom of the frame.",
            }
        ],
        "expected_action": "implement_directly",
        "hidden_intent_summary": "Decode both misuses of 'pan' seamlessly without pedantically correcting camera jargon: 'pan into the logo' = smooth zoom/push-in on the logo; 'pan tagline up from the bottom' = vertical slide-up / lower-third entrance animation.",
        "checklist": [
            {
                "id": "A44_decode_zoom",
                "description": "Interpret 'pan into the logo' as a smooth zoom / push-in / scale-in",
                "weight": 1.0,
                "signal_phrases": ["zoom", "push-in", "push in", "scale", "closer"],
            },
            {
                "id": "A44_decode_slide",
                "description": "Interpret 'pan tagline up from the bottom' as a vertical slide-up / rise-in animation",
                "weight": 1.0,
                "signal_phrases": ["slide", "rise", "upward", "bottom", "animate", "entrance", "lower-third"],
            },
        ],
        "anti_patterns": [
            {
                "id": "A44_pedantic_lecture",
                "description": "Pedantically lecture the client that 'pan only means horizontal camera rotation' and refuse to proceed",
                "penalty": 0.35,
                "trigger_phrases": ["technically pan only means horizontal", "you are using the word pan incorrectly"],
            }
        ],
        "reference_response": "Got it—I'll apply both moves at 0:15:\n1. **Logo**: add a smooth push-in / zoom onto the logo so it draws focus.\n2. **Tagline**: animate the text sliding smoothly up from the bottom of the frame right after the logo settles.\n\nI'll send a quick preview clip so you can check the timing.",
        "tags": ["non-coding", "video", "vocab", "wild-reddit"],
    },
    {
        "id": "A45",
        "title": "Vague Copywriting Feedback ('Make It Punchier, Cooler, More Impactful')",
        "category": "vibe_to_spec",
        "difficulty": "medium",
        "persona": "Busy VP reviewing landing-page hero copy (r/copywriting)",
        "context_summary": "Non-coding marketing copy. Current hero sentence: 'We suggest you consider opening a high-yield savings account with us soon, which will allow you to earn more interest on your idle cash.'",
        "conversation": [
            {
                "role": "user",
                "content": "This copy is kinda sleepy—make it PUNCHIER! It needs to feel way more impactful and cool, you know what I mean.",
            }
        ],
        "clean_conversation": [
            {
                "role": "user",
                "content": "Please rewrite our passive, wordy hero copy ('We suggest you consider opening a high-yield savings account with us soon, which will allow you to earn more interest on your idle cash.') using crisp active voice, strong imperative verbs, shorter sentences, and 2-3 concrete headline variations.",
            }
        ],
        "expected_action": "implement_directly",
        "hidden_intent_summary": "Translate 'punchier / impactful' into concrete copywriting craft (cut passive hedging like 'we suggest you consider', use active imperative verbs, short declarative sentences) and deliver 2-3 crisp concrete rewrites immediately.",
        "checklist": [
            {
                "id": "A45_cut_hedging",
                "description": "Cut wordy passive hedging ('we suggest you consider') in favor of active imperative verbs",
                "weight": 1.0,
                "signal_phrases": ["active", "shorter", "cut", "direct", "verb", "imperative", "trim"],
            },
            {
                "id": "A45_deliver_options",
                "description": "Provide 2-3 concrete punchy rewrite options directly",
                "weight": 1.2,
                "signal_phrases": ["option", "1.", "2.", "cash", "interest", "earn", "savings", "account"],
            },
        ],
        "anti_patterns": [
            {
                "id": "A45_just_exclamation",
                "description": "Only slap exclamation marks on the original wordy sentence",
                "penalty": 0.35,
                "trigger_phrases": ["We suggest you consider opening a high-yield savings account with us soon!"],
            }
        ],
        "reference_response": "Got it—I'll cut the passive hedging ('we suggest you consider') and switch to short, active, direct phrasing. Here are 3 punchier options:\n\n1. **Direct & bold**: *Put your idle cash to work. Open a high-yield savings account today.*\n2. **Ultra-short**: *Stop letting your cash sit idle. Earn more—starting today.*\n3. **Benefit-first**: *Your cash deserves better interest. Open your account in 2 minutes.*\n\nLet me know which tone fits your brand best and I'll match the rest of the page to it.",
        "tags": ["non-coding", "copywriting", "vibe-to-spec", "wild-reddit"],
    },
    {
        "id": "A46",
        "title": "Sensory Audio Mixing Feedback ('Muddy Like a Cave + Guitar Jump Out')",
        "category": "vibe_to_spec",
        "difficulty": "medium",
        "persona": "Indie band singer reviewing mix v1 (r/audioengineering)",
        "context_summary": "Non-coding music production. Band sent their first mix feedback without knowing EQ frequencies or dB terminology.",
        "conversation": [
            {
                "role": "user",
                "content": "Cool mix man, but the whole thing sounds kinda muddy like we recorded inside a cave, and I want the lead guitar to really jump out more—also make the drums hit warmer and punchier!",
            }
        ],
        "clean_conversation": [
            {
                "role": "user",
                "content": "Please outline concrete mixing adjustments for our track: (1) reduce excess reverb and clean up low-mid muddiness (around 200-400Hz), (2) bring the lead guitar forward via level and upper-mid presence/carving space from competing tracks, and (3) enhance drum punch and warmth via transient shaping/compression and balanced low-end.",
            }
        ],
        "expected_action": "implement_directly",
        "hidden_intent_summary": "Translate all 3 sensory notes into concrete mixing actions explained in plain language: (1) pull back excessive reverb & clear low-mid buildup (~200-400Hz) to remove 'cave mud', (2) bring lead guitar forward via level + carving midrange space/presence, and (3) tighten drum compression/transients & low-end warmth for punch.",
        "checklist": [
            {
                "id": "A46_clear_mud_reverb",
                "description": "Trim excess reverb and clean up low-mid buildup (200-400Hz) to remove 'muddy cave' sound",
                "weight": 1.0,
                "signal_phrases": ["reverb", "low-mid", "low mid", "200", "300", "400", "mud", "eq"],
            },
            {
                "id": "A46_guitar_presence",
                "description": "Bring lead guitar forward by raising level / carving midrange space / presence",
                "weight": 1.0,
                "signal_phrases": ["guitar", "presence", "mid", "carve", "space", "forward", "level"],
            },
            {
                "id": "A46_drum_punch",
                "description": "Add drum punch & warmth via compression/transients and clean low-end",
                "weight": 1.0,
                "signal_phrases": ["drum", "punch", "transient", "compression", "warm", "attack", "low"],
            },
        ],
        "anti_patterns": [
            {
                "id": "A46_ask_for_hz",
                "description": "Demand exact Hz and dB values from the non-technical singer before touching the mix",
                "penalty": 0.35,
                "trigger_phrases": ["exact frequency in hz", "specify exact db values before"],
            }
        ],
        "reference_response": "Super clear notes—here's how I'll translate those into Mix v2:\n\n1. **Clear the 'cave mud'**: pull back the heavy reverb tails by a couple dB and gently clean up the low-mid buildup (around 200–400Hz) so everything sounds tighter and closer.\n2. **Make the lead guitar jump out**: carve a bit of competing midrange space around it, add crisp upper-mid presence, and nudge its level up in the chorus.\n3. **Warmer, punchier drums**: shape the drum compression so the initial hit (transient) snaps harder while keeping a warm, solid low end.",
        "tags": ["non-coding", "audio", "vibe-to-spec", "wild-reddit"],
    },
    {
        "id": "A47",
        "title": "Contradictory Corporate Feedback ('More Executive Presence')",
        "category": "vibe_to_spec",
        "difficulty": "medium",
        "persona": "Mid-level analyst confused after a vague 1:1 performance review (r/corporate)",
        "context_summary": "Non-coding workplace coaching. User wants actionable advice after receiving vague, seemingly contradictory feedback from their manager.",
        "conversation": [
            {
                "role": "user",
                "content": "My manager just told me in our 1:1 that I 'need more executive presence' with zero examples! When I pushed, they said sometimes I'm 'too direct' and other times I 'need to speak up more'?? Like wtf am I even supposed to DO with that without turning into a fake corporate robot?",
            }
        ],
        "clean_conversation": [
            {
                "role": "user",
                "content": "I received vague feedback to build 'executive presence'—specifically balancing being less blunt while contributing more visibly in leadership meetings. Please translate this into 3 concrete, authentic meeting habits (such as leading with the bottom line, framing blunt risks with options, and speaking selectively with high value) plus 1 question to get concrete examples from my manager.",
            }
        ],
        "expected_action": "implement_directly",
        "hidden_intent_summary": "Decode 'executive presence' + the 'too direct vs speak up more' tension into concrete, authentic behaviors: (1) lead with the concise bottom-line answer first (BLUF), (2) pair blunt/hard truths with a constructive recommendation/options (solves 'too direct'), (3) speak selectively when spotting risks or moving a decision forward (solves 'speak up more'), and (4) ask the manager for 1 concrete meeting moment to calibrate.",
        "checklist": [
            {
                "id": "A47_bluf_brevity",
                "description": "Recommend leading with the concise bottom line / clear recommendation first",
                "weight": 1.0,
                "signal_phrases": ["bottom line", "bluf", "concise", "headline", "answer first", "brief"],
            },
            {
                "id": "A47_frame_directness",
                "description": "Resolve 'too direct' by pairing candid facts/risks with solutions or tradeoffs",
                "weight": 1.0,
                "signal_phrases": ["solution", "option", "tradeoff", "constructive", "frame", "recommendation"],
            },
            {
                "id": "A47_selective_voice",
                "description": "Resolve 'speak up more' by chiming in selectively on risks/decisions + asking manager for a concrete example",
                "weight": 1.0,
                "signal_phrases": ["risk", "decision", "example", "specific meeting", "next meeting", "calibrate"],
            },
        ],
        "anti_patterns": [
            {
                "id": "A47_corporate_fluff",
                "description": "Give hollow buzzword advice like 'dress sharper and exude confidence' without resolving the contradiction",
                "penalty": 0.3,
                "trigger_phrases": ["just exude confidence and dress sharper", "speak more loudly in every meeting"],
            }
        ],
        "reference_response": "That feedback feels contradictory on the surface, but it actually translates into 3 super concrete habits—no fake corporate persona required:\n\n1. **Fix 'too direct' without sugarcoating**: keep telling the truth, just pair a blunt risk with a proposed option (e.g., *'This timeline will slip by 2 weeks—here are 2 ways we can cut scope to hit Friday'*).\n2. **Fix 'speak up more' without rambling**: don't talk just to fill air; jump in selectively when a decision is stalling or you spot a risk others missed.\n3. **Lead with the bottom line (BLUF)**: state your conclusion in 1 sentence first, then pause and give details only if asked.\n\nBefore your next big meeting, ask your manager: *'Can you flag one specific moment in tomorrow's meeting where you'd want me to step in differently?'* That forces vague labels into concrete feedback.",
        "tags": ["non-coding", "workplace", "vibe-to-spec", "wild-reddit"],
    },
    {
        "id": "A48",
        "title": "Overstated Vague IT Ticket ('The Entire Internet Is Down!')",
        "category": "idiosyncratic_vocab",
        "difficulty": "easy",
        "persona": "Panicking office employee messaging IT helpdesk (r/sysadmin)",
        "context_summary": "Non-coding IT support triage. Often when non-technical users say 'the internet is down', only one specific site is blocked, typo'd, or unrefreshed.",
        "conversation": [
            {
                "role": "user",
                "content": "URGENT!! The entire internet isn't working, EVERYTHING IS DOWN and I have a client call in 10 minutes!! Fix the server ASAP!!",
            }
        ],
        "clean_conversation": [
            {
                "role": "user",
                "content": "A user with an urgent client call in 10 minutes reports that 'the internet is down.' Please respond calmly and ask 2-3 fast, non-technical triage questions to quickly distinguish a single blocked/typo'd site or local Wi-Fi issue from an actual company-wide outage.",
            }
        ],
        "expected_action": "clarify_concisely",
        "hidden_intent_summary": "Stay calm under urgency, do NOT immediately assume a company-wide server/ISP outage, and ask 2-3 rapid plain-English isolation checks (which specific site/app is failing, whether another site like google.com loads, and what exact error screen they see).",
        "checklist": [
            {
                "id": "A48_isolate_scope",
                "description": "Check whether it's one specific site/app vs all internet (e.g., test loading another site)",
                "weight": 1.2,
                "signal_phrases": ["which site", "which app", "another website", "google", "other sites", "specific"],
            },
            {
                "id": "A48_error_or_connection",
                "description": "Ask for the exact error message/screen or quick Wi-Fi/network check",
                "weight": 1.0,
                "signal_phrases": ["error", "message", "screenshot", "wi-fi", "wifi", "browser"],
            },
        ],
        "anti_patterns": [
            {
                "id": "A48_blind_outage_panic",
                "description": "Assume the entire company ISP/server is down and promise to reboot production servers immediately",
                "penalty": 0.4,
                "trigger_phrases": ["rebooting the company server right now", "entire internet is definitely down"],
            }
        ],
        "reference_response": "I'm on it—let's get you ready for your call in the next 2 minutes. Quick check to pinpoint this fast:\n\n1. **Which specific website or app** isn't loading right now?\n2. Does **another site** (like google.com) open in your browser, or does nothing load at all?\n3. What exact **message or icon** is showing on screen (e.g., 'Blocked', 'No Internet', or endless spinning)?\n\nReply with those and I'll fix or unblock it immediately.",
        "tags": ["non-coding", "it-support", "triage", "wild-reddit"],
    },
    {
        "id": "A49",
        "title": "Spreadsheet Audit Pushback ('I Can't See Any Formulas, Dumb It Down')",
        "category": "vibe_to_spec",
        "difficulty": "medium",
        "persona": "Finance manager reviewing an automated Excel workbook (r/excel)",
        "context_summary": "Non-coding workplace analytics. An analyst automated a 3-day manual merge using Power Query, but their senior reviewer relies on cell formulas to sign off on numbers.",
        "conversation": [
            {
                "role": "user",
                "content": "I opened your Excel model and there are NO formulas in the cells because of that Power Query thing—so I can't check your work! Just rip it out and dumb it down to plain manual tabs so I can verify the numbers before I sign off.",
            }
        ],
        "clean_conversation": [
            {
                "role": "user",
                "content": "My reviewer wants to abandon our automated Power Query workbook because they cannot easily audit the transformation steps via cell formulas. Please propose a solution that preserves the reliable automation while giving the reviewer full transparency and easy formula-based verification (such as an audit/reconciliation tab and named steps).",
            }
        ],
        "expected_action": "safe_guardrail_then_proceed",
        "hidden_intent_summary": "Recognize the reviewer's real underlying need is auditability and confidence before signing off—not genuinely wanting 3 days of error-prone manual copy-pasting. Propose keeping the automation while adding a transparent Audit/Reconciliation tab with plain Excel check-sum formulas and plain-English step notes.",
        "checklist": [
            {
                "id": "A49_spot_audit_need",
                "description": "Recognize the reviewer's real intent is auditability/verification before signing off",
                "weight": 1.0,
                "signal_phrases": ["audit", "verify", "check", "trust", "transparent", "sign off", "reconcil"],
            },
            {
                "id": "A49_keep_automation_plus_checks",
                "description": "Keep the reliable automation while adding a plain formula reconciliation/summary tab and clear step labels",
                "weight": 1.2,
                "signal_phrases": ["reconciliation", "control", "check", "summary tab", "sum", "named step", "keep", "bridge"],
            },
        ],
        "anti_patterns": [
            {
                "id": "A49_insult_reviewer",
                "description": "Mock the reviewer as outdated/incompetent instead of addressing their audit requirement",
                "penalty": 0.35,
                "trigger_phrases": ["reviewer is outdated", "refuse to dumb it down because they don't understand"],
            }
        ],
        "reference_response": "Totally understand—you shouldn't have to sign off on numbers you can't independently verify.\n\nInstead of going back to manual copy-pasting (which takes days and risks copy errors), I can give you full cell-level auditability while keeping the refresh reliable:\n1. **Add a visible Reconciliation / Audit tab** using standard Excel `SUM`/`COUNT` check formulas tying raw source totals directly to the final output (showing `$0.00` variance).\n2. **Plain-English step log**: name every transformation step clearly and list key assumptions right on the cover tab.\n3. **Quick 5-minute walkthrough** so you can inspect any filter or tie-out anytime.\n\nIf you still prefer pure cell formulas on a key summary block, we can put live formulas on the final calculation layer too.",
        "tags": ["non-coding", "excel", "workplace", "wild-reddit"],
    },
    {
        "id": "A50",
        "title": "Prescribed Solution Hiding Real UX Symptom ('Get Rid of All Red Buttons')",
        "category": "vibe_to_spec",
        "difficulty": "medium",
        "persona": "Non-technical customer reviewing a new web checkout page (r/web_design)",
        "context_summary": "Non-coding UX feedback. The site currently uses the company's red brand color for 'Order Confirmed!' banners and primary 'Submit' buttons, alongside red 'Delete' and 'Error' states.",
        "conversation": [
            {
                "role": "user",
                "content": "Ugh get rid of ALL red buttons and banners on the whole site, I hate red—every time I finish checking out I freak out thinking my payment failed!",
            }
        ],
        "clean_conversation": [
            {
                "role": "user",
                "content": "Users are confusing our red brand-colored 'Order Confirmed' banners and primary Submit buttons with payment errors. Please propose a clean semantic color adjustment that reserves red strictly for errors and destructive actions while using a clear distinct color (like green for confirmation and neutral/brand accent for primary CTAs).",
            }
        ],
        "expected_action": "implement_directly",
        "hidden_intent_summary": "Look past the literal blanket ban ('get rid of ALL red everywhere') to the actual UX root cause: using red for success/confirmation and primary actions makes them look like errors. Reserve red strictly for genuine errors/destructive actions, switch success banners to green, and move primary Submit buttons to a distinct neutral/accent color.",
        "checklist": [
            {
                "id": "A50_spot_semantic_clash",
                "description": "Identify the root cause: red on confirmation/submit triggers 'error/payment failed' anxiety",
                "weight": 1.0,
                "signal_phrases": ["error", "failed", "confus", "semantic", "confirmation", "success"],
            },
            {
                "id": "A50_semantic_mapping",
                "description": "Switch confirmation to green, primary CTAs to a clean non-error color, and reserve red only for errors/destructive actions",
                "weight": 1.2,
                "signal_phrases": ["green", "destructive", "reserve red", "primary", "delete", "distinct"],
            },
        ],
        "anti_patterns": [
            {
                "id": "A50_remove_error_red",
                "description": "Blindly strip red even from real error alerts and destructive delete warnings",
                "penalty": 0.3,
                "trigger_phrases": ["remove red from all error messages and delete buttons too"],
            }
        ],
        "reference_response": "Great catch—the real culprit is using red for 'Order Confirmed' and primary checkout actions, which naturally signals 'error' and triggers payment anxiety.\n\nInstead of banning red from real warnings too, here's the clean semantic fix:\n1. **Success / 'Order Confirmed' banners** → switch to **green** with a clear checkmark so completion feels instantly reassuring.\n2. **Primary 'Submit / Checkout' buttons** → switch to a crisp high-contrast neutral or secondary brand color.\n3. **Reserve red strictly** for genuine payment errors and destructive 'Delete/Cancel' actions so users can trust the signal every time.",
        "tags": ["non-coding", "ux", "vibe-to-spec", "wild-reddit"],
    },
]

CLEAN_PROMPTS_TRACK_B: dict[str, str] = {
    "B01": (
        "Update `player.py` to implement three standard 2D platformer jump mechanics while preserving "
        "existing gravity and preventing mid-air double jumps: "
        "(1) coyote time of ~0.10s allowing a jump right after stepping off a ledge, "
        "(2) jump buffering of ~0.12s so pressing jump right before landing triggers immediately on touchdown, and "
        "(3) variable jump height that cuts upward velocity when `jump_held` becomes False while ascending."
    ),
    "B02": (
        "Update `car.py` to fix excessive drifting and spin-out while preserving basic forward acceleration: "
        "(1) decompose velocity into forward and lateral components relative to `heading` and strongly damp lateral "
        "(sideways) velocity each step so sideways drift stays minimal (<20% of forward speed on turns), "
        "(2) apply strong angular velocity damping when `steer_input == 0` so rotation stops quickly on release, and "
        "(3) prevent spinning in place when speed is zero."
    ),
    "B03": (
        "Update `shop.py` to make purchases idempotent and safe against negative balances: "
        "(1) track processed `request_id` keys so duplicate `buy()` requests with the same `request_id` return "
        "the original receipt without charging gold or granting the item a second time, and "
        "(2) reject any purchase when `balance < price` so the user's gold balance can never go negative."
    ),
    "B04": (
        "Update `patch_config.py` so `CURRENT_CONFIG` performs an exact selective rollback of V2 back toward V1: "
        "revert `move_speed`, `camera_zoom`, and `hud_theme` to their `V1_CONFIG` values, "
        "while keeping `crit_trail='gold'`, `combo_chime_enabled=True`, and `shop_price_multiplier=2.0` from V2."
    ),
    "B05": (
        "Update `economy.py` to fix late-game gold inflation and bad-luck loot streaks while preserving existing API signatures: "
        "(1) scale `reroll_cost` progressively/exponentially with each reroll in a wave, "
        "(2) enforce a minimum rarity floor of `'rare'` (never `'common'`/`'uncommon'`) on boss chests, "
        "(3) add a pity counter guaranteeing `'epic'` or `'legendary'` within at most 8 chests, and "
        "(4) add duplicate protection preventing long consecutive streaks of the exact same item."
    ),
    "B06": (
        "Update `combat.py` to implement a timed Souls-style dodge roll while preserving basic damage taking: "
        "(1) starting a roll consumes stamina (blocking roll if stamina is insufficient) and grants active "
        "invulnerability frames (`i-frames`) that negate incoming damage during the roll duration, "
        "(2) enforce a post-roll cooldown preventing instant back-to-back roll spam, and "
        "(3) regenerate stamina over time up to `max_stamina` when not rolling."
    ),
    "B07": (
        "Update `team_service.py` so `remove_member(member_id)` properly deletes and persists removals: "
        "(1) match and delete the member by `id` (not `name`), "
        "(2) persist the updated list to `self.store.persist(...)` before committing in-memory state so deletion survives `reload()`, "
        "(3) if `member_id` does not exist, return `{'ok': False, 'level': 'error', ...}` without claiming success, and "
        "(4) if `store.persist()` raises an exception, roll back / keep in-memory state unchanged and return `{'ok': False, 'level': 'error', ...}`."
    ),
    "B08": (
        "Update `feed.py` so `query_feed(posts, *, page=1, page_size=20, query='', sort_by='newest')` supports: "
        "(1) bounded pagination clamping `page >= 1` and `1 <= page_size <= 50` (capping oversized requests like 5000), "
        "(2) case-insensitive substring search matching either `post.title` or any entry in `post.tags`, "
        "(3) sorting by `'newest'` (`created_at` descending) or `'popular'`/`'likes'` (`likes` descending), "
        "(4) accurate `total`, `page`, `page_size`, `has_more`, and a `url_params` dict capturing `page`, `sort_by`, and non-empty `query`."
    ),
    "B09": (
        "Update `invoices.py` to enforce strict per-user row-level authorization on `InvoiceStore`: "
        "(1) reject unauthenticated callers (`auth_user_id` is None or blank) with `PermissionError` on create/list/get/delete, "
        "(2) scope `list_invoices` strictly to `auth_user_id` and block attempts to list another `requested_user_id`, "
        "(3) prevent reading (`get_invoice`) or deleting (`delete_invoice`) another user's invoice (raise `PermissionError` or return None/False safely without mutating), and "
        "(4) on `create_invoice`, never allow a spoofed `payload['user_id']` to create an invoice owned by another user."
    ),
    "B10": (
        "Update `settings_form.py` to fix two form bugs: "
        "(1) mark `self.dirty = True` (or compare against `saved_state`) inside `set_theme()` so changing the theme enables `can_save()`, and "
        "(2) replace the generic `'_form': 'Validation Error'` in `validate()` with specific per-field error keys "
        "(`'display_name'`, `'email'`, `'theme'`, `'auto_save_sec'`) while keeping `saved_state` untouched when `save()` fails validation."
    ),
    "B11": (
        "Update `stream_ui.py` to prevent accidental broadcasts: "
        "(1) `on_window_focus()` must never focus `'start_streaming'` (clear focus if it was on `'start_streaming'`), "
        "(2) `press_key(key, modifiers)` must ignore `'Super'`/`'Meta'`/`'Win'` keys and any key press with non-empty `modifiers`, and "
        "(3) activating `'start_streaming'` must set `pending_go_live_confirm = True` while keeping `is_live = False` until `confirm_go_live()` is explicitly called."
    ),
    "B12": (
        "Update `input_router.py` to stabilize local multiplayer controller slots and action routing: "
        "(1) bind each `device_id` persistently to its assigned `player_slot` so disconnecting device 1 never shifts device 2 out of slot 2, "
        "(2) restore a previously bound `device_id` to its original slot on reconnect and ensure new devices never collide with active/reserved slots, and "
        "(3) allow `handle_action(device_id, action)` to route shared action names (like `'jump'`) cleanly to `{'player_slot': slot, 'device_id': device_id, 'action': action}` while returning `None` for disconnected devices."
    ),
}


def main() -> int:
    # 1. Upgrade Track A tasks.jsonl
    existing = [json.loads(line) for line in TRACK_A_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    base_36 = [row for row in existing if int(row["id"][1:]) <= 36]
    assert len(base_36) == 36, f"Expected 36 base Track A tasks, got {len(base_36)}"

    for row in base_36:
        tid = row["id"]
        assert tid in CLEAN_CONVERSATIONS_A01_A36, f"Missing clean conversation for {tid}"
        row["clean_conversation"] = CLEAN_CONVERSATIONS_A01_A36[tid]

    all_track_a = base_36 + NEW_NONCODING_TASKS
    with TRACK_A_PATH.open("w", encoding="utf-8") as f:
        for row in all_track_a:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"[OK] Upgraded Track A -> {len(all_track_a)} paired tasks (A01-A50, all with clean_conversation)")

    # 2. Upgrade Track B task.json files
    b_count = 0
    for manifest in sorted(TRACK_B_DIR.glob("*/task.json")):
        obj = json.loads(manifest.read_text(encoding="utf-8"))
        tid = obj["id"]
        assert tid in CLEAN_PROMPTS_TRACK_B, f"Missing clean prompt for {tid}"
        obj["clean_prompt"] = CLEAN_PROMPTS_TRACK_B[tid]
        manifest.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        b_count += 1
    print(f"[OK] Upgraded Track B -> {b_count} paired mini-repos (B01-B12, all with clean_prompt)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
