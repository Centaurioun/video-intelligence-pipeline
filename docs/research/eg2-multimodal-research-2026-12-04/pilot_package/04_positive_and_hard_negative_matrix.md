# Positive, Boundary, Hard-Negative & Unknown Visual Review Matrix
*(Quick Desk Reference for Dataset Reviewers — No Technical Background Needed)*

**How to Use This Guide:**  
When reviewing photos in `05_annotation_and_adjudication_template.csv`, you are answering one question per row:  
**"Does this photo clearly show what the search query is asking for?"**

You have **four active choices** (plus `UNJUDGED` if you haven't reviewed it yet):

| Choice (`relevance_state`) | Number (`grade`) | Plain-English Meaning |
|---|---|---|
| **`STRICT`** | `3` | **Yes — Unmistakable Match.** Every required body cue is clearly visible, and every look-alike trap is ruled out. |
| **`BROAD_ONLY`** | `1` or `2` | **Partly / Broadly Relevant, Not Exact.** Clearly classical ballet or the right general setting/family, but misses one strict detail (e.g., an *attitude devant* when the query asked for *attitude derrière*, or a clear ballet rehearsal studio when querying a specific pose family). |
| **`IRRELEVANT`** | `0` | **Clearly Not This Concept.** We can see the body/scene clearly enough to be sure it is something else (including deliberate look-alike hard negatives!). |
| **`UNKNOWN`** | *(Leave blank!)* | **Cannot Tell / Occluded / Mid-Transition.** Feet are cut off, knee is hidden behind a skirt, lighting is too dark, or it is a blurry mid-action snapshot. **NEVER enter `0` for "Cannot Tell"!** |

---

## Visual Decision Matrix for the 6 Core Static Poses

| Query Concept | `STRICT` (`grade = 3`) — What You MUST See | `BROAD_ONLY` (`grade = 1` or `2`) — Close / Broader Match | `IRRELEVANT` (`grade = 0`) — Clear Look-Alike Traps | `UNKNOWN` *(Grade MUST stay blank!)* — When to Abstain |
|---|---|---|---|---|
| **1. `arabesque`** | • Supporting leg grounded.<br>• Working leg raised behind.<br>• **Rear knee is visibly straight**.<br>• Any classical arm position (1st–4th) is OK. | • Clear ballet rehearsal/stage scene with a dancer in related classical extension (e.g., low *tendu derrière* lift or ambiguous ballet line where discipline is unmistakably classical ballet, `grade=1`). | • **Attitude derrière** (rear knee clearly bent).<br>• **Arabesk music** concert singer/band.<br>• Neutral standing in a tutu.<br>• Gym stretch / non-ballet lunge. | • Rear leg or knee is cropped out of frame, hidden behind a romantic tutu, or hidden by a straight-on camera angle.<br>• Too dark/blurry to verify straight vs. bent knee. |
| **2. `attitude_derriere`** | • One-leg balance.<br>• Raised rear leg behind the torso with **clear knee bend**.<br>• Turned-out classical line. | • *Attitude devant* (front) or *attitude à la seconde* (side) — clearly an *attitude*, but NOT *derrière* (`grade=2`). | • **Arabesque** (rear leg clearly straight).<br>• **Retiré** (foot tucked next to knee, leg not extended behind).<br>• Non-ballet yoga/gymnastics pose. | • Camera angle hides whether the raised back leg is bent or straight.<br>• Heavy motion blur or shadow over rear leg. |
| **3. `retire`** | • One-leg balance.<br>• Turned-out working thigh.<br>• **Pointed foot held clearly at/near supporting knee**. | • Held low *sur le cou-de-pied* (foot at ankle instead of knee) or unmistakable classical one-leg turn preparation (`grade=1..2`). | • **Plié** (both feet on floor).<br>• **Arabesque** / **Attitude**.<br>• Unturned parallel "flamingo" stretch.<br>• Standing at rest at the barre. | • Looks like a mid-action frame where the dancer may be brushing through *passé* into a kick (`mouvement_ambigu`), or supporting knee is occluded. |
| **4. `plie`** | • **Both knees visibly bent** in **turned-out ballet stance** (1st, 2nd, 4th, or 5th).<br>• Feet visible on the floor. | • Clear ballet warm-up knee bend where turnout is partial/angled but context is clearly classical ballet (`grade=1`). | • **Non-ballet athletic squat** (parallel feet/knees, no turnout).<br>• **Retiré** (one-leg hold).<br>• Standing straight with locked knees. | • Knees or feet cropped off at bottom of frame, or long skirt completely covers knee bend. |
| **5. `tendu`** | • Straight working leg extended out.<br>• **Pointed toe/foot visibly touching the floor**.<br>• Supporting leg bearing weight. | • Held low extension where ballet form is obvious, or classical preparation position right before extension (`grade=1`). | • **Airborne foot (*dégagé* height)** where a clear gap exists between pointed toe and floor!<br>• **Plié**.<br>• Neutral standing in first position. | • Floor line is cropped out, covered by stage fog/curtain, or shadow hides whether the toe touches the floor. |
| **6. `pointe_demi_pointe`** | • Weight visibly supported **on pointe shoe tips** (`en pointe`) OR **high on the balls of the feet with raised heels** (`demi-pointe`). | • Clear ballet balance where one heel lift is partially obscured by angle/skirt (`grade=1`), if clearly not flat-footed. | • **Flat-footed standing in pointe shoes** (heels resting on floor!).<br>• **Plié** with flat heels.<br>• Non-ballet barefoot walking. | • Ankles/feet are cropped out or too dark to tell if heels are lifted off the floor. |

---

## Visual Decision Matrix for Setting, Garment & Non-Ballet Controls

| Query Concept | `STRICT` (`grade = 3`) | `BROAD_ONLY` (`grade = 1` or `2`) | `IRRELEVANT` (`grade = 0`) | `UNKNOWN` *(Blank Grade!)* |
|---|---|---|---|---|
| **`studio_de_danse`** | Rehearsal room with visible barre, mirror wall, marley floor, or studio class layout. | Indoor room with dance wear/rehearsal cues (`grade=1`). | Performance stage with theatre curtains (`theatre`), outdoor park, concert hall. | Tight close-up showing only torso/face with zero room cues. |
| **`theatre`** | Raised stage, theatrical curtains/wings, stage spotlighting, or auditorium seating. | Rehearsal room with stage lighting rig (`grade=1`). | Bright daytime rehearsal studio with barre & mirrors (`studio_de_danse`). | Plain close-up with no background visible. |
| **`tutu`** | Visible **structured layered net/tulle tutu** (classical pancake/bell or romantic calf-length tutu). | Soft ballet practice skirt/costume in ballet setting (`grade=1` only if query is broad garment, else `IRRELEVANT` for strict tutu). | Plain leotard + tights, wrap skirt, street clothes, or gym wear. | Extreme crop above the waist. |
| **`barre_practice`** | Studio wooden/metal **barre visibly present** with dancer(s) using or alongside it. | Rehearsal studio without visible barre (`grade=1` if mirror/floor clearly visible). | Center-floor stage or outdoor scene with no barre; non-dance pub/barroom! | Cropped so background apparatus is invisible. |
| **`danse_non_ballet`** | Clear non-ballet activity (hip-hop, jazz, yoga, walking, basketball, concert singer). | Ambiguous contemporary movement without clear classical ballet (`grade=1`). | Classical ballet pose (*arabesque*, *plié*, *tendu*, etc.) or ballet barre class. | Too dark/cropped to tell what activity the person is doing. |
| **`arabesk_music`** | Turkish *arabesk* music singer/instrumentalist concert stage performance (zero ballet). | Non-ballet music concert stage (`grade=2`). | Classical ballet *arabesque* pose (even on a lit theatre stage!). | Blurred silhouette on dark stage with no instrument/pose cues. |

---

## Reviewer Self-Check Before Saving Any Spreadsheet Row

1. Did I ever write `0` when I actually meant *"I can't see the feet/knee/floor"*? -> Change to `UNKNOWN` and **clear the `grade` cell so it is blank**!
2. Did I write a real person's name or a computer file path anywhere in `sample_id` or `reviewer_notes`? -> Remove it! Use only opaque IDs (`smp_...`, `rev_...`).
3. Did I check whether I have a **conflict** or **hesitation**? -> Write a brief plain-language note in `uncertainty` and flag for senior ballet SME tie-break (`adjudication_ref`).
