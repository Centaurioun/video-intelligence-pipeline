# Baseline Catalog & Visual Ground Truth (59 Persisted Frames)

**Video Target:** `corpus-video-01` (1440x2560 HEVC, 265.33 seconds duration)
**Generation ID:** `83d78495c6b435e5045619f2b7266b50555892a502666d0574154976ca1deeee`
**Embedding Space:** `google/siglip2-base-patch16-224` (768-dim, float32, L2-normalized)
**Sampling Policy:** `coarse-pts-4.5s` (59 sample frames, 4.5s step, PTS 0 to 156630)
**Thumbnail Geometry:** 90x160 JPEG (9:16 portrait)

---

## 1. Ground Truth Summary & Candidate Pool Sizes

| Category | Strict Count | Broad Count | Strict Frame Range / IDs | Key Visual Distinguishers |
| :--- | :---: | :---: | :--- | :--- |
| **Dance Studio / Rehearsal** | **25** (42.4%) | **25** (42.4%) | Rows 13–37 | Ballet barres, wall mirrors, grey marley dance floor, fluorescent ceiling panels, group ballet/modern choreography rehearsal |
| **Theater Stage Performance** | **8** (13.6%) | **10** (16.9%) | Rows 50–57 *(Strict)*<br>Rows 49–58 *(Broad)* | High-contrast distant stage proscenium, bright illuminated stage in pitch-black auditorium, solitary dancer performing under spotlight |
| **European City Square / Urban** | **6** (10.2%) | **9** (15.3%) | Rows 38, 39, 42, 43, 45, 46 *(Strict)*<br>+ Rows 40, 41, 47 *(Broad)* | Piazza Castello / Castello Sforzesco, Piazza del Duomo, Milan street with tram, pedestrian crowds, ornate classical architecture |
| **Travel & Transit (Negative)** | **13** (22.0%) | **13** (22.0%) | Rows 0–12 | Airport terminal corridors, baggage halls, aircraft cabin rows, gate lounge |
| **Other Indoor / Ambiguous** | **2** (3.4%) | **2** (3.4%) | Row 44 (Pavement), Row 48 (Starbucks Roastery) | Row 44 is ambiguous pavement texture; Row 48 is indoor commercial cafe |

> **Critical Discovery for Track Y1 (Root Cause):**
> 1. **Candidate Presence Confirmed (Y1.S2):** True positive theater stage frames **do exist** in the index (Rows 50–57, exactly 8 consecutive frames of stage dancing). The 0/10 retrieval failure in the Owner Alpha test was **not** due to missing candidates, but due to severe retrieval ranking failure!
> 2. **Studio vs Stage Dominance (Y1.S3):** In the Owner test for `ballet dancers performing on a theater stage`, SigLIP2 Base retrieved 10 Dance Studio frames (Rows 36, 35, 33, 32, 37, 34, 31, 23, 28, 19). Eight of these 10 overlapped identically with the Studio query results.
> 3. **Visual Representation Limitations (Y1.S4):**
>    - Stage frames (50–57) feature an extreme low-key composition: >70% of the frame is pure black auditorium pixels, with a distant, small dancer on a lit horizontal stage strip.
>    - In contrast, Dance Studio frames (13–37) have high-key, fully lit human figures occupying 30–60% of frame area.
>    - Because the text prompt included `"dancers"`, the visual presence of large, clear dancers in the studio dominated the embedding similarity over the dark, distant theater proscenium!

---

## 2. Quantitative Evaluation Metric Formulas (For Track Y2)

To evaluate retrieval quality objectively across categories with unequal pool sizes, the following standard metrics are formally defined:

### 2.1 Precision@K ($P@K$)
$$\text{Precision}@K = \frac{|\{r \in \text{Top-}K : \text{label}(r) \text{ is RELEVANT}\}|}{K}$$
- Evaluated for $K \in \{1, 5, 10\}$.
- $P@1 \in \{0.0, 1.0\}$: Whether the single highest-scoring retrieved frame matches the target category.
- $P@5, P@10 \in [0.0, 1.0]$: Fraction of relevant hits in the top 5 and top 10.

