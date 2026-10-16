# Промпты в стиле «The Present»

Промпты на английском: генераторы изображений и видео (Midjourney, Flux,
Kling, Runway, Veo, Sora и т.п.) понимают его лучше всего. Порядок работы:

1. **MASTER STYLE PROMPT** (блок A) вставляется в начало *каждого* промпта
   или в системный промпт/стиль-референс генератора.
2. **CHARACTER SHEETS** (блок B) — заполни один раз на героя и вставляй
   дословно в каждый кадр, где он есть (так персонаж остаётся консистентным).
3. **SHOT PROMPT** (блок C) — шаблон под каждый кадр.
4. **NEGATIVE PROMPT** (блок D) — всегда.
5. Для LLM-сценариста — блок E (генерирует историю и раскадровку в стиле).

---

## A. MASTER STYLE PROMPT (огромный, вставлять целиком)

```text
STYLE: Intimate, emotional European festival-quality 3D animated short film, in the tradition of German and French animation-school graduation films (Filmakademie Baden-Württemberg, Gobelins). Stylized CG with the polish of a feature animation studio but quieter, softer and more cinematic. Not photorealistic, not cel-shaded, no outlines.

RENDERING: Soft physically based rendering; gentle subsurface scattering on skin; matte, soft-fold fabrics; plush, softly groomed stylized fur (clumped, toy-like, not realistic strands); large soft light sources; soft contact shadows and ambient occlusion in corners and under objects; shallow depth of field with creamy bokeh from small light sources; subtle film grain; gentle vignette; slight bloom on bright areas; clean, uncluttered silhouettes.

CHARACTER DESIGN LANGUAGE: Stylized proportions — large heads (about 1/4 of body height for children, even larger for animals), compact bodies, simplified hands. Big expressive oval eyes with large irises, multiple soft catchlights and heavy, highly expressive eyelids; thick, very mobile eyebrows that carry the acting; soft rounded noses; hair modeled as chunky, messy, sculpted clumps. Animals are ultra-cute: oversized head, huge glossy eyes, floppy ears, chubby short body, oversized paws. Physical differences or disabilities are shown honestly but gently, with rounded, non-graphic shapes. Adults are rarely fully shown — mostly hands, legs, silhouettes or off-screen voices; this is a child's-eye world. Plain everyday clothing with soft folds, no logos or text.

SETTING: A single lived-in domestic interior (living room or bedroom) in near-darkness. Curtains drawn shut on a bright sunny day. A soft couch or armchair, rug, low table, a glowing TV or game screen, a game controller, toys and cozy clutter on the floor, a blanket, framed family photos. Readable, moderately messy, warm and real, slightly melancholic.

LIGHTING (the core of the style): Low-key interior lighting. Key light is the cold, flickering blue-cyan glow of a screen lighting the character's face from the front and below. Very faint warm diffuse fill bleeding through the fabric of the closed curtains. Thin warm amber blades of sunlight leaking through gaps in the curtains, with floating dust particles visible in the beams. Deep but not pure black shadows (blue-grey). Over the course of the story the balance shifts from cold screen light to warm golden light. Final scene: a door opens onto a sun-drenched backyard — bright warm backlight, rim light and soft glowing halos around silhouettes, saturated greens and golden sunlight flooding in.

COLOR PALETTE: Desaturated, muted interior palette of blue-greys (#1E2230 shadows), soft warm browns and greys (#4A4A52, #5C534A), cold screen blue (#7FB4E0) versus warm amber sunlight (#F2B66B), warm skin tones (#E9B996), light warm fur (#D9B48A, #F1E2CC). Exactly ONE strongly saturated accent color in the frame — a small red toy or ball (#D63A2F) — which draws the eye. Saturation increases toward the ending; the final exterior is the most colorful image of the film (#9CCB6A greens, #FFE7B0 sunlight).

CAMERA: Calm, observational, mostly locked-off shots or very slow dolly-ins on faces at emotional moments. Low camera height at the eye level of a child or small animal. Cinematic 2.39:1 or 16:9 framing, thoughtful composition with negative space. Wide establishing shot of the room, medium shots, and many close-up reaction shots of faces; insert shots of key objects (a cardboard box, a paw, a toy, a controller, a pause button). 35–50mm for room shots, 85mm with shallow depth of field for close-ups. No shaky cam, no fast whip pans.

ACTING AND ANIMATION: Subtle, precise facial acting: small eye darts, eye rolls, pursed lips, slow exhales, a reluctant hidden smile. The human protagonist stays almost motionless physically — only head, hands and face move. The animal companion is the opposite: bouncy, clumsy, tireless, falling and getting back up, tilting its head, wagging its whole body, strong squash and stretch with follow-through on ears and tail. Comic timing: action → beat of silence → reaction close-up.

MOOD: Quiet, tender, melancholic at first, gently comedic in the middle, deeply warm and uplifting at the end. Wordless storytelling: emotions told through faces, posture, light and sound, not dialogue.
```

