"""사이트 글(site.json) 검사. 사용: python3.13 check_site.py cards/RUN/site.json → SITE_OK 또는 고칠 점 목록.
규칙은 hamajunsu-site 저장소의 scripts/post.js 와 같다(그쪽이 최종 검사). 한쪽을 고치면 다른 쪽도 고친다."""
import json, re, sys
from urllib.parse import urlparse
TOPIC = ['구매 가이드', '사용법', '관리', '유지비', '안전']
PRODUCT = ['냉장고', '세탁·건조', 'TV', '에어컨', '청소기', '공기청정기', '주방', '계절가전', 'IT']
ITEM = ['냉장고', '김치냉장고', '세탁기', '건조기', 'TV', '에어컨', '청소기', '식기세척기', '그 외']
IMG = ['air_purifier', 'aircon', 'dishwasher', 'dryer', 'fridge', 'generic', 'induction', 'kimchi_fridge', 'microwave', 'robot_vacuum',
       'stand_aircon', 'stick_vacuum', 'styler', 'tv', 'washer_drum', 'washer_top', 'water_purifier']
KIND = ['요금', '안전', '시험', '리콜', '보증', '출시']
BANNED = re.compile('하이마트|정왕|지원금|환급|보조금|바우처')


def check(p):
    e = []

    def s(v, k, m):
        if not isinstance(v, str) or not v.strip():
            return e.append(f'{k} 가 비었습니다')
        if len(v) > m: e.append(f'{k} 가 {m}자를 넘습니다(지금 {len(v)}자)')
        if re.search('[<>]', v): e.append(f'{k} 에 < > 는 쓸 수 없습니다')
        if BANNED.search(v): e.append(f'{k} 에 쓰지 않기로 한 말이 있습니다: {BANNED.search(v)[0]}')

    def ls(v, k, a, b, f):
        if not isinstance(v, list) or not a <= len(v) <= b:
            return e.append(f'{k} 는 {a}~{b}개여야 합니다')
        for i, x in enumerate(v): f(x, f'{k}[{i + 1}]')

    if not isinstance(p, dict): return ['내용이 없습니다']
    if not re.fullmatch('[a-z0-9]+(-[a-z0-9]+)*', str(p.get('slug') or '')) or len(p['slug']) > 60:
        e.append('slug 는 영문 소문자·숫자·하이픈으로 씁니다')
    ls(p.get('title'), 'title', 1, 2, lambda x, k: s(x, k, 24))
    for k, m in (('sub', 40), ('desc', 90), ('by', 50), ('ask', 60), ('keyword', 12), ('tags', 80)): s(p.get(k), k, m)
    for k, c in (('topic', TOPIC), ('product', PRODUCT), ('item', ITEM), ('img', IMG)):
        if p.get(k) not in c: e.append(f'{k} 는 {", ".join(c)} 중 하나여야 합니다')

    def block(b, k):
        if not isinstance(b, dict): return e.append(k + ' 형식이 틀립니다')
        s(b.get('nav'), k + '.nav', 14); s(b.get('h'), k + '.h', 40)
        if not any(b.get(x) for x in ('p', 'table', 'nums', 'checks')): e.append(k + ' 에 내용이 없습니다')
        if b.get('p'): ls(b['p'], k + '.p', 1, 4, lambda x, q: s(x, q, 260))
        if b.get('checks'): ls(b['checks'], k + '.checks', 2, 8, lambda x, q: s(x, q, 50))
        if b.get('note'): s(b['note'], k + '.note', 140)
        if b.get('nums'): ls(b['nums'], k + '.nums', 1, 3, lambda x, q: ls(x, q, 2, 2, lambda y, z: s(y, z, 24)))
        t = b.get('table')
        if t:
            rows = t.get('rows') if isinstance(t, dict) else None
            c = len(t['head']) if isinstance(t, dict) and t.get('head') else len(rows[0]) if rows and isinstance(rows[0], list) else 0
            if c not in (2, 3): return e.append(k + '.table 은 2~3칸이어야 합니다')
            for i, x in enumerate(t.get('head') or []):
                if i or x: s(x, k + '.table.head', 24)
            def row(r, q):
                if not isinstance(r, list) or len(r) != c: return e.append(q + ' 칸 수가 다릅니다')
                for x in r: s(x, q, 60)
            ls(rows, k + '.table.rows', 1, 8, row)
            if t.get('note'): s(t['note'], k + '.table.note', 140)
    ls(p.get('blocks'), 'blocks', 2, 7, block)

    def src(x, k):
        if not isinstance(x, list) or len(x) != 2: return e.append(k + ' 는 [이름, 주소] 입니다')
        s(x[0], k, 80); u = urlparse(str(x[1]))
        if u.scheme != 'https' or not u.netloc or '@' in u.netloc or re.search(r'[\s"<>]', str(x[1])): e.append(k + ' 주소는 https 여야 합니다')
    ls(p.get('src'), 'src', 1, 6, src)
    if p.get('issue'):
        i = p['issue']
        if i.get('kind') not in KIND: e.append('issue.kind 는 ' + ', '.join(KIND) + ' 중 하나입니다')
        s(i.get('title'), 'issue.title', 60); s(i.get('by'), 'issue.by', 30)
    return e


if __name__ == '__main__':
    try: errors = check(json.load(open(sys.argv[1], encoding='utf-8')))
    except (OSError, ValueError) as x: errors = [f'파일을 읽지 못했습니다: {x}']
    print('SITE_OK' if not errors else 'SITE_ERROR\n- ' + '\n- '.join(errors))
    sys.exit(bool(errors))