### 2.2 First-Relevant Rank ($R_1$) and Reciprocal Rank (RR)
$$R_1 = \min \{ \text{rank}(r) : \text{label}(r) \text{ is RELEVANT} \}$$
$$\text{RR} = \begin{cases} \frac{1}{R_1} & \text{if } R_1 \le K \\ 0.0 & \text{if no relevant item is found in top-}K \end{cases}$$
$$\text{MRR} = \frac{1}{|Q|} \sum_{q \in Q} \text{RR}(q)$$

### 2.3 Relevant-Rank Distribution
- Exact sequence of ranks occupied by true positives: $\{\text{rank}(r) : \text{label}(r) \text{ is RELEVANT}\}$.
- Summarized by $\min(R)$, $\text{median}(R)$, $\text{mean}(R)$, and $\max(R)$.

### 2.4 Normalized Precision@K ($nP@K$) for Unequal Positive Pools
When the total number of true positives $N_{\text{pos}}$ for a category is strictly less than $K$, standard $P@K$ is bounded above by $N_{\text{pos}} / K < 1.0$.
- For **Theater Stage (Strict)**: $N_{\text{pos}} = 8$. Even a perfect search retrieving all 8 positives in top-10 can only achieve $P@10 = 8/10 = 0.80$.
- For **City Square (Strict)**: $N_{\text{pos}} = 6$. The theoretical maximum $P@10$ is $6/10 = 0.60$.
- For **Dance Studio**: $N_{\text{pos}} = 25$. Theoretical maximum $P@10$ is $10/10 = 1.00$.

To eliminate pool-size bias during cross-category comparisons in Track Y2:
$$\text{Normalized Precision}@K = \frac{\text{Precision}@K}{\min(1.0, N_{\text{pos}} / K)}$$
$$\text{Recall}@K = \frac{|\{r \in \text{Top-}K : \text{label}(r) \text{ is RELEVANT}\}|}{N_{\text{pos}}}$$
Reporting $(P@K, nP@K, R@K, R_1, \text{RR})$ provides a mathematically rigorous, unbiased evaluation framework.

---

## 3. Comprehensive Frame Catalog (All 59 Samples)