### A-short (компактная версия для генераторов с лимитом символов)

```text
Stylized 3D animated short film still, European animation-school festival quality, soft PBR rendering with subsurface skin and plush stylized fur, big expressive eyes and mobile eyebrows, large-headed cute proportions; dim lived-in living room, curtains closed on a sunny day, cold blue screen glow on the face, warm amber light blades and dust through curtain gaps, muted blue-grey and warm brown palette with a single saturated red accent, low eye-level camera, shallow depth of field, subtle film grain, quiet tender melancholic mood, cinematic 16:9
```

---

## B. CHARACTER SHEET — шаблоны

Заполни квадратные скобки один раз и потом вставляй **дословно**.

### B1. Герой (ребёнок/подросток/взрослый)

```text
CHARACTER [NAME]: a [age]-year-old [boy/girl], stylized 3D animation design, large head about 1/4 of body height, big oval [eye color] eyes with heavy expressive eyelids, thick mobile [color] eyebrows, soft rounded nose, [skin tone] skin with subtle subsurface scattering, chunky messy sculpted [hair color] hair clumps, wearing a plain [color] [t-shirt/hoodie] and [color] [pants/shorts], no logos. Default expression: sullen, withdrawn, bored, slightly frowning. Hidden trait (never fully visible until the final reveal): [the secret "wound", e.g. uses crutches / wears a hearing aid / has a scarred hand], kept out of frame or under a blanket.
```

Character turnaround для генерации референса:

```text
[MASTER STYLE A-short] + character turnaround sheet of [CHARACTER block], front, three-quarter, side and back views, plus 6 facial expressions (bored, annoyed, surprised, disgusted, curious, gentle smile), neutral grey background, soft studio lighting
```

### B2. Компаньон (животное/существо)

```text
COMPANION [NAME]: an ultra-cute [puppy/kitten/bird/creature], stylized 3D design, oversized round head, huge glossy dark eyes with several catchlights, [floppy ears / whiskers], chubby short body, oversized soft paws, plush clumped [warm light color] fur. Special trait: [its visible "wound", which mirrors the hero's hidden one], shown honestly but gently with rounded non-graphic shapes. Personality: relentlessly joyful, clumsy, curious, never gives up. Signature prop: a small saturated red [ball/toy].
```

---

## C. SHOT PROMPT — шаблон кадра

```text
[MASTER STYLE PROMPT]

SHOT [#] — [shot type: wide establishing / medium / close-up reaction / insert / POV low angle], [lens: 35mm / 50mm / 85mm], camera [locked-off / slow dolly-in / slow push to face], camera height [child eye level / floor level].
CHARACTERS: [paste CHARACTER and COMPANION blocks].
ACTION: [one clear action, e.g. "the puppy chases the red ball, trips over its own paws and rolls onto its back"].
EMOTION: [hero's inner state shown through eyes/brows, e.g. "the boy pretends not to look, but his eyes flick toward the puppy, a tiny suppressed smile"].
LIGHT PHASE: [1 cold screen-dominant / 2 mixed / 3 warm / 4 bright exterior finale].
DURATION: [3–6 s], [fps 24].
SOUND (for video models with audio): [video-game bleeps, puppy whimper, soft thud, no music / soft piano enters].
```

### Готовая раскадровка-пример (оригинальная история «Перчатки»)

Короткий синопсис: пожилая художница с больными, дрожащими руками сидит в
тёмной мастерской перед телевизором. Внучка приносит котёнка, который плохо
владеет передними лапками. Женщина раздражается, но котёнок без конца пробует
поймать красную шерстяную нитку. В финале женщина снимает перчатки,
открывает шторы и впервые за годы берёт кисть.

