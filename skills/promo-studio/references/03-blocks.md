# 3단계: 고정 블록 (스타일, 캐릭터, 제품)

목표: 컷마다 달라지면 안 되는 것을 영어 문단으로 못 박는다. 모든 키프레임 프롬프트 끝에 붙이고, 영상 프롬프트에는 짧게 줄여 붙인다. 돈이 들지 않는 단계다.

파일은 `03_키프레임/blocks/`에 둔다.

| 파일 | 내용 | 붙이는 곳 |
|---|---|---|
| `style.txt` | 영상미: 구도, 필름, 빛, 색, 배경 모티프, 금지 | 모든 키프레임 |
| `char_<이름>.txt` | 캐릭터나 인물의 생김새, 옷, 소품, 표정 규칙 | 그 캐릭터가 나오는 키프레임 |
| `product_<이름>.txt` | 제품 모양, 재질, 색, 부속, **잰 비율** | 제품이 나오는 키프레임 |
| `prop_<이름>.txt` | 이야기 소품(예: 고양이가 가지고 노는 털실 뭉치) | 그 소품이 나오는 키프레임 |

프롬프트는 "컷 지시 문단 + 필요한 블록들 + style.txt" 순서로 이어 붙인다. 블록을 고치면 그 블록이 들어간 키프레임을 모두 다시 확인한다.

## style.txt

2단계 "영상미를 숫자로"를 옮긴다. 예 (아트필름, 겨울 숲):
```
STYLE: one still frame from an art-house feature film, deadpan planimetric tableau.
Shot on 65mm film: fine organic grain, soft matte contrast, gently lifted blacks.
Frontal, axial, rigorously symmetrical composition with generous negative space.
Limited palette: snow white, birch grey, muted sage green, charcoal,
ONE knitted-red accent (the scarf), warm amber light only where described.
Neutral grey-ivory whites with no lavender or violet cast.
Light: soft winter morning daylight, cool grey-blue shadows.
Background motif: one lone pine tree in a snowy birch clearing, centred.
Photorealistic. NOT a glossy commercial, NOT HDR, NOT 3D render, NOT cartoon.
No text, no letters, no logo, no watermark, no people. Wide 16:9 full frame.
```
- 비율은 브리프 값 그대로 적는다(9:16이면 "Vertical 9:16 full frame").
- 첫 시안에서 색이 한쪽으로 쏠리면(보랏빛, 노란빛) 그 반대 문장을 여기에 더한다.

## char_<이름>.txt

```
CHARACTER: a real young cat, round and fluffy, soft grey tabby fur with a white chest,
amber eyes, pink nose, short whiskers.
True animal anatomy, always on four legs or sitting unless described; no hands, no human posture.
Always wears one chunky red knitted scarf wrapped snugly around its neck, ends hanging on the left.
Calm, dignified expression.
```
- 컷마다 바뀌면 안 되는 수를 적는다(다리 넷, 목도리 하나).
- 무리가 나오면 수를 정해 컷 지시에 매번 쓴다("exactly FIVE cats").
- 실제 인물 사진은 영상 모델 제한이 있다(Seedance는 실제 얼굴 불가, Omni는 알아볼 수 있는 인물 제한). 가상 인물을 이미지 모델로 만들어 기준으로 쓴다.

## product_<이름>.txt (가장 중요)

1. 실물 사진을 크게 열어 본다. 부속(손잡이, 끈, 단추, 라벨)의 개수, 위치, 재질, 색을 사진에서 확인하고 쓴다. **짐작으로 쓴 단어 하나를 모델이 그대로 따른다.** (시험에서 천 라벨을 "silver tag"라고 적자 라벨이 은색 판으로 바뀌었다.) 모르면 "exactly as in the product photo"로 사진을 가리킨다.
2. **비율을 잰다.** 사진에서 제품 폭을 100으로 두고 주요 부속의 위치를 퍼센트로 적는다. AI는 손잡이를 키우고 끈 간격을 넓히는 버릇이 있다. 숫자로 적으면 덜 틀리고, 나중에 검수 기준이 된다.
3. 실제 크기 한 줄(예: 가로 약 50cm). 없으면 모델이 제품을 키우거나 줄인다.
4. "Exactly one mug." 제품이 둘로 늘어나는 일을 막는다.

```
PRODUCT: the mug must match the product reference photo exactly: straight-sided ceramic mug;
matte sage-green glaze with small cream speckles; thin rolled rim;
one C-shaped handle on the right; unglazed sand-coloured foot ring. No text on it.
Real size: about 9 cm tall. Exactly one mug.
CRITICAL PROPORTIONS: across the mug's total width including the handle, the body occupies
0% to 76% and the handle 76% to 100%; the handle joins the body 18% below the rim
and 78% below the rim. Body about 1.05 times taller than wide.
Do not enlarge the handle or change the body shape.
```

사용자에게는 한국어 뜻을 짧게 보여 주고, 실물을 아는 사람으로서 틀린 곳이 없는지 확인받는다.

## 영상용 줄임 블록

영상 프롬프트는 짧아야 한다. 블록을 한두 문장으로 줄여 각 컷 끝에 붙인다.
```
The mug's shape, glaze and handle never change and never deform.
Cats are real animals with exactly four legs; the red scarf stays around every neck.
```