| Row ID | Timestamp | PTS | Setting (Visually Observed) | Activity | Visual Clarity & Composition Notes | Evidence & Conf. | Studio? (S/B) | Stage? (S/B) | Square? (S/B) | Owner Alpha Rank |
| :---: | :---: | :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| 0 | `00:00:00.000` | `0` | Airport Terminal Interior | Young women standing with event lanyards/badges and documents | Clear indoor medium shot; large structural columns, digital signage, transit passengers in background. | VISUALLY_OBSERVED<br>(HIGH) | — / — | — / — | — / — | Square: #1 |
| 1 | `00:00:04.500` | `2700` | Airport Terminal Corridor | Smiling young women in event lanyards walking/posing near gate signage | Sharp medium shot, bright indoor lighting, background terminal overhead monitors visible. | VISUALLY_OBSERVED<br>(HIGH) | — / — | — / — | — / — | None |
| 2 | `00:00:09.000` | `5400` | Airport Departure Hall | Crowd of travelers walking with backpacks and luggage under vaulted roof | Wide high-angle indoor view of vast departure hall with architectural barrel arches. | VISUALLY_OBSERVED<br>(HIGH) | — / — | — / — | — / — | Square: #9 |
| 3 | `00:00:13.500` | `8100` | Airplane Cabin Interior | Passengers seated in commercial aircraft cabin | Clear medium shot showing commercial passenger seats (blue/orange upholstery) and front galley bulkhead. | VISUALLY_OBSERVED<br>(HIGH) | — / — | — / — | — / — | None |
| 4 | `00:00:18.000` | `10800` | Airplane Cabin Interior | Passengers seated along aisle | Looking down cabin aisle with passengers in seats; foreground passenger slightly out of focus. | VISUALLY_OBSERVED<br>(HIGH) | — / — | — / — | — / — | None |
| 5 | `00:00:22.500` | `13500` | Airplane Cabin Interior | Selfie portrait of seated young passenger | Close-up selfie portrait framing passenger face in airplane seat. | VISUALLY_OBSERVED<br>(HIGH) | — / — | — / — | — / — | None |
| 6 | `00:00:27.000` | `16200` | Airplane Cabin Interior | Passenger in white Hard Rock Cafe cap waving/smiling in seat | Medium shot inside cabin, passenger wearing cap gesturing to camera. | VISUALLY_OBSERVED<br>(HIGH) | — / — | — / — | — / — | None |
| 7 | `00:00:31.500` | `18900` | Airplane Cabin Interior | Two passengers seated side by side, girl with over-ear headphones | Clear medium shot across airplane seats. | VISUALLY_OBSERVED<br>(HIGH) | — / — | — / — | — / — | None |
| 8 | `00:00:36.017` | `21610` | Airplane Cabin Interior | Passengers seated, view down aisle with overhead lockers | Wide cabin perspective showing overhead bins and passenger heads. | VISUALLY_OBSERVED<br>(HIGH) | — / — | — / — | — / — | None |
| 9 | `00:00:40.517` | `24310` | Airplane Cabin Interior | Passenger looking down at phone screen in seat | Clear shot of seated passenger using mobile phone. | VISUALLY_OBSERVED<br>(HIGH) | — / — | — / — | — / — | None |
| 10 | `00:00:45.017` | `27010` | Airplane Cabin Interior | Cabin passenger view with multiple rows visible | Clear view down aisle rows, multiple passenger heads visible. | VISUALLY_OBSERVED<br>(HIGH) | — / — | — / — | — / — | None |
| 11 | `00:00:49.517` | `29710` | Airplane Cabin Interior | Two female passengers in foreground looking towards camera with phones | Clear foreground portrait with cabin aisle background. | VISUALLY_OBSERVED<br>(HIGH) | — / — | — / — | — / — | None |
| 12 | `00:00:54.017` | `32410` | Airport Gate Waiting Lounge | Two young women seated on airport waiting seats looking at phone | Large tarmac window in background with 'BtcTurk' sign on adjacent airport building. | VISUALLY_OBSERVED<br>(HIGH) | — / — | — / — | — / — | Square: #6 |
| 13 | `00:00:58.517` | `35110` | Dance Studio (Ballet Rehearsal Room) | Ballet dancers in black leotards lined up along barre practicing positions | Clear perspective along barre; wall barre, grey marley dance floor, fluorescent panels. | VISUALLY_OBSERVED<br>(HIGH) | ✓ / ✓ | — / — | — / — | None |
| 14 | `00:01:03.017` | `37810` | Dance Studio (Ballet Rehearsal Room) | Ballet dancers practicing barre exercises in leotards | Clear view down barre, ballerinas in purple/black leotards executing port de bras. | VISUALLY_OBSERVED<br>(HIGH) | ✓ / ✓ | — / — | — / — | None |
| 15 | `00:01:07.533` | `40520` | Dance Studio (Ballet Rehearsal Room) | Ballet dancers in black leotards practicing positions at barre | Clear perspective along barre, dancers in second/fifth position. | VISUALLY_OBSERVED<br>(HIGH) | ✓ / ✓ | — / — | — / — | None |
| 16 | `00:01:12.033` | `43220` | Dance Studio (Ballet Rehearsal Room) | Male and female ballet dancers practicing near large studio window | Bright natural daylight through large high window; male dancer in knee support and female ballerina. | VISUALLY_OBSERVED<br>(HIGH) | ✓ / ✓ | — / — | — / — | None |
| 17 | `00:01:16.533` | `45920` | Dance Studio (Ballet Rehearsal Room) | Dancers standing near portable barre stand and wall mirrors | Studio interior with freestanding barre base and reflection in wall mirrors. | VISUALLY_OBSERVED<br>(HIGH) | ✓ / ✓ | — / — | — / — | None |
| 18 | `00:01:21.033` | `48620` | Dance Studio (Ballet Rehearsal Room) | Long line of ballet dancers at wall barre in pose | Clear deep perspective of dance studio showing 7+ dancers along barre. | VISUALLY_OBSERVED<br>(HIGH) | ✓ / ✓ | — / — | — / — | None |
| 19 | `00:01:25.533` | `51320` | Dance Studio (Ballet Rehearsal Room) | Ballet dancers at wall barre with grey marley floor | Wide angle view across grey floor towards dancers at barre and far window. | VISUALLY_OBSERVED<br>(HIGH) | ✓ / ✓ | — / — | — / — | Studio: #9, Stage: #10 |
| 20 | `00:01:30.033` | `54020` | Dance Studio (Mirror Wall) | Dancers practicing at back barre reflected in full-length mirror wall | Wide view across smooth studio floor showing reflection of dancers in large mirrors. | VISUALLY_OBSERVED<br>(HIGH) | ✓ / ✓ | — / — | — / — | Studio: #10 |
| 21 | `00:01:34.533` | `56720` | Dance Studio (Mirror Wall) | Dancers lined along far barre reflected in mirror, ventilation duct visible | Large mirror wall showing dancers and ventilation duct on white wall. | VISUALLY_OBSERVED<br>(HIGH) | ✓ / ✓ | — / — | — / — | Studio: #3 |
| 22 | `00:01:39.033` | `59420` | Dance Studio (Center Floor) | Dancers moving dynamically across center floor in rehearsal | Open studio floor with dancers moving; large mirror in background. | VISUALLY_OBSERVED<br>(HIGH) | ✓ / ✓ | — / — | — / — | None |
| 23 | `00:01:43.533` | `62120` | Dance Studio (Center Floor) | Ballet rehearsal in center floor; young ballerina in red top / black skirt in foreground | Clear medium-wide shot of dancer in red top executing ballet pose, others around. | VISUALLY_OBSERVED<br>(HIGH) | ✓ / ✓ | — / — | — / — | Stage: #8 |
| 24 | `00:01:48.033` | `64820` | Dance Studio (Center Floor) | Dancers practicing center floor ballet combinations | Dancers in black leotards and red top executing steps in open studio. | VISUALLY_OBSERVED<br>(HIGH) | ✓ / ✓ | — / — | — / — | None |
| 25 | `00:01:52.533` | `67520` | Dance Studio (Center Floor) | Dancers rehearsing movement across studio floor | Wide studio view, dancers moving, large mirror wall. | VISUALLY_OBSERVED<br>(HIGH) | ✓ / ✓ | — / — | — / — | None |
| 26 | `00:01:57.033` | `70220` | Dance Studio (Mirror View) | Dancers practicing arm positions facing large mirror | Clear reflection in large mirror wall, barre along base. | VISUALLY_OBSERVED<br>(HIGH) | ✓ / ✓ | — / — | — / — | None |
| 27 | `00:02:01.533` | `72920` | Dance Studio (Mirror View) | Dancers in formation facing studio mirror | Dancers lined up facing mirror, clear reflection. | VISUALLY_OBSERVED<br>(HIGH) | ✓ / ✓ | — / — | — / — | None |
| 28 | `00:02:06.033` | `75620` | Dance Studio (Center Floor) | Dancers rehearsing choreography with instructor watching on right | Instructor standing in black watching group rehearse center floor. | VISUALLY_OBSERVED<br>(HIGH) | ✓ / ✓ | — / — | — / — | Stage: #9 |
| 29 | `00:02:10.550` | `78330` | Dance Studio (Center Floor) | Dancers in ballet poses across studio, instructor in background | Dancers spread out on grey floor executing poses. | VISUALLY_OBSERVED<br>(HIGH) | ✓ / ✓ | — / — | — / — | None |
| 30 | `00:02:15.050` | `81030` | Dance Studio (Contemporary Rehearsal) | Dancers in modern dance practice wear (t-shirts/shorts) in front of mirror | Studio mirror, wall clock, dancers in contemporary practice clothing. | VISUALLY_OBSERVED<br>(HIGH) | ✓ / ✓ | — / — | — / — | None |
| 31 | `00:02:19.550` | `83730` | Dance Studio (Contemporary Rehearsal) | Contemporary dancers rehearsing in front of mirror wall | Group of dancers in casual practice clothes; wall clock visible. | VISUALLY_OBSERVED<br>(HIGH) | ✓ / ✓ | — / — | — / — | Studio: #6, Stage: #7 |
| 32 | `00:02:24.050` | `86430` | Dance Studio (Choreography Instruction) | Male choreographer in black leading dance movements in front of mirror | Clear view of instructor demonstrating dynamic movement with dancers behind him. | VISUALLY_OBSERVED<br>(HIGH) | ✓ / ✓ | — / — | — / — | Studio: #1, Stage: #4 |
| 33 | `00:02:28.550` | `89130` | Dance Studio (Choreography Instruction) | Dancers performing synchronized modern dance choreography in studio | Dynamic synchronized dance pose, woman in white top and black shorts in foreground. | VISUALLY_OBSERVED<br>(HIGH) | ✓ / ✓ | — / — | — / — | Studio: #5, Stage: #3 |
| 34 | `00:02:33.050` | `91830` | Dance Studio (Choreography Instruction) | Dancers executing modern choreography movements in studio | Clear shot of dancers performing choreography together. | VISUALLY_OBSERVED<br>(HIGH) | ✓ / ✓ | — / — | — / — | Studio: #7, Stage: #6 |
| 35 | `00:02:37.550` | `94530` | Dance Studio (Choreography Instruction) | Choreographer in black executing dynamic movement with dancers behind | Clear shot of instructor moving dynamically across studio floor. | VISUALLY_OBSERVED<br>(HIGH) | ✓ / ✓ | — / — | — / — | Studio: #2, Stage: #2 |
| 36 | `00:02:42.050` | `97230` | Dance Studio (Choreography Instruction) | Choreographer in black with both arms raised high leading dancers | Choreographer center frame with arms up, studio dancers following pose. | VISUALLY_OBSERVED<br>(HIGH) | ✓ / ✓ | — / — | — / — | Studio: #4, Stage: #1 |
| 37 | `00:02:46.550` | `99930` | Dance Studio (Group Photo) | All dance students and dancers assembled in group photo pose on studio floor | Large group of dancers sitting and standing together in studio at end of class. | VISUALLY_OBSERVED<br>(HIGH) | ✓ / ✓ | — / — | — / — | Studio: #8, Stage: #5 |
| 38 | `00:02:51.050` | `102630` | Outdoor European Urban Street / Square (Milan) | Group outdoor selfie of students with historic architecture and trees in background | Bright natural sunny daylight, historic stone facade and green tree canopy in background. | VISUALLY_OBSERVED<br>(HIGH) | — / — | — / — | ✓ / ✓ | Square: #5 |
| 39 | `00:02:55.550` | `105330` | Historic European City Square (Piazza Castello / Castello Sforzesco, Milan) | Large group posing in public plaza in front of castle fountain and fortress tower | Unmistakable panoramic wide shot of Castello Sforzesco with central fountain and crowds under clear blue sky. | VISUALLY_OBSERVED<br>(HIGH) | — / — | — / — | ✓ / ✓ | None |
| 40 | `00:03:00.050` | `108030` | Historic European Landmark Portal (Castello Sforzesco Entrance) | People and students walking through historic stone archway with metal gate | High contrast between sunlit courtyard and shadow under large historic wrought-iron gate. | VISUALLY_OBSERVED<br>(HIGH) | — / — | — / — | — / ✓ | Square: #10 |
| 41 | `00:03:04.550` | `110730` | Historic European Landmark Vaulted Gateway (Castello Sforzesco) | Crowd walking through vaulted archway towards open castle courtyard/plaza | Stone arch framing bright outdoor castle courtyard beyond. | VISUALLY_OBSERVED<br>(HIGH) | — / — | — / — | — / ✓ | None |
| 42 | `00:03:09.050` | `113430` | European City Street (Milan City Center) | Pedestrians walking on wide sidewalk next to classical building and modern Milan tram | Grand classical ornate Italian architecture on right, modern tram on left street, pedestrians walking. | VISUALLY_OBSERVED<br>(HIGH) | — / — | — / — | ✓ / ✓ | None |
| 43 | `00:03:13.550` | `116130` | Historic European City Square Facade (Piazza dei Mercanti / Palazzo Giureconsulti, Milan) | Sightseeing / architectural view of historic clock tower and statue of St. Ambrose | Upward low-angle architectural view of clock tower, classical statues and relief carvings under blue sky. | VISUALLY_OBSERVED<br>(HIGH) | — / — | — / — | ✓ / ✓ | Square: #2 |
| 44 | `00:03:18.050` | `118830` | Pavement Ground Surface (Ambiguous Context) | Camera pointed down at stone paving / concrete ground with crack line | Close-up of stone pavement texture with crack; completely lacks contextual background. | EDITORIAL_INFERENCE<br>(LOW) | — / — | — / — | — / — | Square: #8 |
| 45 | `00:03:22.550` | `121530` | European City Square (Piazza del Duomo, Milan) | Crowds of people walking, sightseeing, and gathering in front of Duomo di Milano | Clear, iconic view of the gothic Milan Cathedral (Duomo di Milano) marble facade in the square under clear sky. | VISUALLY_OBSERVED<br>(HIGH) | — / — | — / — | ✓ / ✓ | None |
| 46 | `00:03:27.050` | `124230` | European City Square (Piazza del Duomo, Milan) | Large crowd of people and students walking and gathering across open piazza | Wide panoramic shot across Piazza del Duomo with equestrian monument of Vittorio Emanuele II and Duomo spires. | VISUALLY_OBSERVED<br>(HIGH) | — / — | — / — | ✓ / ✓ | Square: #3 |
| 47 | `00:03:31.550` | `126930` | Historic Covered Arcade (Galleria Vittorio Emanuele II, Milan) | People walking inside historic glass-vaulted shopping gallery | Upward view of ornate classical facades and iron-and-glass barrel-vaulted ceiling. | VISUALLY_OBSERVED<br>(HIGH) | — / — | — / — | — / ✓ | Square: #4 |
| 48 | `00:03:36.050` | `129630` | Indoor Roastery / Cafe (Starbucks Reserve Roastery Milano) | Students posing in front of large industrial copper/green coffee roasting machinery | Indoor commercial roastery with industrial brewing and roasting silos. | VISUALLY_OBSERVED<br>(HIGH) | — / — | — / — | — / — | Square: #7 |
| 49 | `00:03:40.550` | `132330` | Theater Lobby / Foyer | Audience and students waiting in theater lobby, viewing show posters on wall | Prominent promotional posters on wall: 'ROBERTO BOLLE and FRIENDS' featuring a leaping ballet dancer. | VISUALLY_OBSERVED<br>(HIGH) | — / — | — / ✓ | — / — | None |
| 50 | `00:03:45.050` | `135030` | Theater Stage & Auditorium | Stage performance setting in dark auditorium looking at illuminated proscenium stage | High contrast low-light view: auditorium in near-total darkness, bright white stage opening in lower-center. | VISUALLY_OBSERVED<br>(HIGH) | — / — | ✓ / ✓ | — / — | None |
| 51 | `00:03:49.550` | `137730` | Theater Stage & Auditorium | Performer dancing on illuminated stage viewed from dark auditorium | Performer silhouette/figure visible on bright stage floor, framed by dark proscenium and auditorium. | VISUALLY_OBSERVED<br>(HIGH) | — / — | ✓ / ✓ | — / — | None |
| 52 | `00:03:54.050` | `140430` | Theater Stage & Auditorium | Performer in costume dancing on illuminated stage under spotlight | Brightly illuminated stage floor with solitary dancer, surrounded by dark auditorium frame. | VISUALLY_OBSERVED<br>(HIGH) | — / — | ✓ / ✓ | — / — | None |
| 53 | `00:03:58.550` | `143130` | Theater Stage & Auditorium | Dancer in motion on brightly lit theater stage | Illuminated stage proscenium with dancer, dark auditorium surround. | VISUALLY_OBSERVED<br>(HIGH) | — / — | ✓ / ✓ | — / — | None |
| 54 | `00:04:03.050` | `145830` | Theater Stage & Auditorium | Performer dancing on illuminated stage | Performer figure on lit stage, dark auditorium framing. | VISUALLY_OBSERVED<br>(HIGH) | — / — | ✓ / ✓ | — / — | None |
| 55 | `00:04:07.550` | `148530` | Theater Stage & Auditorium | Performer in motion on lit stage | Lit stage proscenium opening with dancer, dark hall. | VISUALLY_OBSERVED<br>(HIGH) | — / — | ✓ / ✓ | — / — | None |
| 56 | `00:04:12.050` | `151230` | Theater Stage & Auditorium | Performer dancing under bright stage lighting on proscenium stage | Bright stage floor with dancer in center, dark auditorium foreground. | VISUALLY_OBSERVED<br>(HIGH) | — / — | ✓ / ✓ | — / — | None |
| 57 | `00:04:16.550` | `153930` | Theater Stage & Auditorium | Performer on illuminated stage | Bright stage opening with dancer figure, dark auditorium. | VISUALLY_OBSERVED<br>(HIGH) | — / — | ✓ / ✓ | — / — | None |
| 58 | `00:04:21.050` | `156630` | Theater Auditorium / Balcony Box View | Audience view of dark theater interior with wood partitions and balcony boxes | Angled view showing wood-paneled balcony boxes, acoustic screens, and seating in low ambient light. | VISUALLY_OBSERVED<br>(HIGH) | — / — | — / ✓ | — / — | None |
