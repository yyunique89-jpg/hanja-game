# 포켓몬 카드 목록 만들기 → cards.json
#   python tools/make_cards.py <pokemon-tcg-data 폴더>
#   (https://github.com/PokemonTCG/pokemon-tcg-data 를 내려받은 폴더)
# 게임에 나오는 포켓몬 번호만 골라 { 번호: [[카드 id, HP, 기술 위력, 등급, 꼬리표], ...] } 로 줄여서 저장한다.
# 카드 그림은 넣지 않는다(게임이 카드 id로 그림 주소를 만든다).
import json, re, sys, random
from pathlib import Path

root = Path(__file__).parent.parent
src = (root / 'src/template.html').read_text(encoding='utf-8')
pk = src[src.index('const PK={'):src.index('const PK_TYPE=')]
pids = sorted({int(n) for grp in re.findall(r'\[(\d+(?:,\d+)*)\]', pk) for n in grp.split(',')})

SUFFIX = ['VMAX', 'VSTAR', 'V-UNION', 'TAG TEAM', 'BREAK', 'MEGA', 'GX', 'EX', 'ex', 'V']

def tier(c):
    st, r = c.get('subtypes') or [], c.get('rarity') or ''
    if any(x in st for x in ('VMAX', 'VSTAR', 'V-UNION', 'MEGA', 'TAG TEAM')):
        return 4
    if any(x in st for x in ('V', 'ex', 'EX', 'GX', 'BREAK', 'Prime', 'LEGEND', 'Radiant', 'Star')) or re.search(r'Ultra|Double|Illustration|Shiny|Amazing|Radiant|ACE|LV\.X|Rainbow|Secret|Hyper', r):
        return 3
    return 2 if 'Rare' in r else 1

out = {p: [] for p in pids}
for f in sorted(Path(sys.argv[1], 'cards', 'en').glob('*.json')):
    for c in json.loads(f.read_text(encoding='utf-8')):
        if c.get('supertype') != 'Pokémon':
            continue
        cid = c['id']
        i = cid.rfind('-')
        if (c.get('images') or {}).get('small') != f'https://images.pokemontcg.io/{cid[:i]}/{cid[i+1:]}.png':
            continue
        nums = c.get('nationalPokedexNumbers') or []
        if len(nums) != 1 or nums[0] not in out:
            continue
        hp = int(re.sub(r'\D', '', c.get('hp') or '') or 60)
        dmg = max([int(re.sub(r'\D', '', a.get('damage') or '') or 0) for a in c.get('attacks') or []] or [0])
        sx = next((s for s in SUFFIX if s in (c.get('subtypes') or [])), '')
        out[nums[0]].append([cid, hp, dmg, tier(c), sx])

# 포켓몬마다 너무 많으면 등급 높은 카드는 모두 두고 나머지는 고르게 줄인다
rnd = random.Random(7)
for p, L in out.items():
    hi = [c for c in L if c[3] >= 3]
    lo = [c for c in L if c[3] < 3]
    if len(hi) > 30:
        hi = rnd.sample(hi, 30)
    if len(lo) > 24:
        lo = rnd.sample(lo, 24)
    out[p] = sorted(hi + lo)
out = {str(p): L for p, L in out.items() if L}
(root / 'cards.json').write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
n = sum(len(L) for L in out.values())
print('cards.json', len(out), '/', len(pids), 'pokemon ·', n, 'cards ·', (root / 'cards.json').stat().st_size // 1024, 'KB')
print('no cards:', [p for p in pids if str(p) not in out])