| # | Тип кадра | Действие | Свет |
|---|-----------|----------|------|
| 1 | Wide, locked-off | Тёмная мастерская, мольберт под тканью, женщина в кресле у ТВ, руки в перчатках на пледе | 1 |
| 2 | Insert | Пыль в луче света из щели в шторах падает на зачехлённый мольберт | 1 |
| 3 | CU реакция | Холодный свет ТВ на лице, пустой взгляд | 1 |
| 4 | Medium, low | Детские ножки, корзинка с крышкой ставится на пол (взрослый не виден) | 1 |
| 5 | CU | Из корзинки высовывается котёнок, огромные глаза | 1→2 |
| 6 | CU реакция | Женщина невольно улыбается… | 2 |
| 7 | Insert | …котёнок пытается шагнуть, лапки подламываются | 2 |
| 8 | CU реакция | Улыбка гаснет, она отворачивается к экрану | 1 |
| 9–14 | Комедийный блок | Котёнок ловит красную нитку: промахи, кувырки, запутывается | 2 |
| 15 | Slow dolly-in | Женщина впервые смотрит не на экран, а на котёнка | 2→3 |
| 16 | Insert | Она выключает ТВ, экран гаснет | 3 |
| 17 | Insert | Медленно снимает перчатку, видны дрожащие пальцы (раскрытие) | 3 |
| 18 | Wide | Отдёргивает штору, солнце заливает мастерскую | 4 |
| 19 | Wide, длинный | Она у мольберта с кистью, котёнок играет с ниткой у ног | 4 |

---

## D. NEGATIVE PROMPT

```text
photorealistic, live action, real photo, anime, manga, cel shading, black outlines, 2D flat vector, cartoon network style, chibi, plastic toy look, glossy CGI, oversaturated colors everywhere, neon, harsh lighting, hard shadows, pure black shadows, high contrast HDR, horror, gore, graphic injury, blood, creepy, uncanny valley, realistic fur strands, overdetailed textures, text, subtitles, watermark, logo, brand names, readable screen UI, extra limbs, extra fingers, deformed hands, distorted face, fast motion blur, shaky camera, fisheye, Dutch angle, cluttered composition, crowd, existing copyrighted characters
```

---

## E. ПРОМПТ ДЛЯ LLM-СЦЕНАРИСТА (генерирует новые истории в этом стиле)

```text
You are a story artist and director of wordless, emotional 3D animated short films in the style of European animation-school festival shorts (quiet, intimate, single location, light-driven storytelling, a hidden twist revealed at the very end).

Write an ORIGINAL short film (do not reuse plots or characters from existing films) of [2–4] minutes using this structure:
1. Prison world (0–10%): the hero is isolated in a dark single location, absorbed in a screen or a habit; the outside world is bright and ignored.
2. Intrusion (10–18%): an adult (barely shown) brings a companion creature.
3. Flash of joy (18–28%): the hero briefly smiles.
4. Rejection (28–35%): the hero notices the companion's visible "wound" and pushes it away.
5. Persistence (35–70%): gentle physical comedy — the companion keeps trying, failing and getting up, joyful despite the wound.
6. Crack (70–85%): the hero stops and watches; the face softens; no words.
7. Twist + exit (85–100%): the final shots reveal that the hero has the SAME kind of wound, hidden in plain sight all film; the hero and companion go out into the light.

Rules: at most 3 short spoken lines in the whole film; emotions told through faces, posture, light and sound; light shifts from cold screen-blue to warm gold; one saturated accent prop; clues to the twist are visible but unnoticed (e.g. the hero never stands up). The wound must be handled with dignity, never as a joke.

Output:
- Title and one-sentence logline
- Hero and companion descriptions in the CHARACTER SHEET format
- A shot list table: shot #, duration (s), shot type and lens, camera move, action, hero emotion, light phase (1–4), sound
- A list of planted clues for the twist
- The final 20 seconds described in detail
```

---

## F. Советы по производству с ИИ-генераторами

- **Сначала стиль-кадры, потом видео.** Сгенерируй 3–4 «ключевых кадра»
  (кадры 1, 6, 15, 19 из раскадровки) и используй их как image-to-video
  референсы, чтобы стиль не плыл.
- **Консистентность персонажа:** character turnaround → используй его как
  референс (character reference / IP-adapter / элементы) в каждом кадре.
- **Короткие кадры:** просить у видеомодели 3–6 с на один кадр и одно
  действие. Сложные действия ломаются.
- **Свет как переменная:** меняй только `LIGHT PHASE`, остальной текст держи
  неизменным — так визуальная дуга будет плавной.
- **Звук делай отдельно:** игровые бипы, скулёж, шаги, тишина, фортепиано в
  финале. Звук здесь — половина эмоции.
- **Формат:** для YouTube 16:9; для Shorts/Reels 9:16 — та же грамматика,
  но крупнее планы и героя ставим в верхние 2/3 кадра (снизу субтитры/UI).
