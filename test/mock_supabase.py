"""Mock mínimo do Supabase (auth + REST) para testar o app no Playwright sem internet."""
import json, uuid, re
from urllib.parse import urlparse, parse_qs, unquote

DIRETORIA = {'francoboaventura@icloud.com': 'Franco'}
CONVITES = []
CODIGO = 'CONDORES-39585C'
USERS = {'francoboaventura@icloud.com': '123456'}
SESSAO = {'email': 'francoboaventura@icloud.com'}

nomes = [("Wilson",11,9),("Rodrigo",25,2),("Ivan",4,1),("Lucas",19,9),("Henrique",12,12),("Edson",26,9),("Guilherme",17,2),
         ("Alisson",1,12),("Franco",15,2),("Rafael",12,1),("Guga",2,5),("Jura",21,2),("Maurício",13,10),("Carlos",10,10),
         ("Cassio",11,11),("Anderson",23,7),("Kauan",8,9),("Pico",17,12),("Dudu",9,5),("Simões",None,None)]
CAMISA = {"Wilson":(17,"G"),"Rodrigo":(3,"M"),"Ivan":(1,"G"),"Lucas":(99,"G"),"Edson":(18,"M"),"Guilherme":(19,"G"),
          "Franco":(1,"M"),"Rafael":(86,"G"),"Jura":(11,"G"),"Maurício":(2,"M"),"Carlos":(12,"M"),"Cassio":(13,"M"),
          "Anderson":(14,"G"),"Kauan":(30,"M"),"Pico":(15,"M"),"Dudu":(5,"G"),"Simões":(6,"M")}
DB = {
    'cond_atletas': [dict(id=str(uuid.uuid4()), nome=n, posicao={'Pico':'GOL','Cassio':'GOL','Ivan':'ZAG','Edson':'ZAG','Carlos':'ZAG','Jura':'ZAG','Rafael':'ZAG','Wilson':'ATA','Lucas':'ATA','Alisson':'ATA','Guga':'ATA','Anderson':'ATA'}.get(n,'MEI'), aniv_dia=d, aniv_mes=m,
                          whatsapp=None, foto_url=None, dm=False, afastado=False, ativo=True, numero=CAMISA.get(n,(None,None))[0], tamanho=CAMISA.get(n,(None,None))[1]) for n,d,m in nomes],
    'cond_rodadas': [dict(id='r-antiga', data='2026-09-14', status='aberta', gols_preto=None, gols_bege=None, vencedor=None, vice=None, times_qtd=2, origem='planilha', confirmacoes_abertas=False, escalacao_liberada=False)], 'cond_confirmacoes': [], 'cond_escalacoes': [], 'cond_usuarios': [dict(email=e, nome=n, papel='diretor', atleta_id=None) for e,n in DIRETORIA.items()], 'cond_convites': CONVITES,
    'cond_temporadas': [], 'cond_temporada_ranking': [],
    'cond_votos_atleta_mais_condores': [],
    'cond_eventos': [], 'cond_evento_presencas': [],
}
# acesso dos atletas por nome + senha padrão (contas "por trás")
SENHA_PADRAO = 'senha-teste-123'
EMAIL_ATLETA = lambda i: f'atleta-{i}@atletas.condores.app'
for _a in DB['cond_atletas']:
    USERS[EMAIL_ATLETA(_a['id'])] = SENHA_PADRAO
    DB['cond_usuarios'].append(dict(email=EMAIL_ATLETA(_a['id']), nome=_a['nome'], papel='atleta', atleta_id=_a['id'], trocar_senha=True))
FOTOS = []
def eu_usuario(): return next((u for u in DB['cond_usuarios'] if u['email'] == SESSAO['email']), None)
def meu_atleta(): u = eu_usuario(); return u and u.get('atleta_id')
def sou_diretoria(): u = eu_usuario(); return bool(u and u.get('papel') == 'diretor' and not u.get('trocar_senha'))
def rodada(i): return next((r for r in DB['cond_rodadas'] if r['id'] == i), {})
# mesmas regras do banco (dados/permissoes-e-churrasco.sql)
def conf_aberta(i): r = rodada(i); return bool(r.get('confirmacoes_abertas')) and r.get('status') != 'encerrada'
def esc_visivel(i): r = rodada(i); return bool(r.get('escalacao_liberada')) or r.get('status') == 'encerrada'
def evento_aberto(i): return bool(next((e for e in DB['cond_eventos'] if e['id'] == i), {}).get('aberta'))
def pode_escrever(tabela, linha):
    if sou_diretoria(): return True
    if tabela == 'cond_confirmacoes': return linha.get('atleta_id') == meu_atleta() and conf_aberta(linha.get('rodada_id'))
    if tabela == 'cond_evento_presencas': return linha.get('atleta_id') == meu_atleta() and evento_aberto(linha.get('evento_id'))
    if tabela in ('cond_eventos', 'cond_rodadas', 'cond_escalacoes'): return False
    return True

def venc(r):
    if r.get('times_qtd', 2) == 2 and r.get('gols_preto') is not None and r.get('gols_bege') is not None:
        return 'E' if r['gols_preto'] == r['gols_bege'] else ('P' if r['gols_preto'] > r['gols_bege'] else 'B')
    return r.get('vencedor')
def pontos_de(r, t):
    if r.get('times_qtd', 2) == 3:
        return 3 if t == r.get('vencedor') else (1 if t == r.get('vice') else 0)
    v = venc(r); return 1 if v == 'E' else (3 if v == t else 0)
def resultado(r, t):
    if r.get('times_qtd', 2) == 3:
        return '1' if t == r.get('vencedor') else ('2' if t == r.get('vice') else '3')
    v = venc(r); return 'E' if v == 'E' else ('V' if v == t else 'D')

def view_ranking():
    enc = [r for r in DB['cond_rodadas'] if r['status'] == 'encerrada']
    out = []
    for a in DB['cond_atletas']:
        js = [(e, next(r for r in enc if r['id'] == e['rodada_id'])) for e in DB['cond_escalacoes'] if e['atleta_id'] == a['id'] and any(r['id']==e['rodada_id'] for r in enc)]
        pts = sum(pontos_de(r, e['time']) for e, r in js)
        out.append(dict(atleta_id=a['id'], nome=a['nome'], posicao=a['posicao'], dm=a['dm'], ativo=a['ativo'], jogos=len(js), pontos=pts,
                        frequencia=(len(js)/len(enc)) if enc else 0, media=(pts/len(js)) if js else 0))
    return out

def ano_de(d): return int(str(d)[:4])

def view_ranking_ano():
    enc = [r for r in DB['cond_rodadas'] if r['status'] == 'encerrada']
    anos = sorted({ano_de(r['data']) for r in enc})
    out = []
    for ano in anos:
        rod = [r for r in enc if ano_de(r['data']) == ano]
        ids = {r['id'] for r in rod}
        for a in DB['cond_atletas']:
            js = [(e, next(r for r in rod if r['id'] == e['rodada_id']))
                  for e in DB['cond_escalacoes'] if e['atleta_id'] == a['id'] and e['rodada_id'] in ids]
            if not js: continue
            pts = sum(pontos_de(r, e['time']) for e, r in js)
            out.append(dict(ano=ano, atleta_id=a['id'], nome=a['nome'], posicao=a['posicao'], dm=a['dm'],
                            afastado=a['afastado'], ativo=a['ativo'], jogos=len(js), pontos=pts,
                            frequencia=len(js)/len(rod), media=pts/len(js)))
    return out

def view_historico():
    enc = {r['id']: r for r in DB['cond_rodadas'] if r['status'] == 'encerrada'}
    return [dict(atleta_id=e['atleta_id'], rodada_id=e['rodada_id'], data=enc[e['rodada_id']]['data'], time=e['time'], goleiro=e['goleiro'],
                 gols_preto=enc[e['rodada_id']]['gols_preto'], gols_bege=enc[e['rodada_id']]['gols_bege'],
                 vencedor=enc[e['rodada_id']].get('vencedor'), vice=enc[e['rodada_id']].get('vice'), times_qtd=enc[e['rodada_id']].get('times_qtd', 2),
                 pontos=pontos_de(enc[e['rodada_id']], e['time']), resultado=resultado(enc[e['rodada_id']], e['time']))
            for e in DB['cond_escalacoes'] if e['atleta_id'] and e['rodada_id'] in enc]

def filtrar(rows, qs):
    for k, vals in qs.items():
        if k in ('select', 'order', 'limit', 'on_conflict', 'columns'): continue
        for v in vals:
            op, _, val = v.partition('.')
            if op == 'eq': rows = [r for r in rows if str(r.get(k)).lower() == val.lower()]
            elif op == 'gt': rows = [r for r in rows if (r.get(k) or 0) > float(val)]
            elif op == 'lt': rows = [r for r in rows if str(r.get(k)) < val]
            elif op == 'gte': rows = [r for r in rows if str(r.get(k)) >= val]
            elif op == 'lte': rows = [r for r in rows if str(r.get(k)) <= val]
            elif op == 'in': rows = [r for r in rows if str(r.get(k)) in val.strip('()').split(',')]
    if 'order' in qs:
        for o in reversed(qs['order'][0].split(',')):
            col, _, d = o.partition('.')
            rows = sorted(rows, key=lambda r: (r.get(col) is None, r.get(col)), reverse=(d == 'desc'))
    return rows

def embed(rows, select):
    # suporta "*, cond_escalacoes(*, cond_atletas(nome, posicao))"
    m = re.search(r'cond_escalacoes\((.*)\)', select)
    if not m: return rows
    out = []
    for r in rows:
        r = dict(r)
        escs = [dict(e) for e in DB['cond_escalacoes'] if e['rodada_id'] == r['id'] and (sou_diretoria() or esc_visivel(r['id']))]
        if 'cond_atletas' in m.group(1):
            for e in escs:
                a = next((a for a in DB['cond_atletas'] if a['id'] == e['atleta_id']), None)
                e['cond_atletas'] = {'nome': a['nome'], 'posicao': a['posicao']} if a else None
        r['cond_escalacoes'] = escs
        out.append(r)
    return out

async def handle(route, request):
    u = urlparse(request.url); qs = parse_qs(unquote(u.query)); path = u.path; method = request.method
    if '/storage/v1/object/' in u.path and request.method in ('POST', 'PUT'):
        body = None   # upload de foto (binário)
    else:
        body = json.loads(request.post_data) if request.post_data else None
    hdr = {'content-type': 'application/json', 'access-control-allow-origin': '*'}
    async def send(data, status=200): await route.fulfill(status=status, headers=hdr, body=json.dumps(data))

    if method == 'OPTIONS':
        return await route.fulfill(status=204, headers={'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'access-control-allow-methods': '*'})
    if path.startswith('/auth/v1/token'):
        if USERS.get(body['email']) == body['password']:
            SESSAO['email'] = body['email']
            return await send(dict(access_token='tok', token_type='bearer', expires_in=3600, expires_at=9999999999, refresh_token='ref', user=dict(id='u1', email=body['email'], aud='authenticated', role='authenticated')))
        return await send(dict(error='invalid_grant', error_description='Invalid login credentials', msg='Invalid login credentials'), 400)
    if path.startswith('/auth/v1/user') and method == 'PUT':
        if body.get('password') == USERS.get(SESSAO['email']):
            return await send(dict(code='same_password', msg='New password should be different from the old password.'), 422)
        USERS[SESSAO['email']] = body['password']
        return await send(dict(id='u1', email=SESSAO['email'], aud='authenticated', role='authenticated'))
    if path.startswith('/auth/v1/user'):
        return await send(dict(id='u1', email=SESSAO['email'], aud='authenticated', role='authenticated'))
    if path.startswith('/auth/v1/signup'):
        USERS[body['email']] = body['password']; SESSAO['email'] = body['email']
        return await send(dict(access_token='tok', token_type='bearer', expires_in=3600, expires_at=9999999999, refresh_token='ref', user=dict(id='u2', email=body['email'], aud='authenticated', role='authenticated')))
    if path.startswith('/auth/v1/logout'):
        return await send({}, 204)
    if path.startswith('/rest/v1/rpc/cond_encerrar_ano'):
        ano = body['p_ano']
        rod = [r for r in DB['cond_rodadas'] if r['status'] == 'encerrada' and ano_de(r['data']) == ano]
        if not rod: return await send({'message': f'Não há rodadas encerradas em {ano}.'}, 400)
        linhas = sorted([x for x in view_ranking_ano() if x['ano'] == ano],
                        key=lambda x: (-x['pontos'], -x['jogos'], x['nome']))
        DB['cond_temporada_ranking'] = [t for t in DB['cond_temporada_ranking'] if t['ano'] != ano]
        for i, x in enumerate(linhas, 1):
            DB['cond_temporada_ranking'].append(dict(ano=ano, posicao_no=i, atleta_id=x['atleta_id'], nome=x['nome'],
                numero=None, posicao=x['posicao'], jogos=x['jogos'], pontos=x['pontos'],
                frequencia=x['frequencia'], media=x['media'], dm=False, ativo=True))
        c = linhas[0]
        DB['cond_temporadas'] = [t for t in DB['cond_temporadas'] if t['ano'] != ano] + [dict(
            ano=ano, encerrada_em='agora', total_rodadas=len(rod), campeao_id=c['atleta_id'],
            campeao_nome=c['nome'], campeao_pontos=c['pontos'], campeao_jogos=c['jogos'])]
        return await send(dict(ano=ano, campeao=c['nome'], pontos=c['pontos'], rodadas=len(rod)))
    if path.startswith('/rest/v1/rpc/cond_reabrir_ano'):
        ano = body['p_ano']
        DB['cond_temporadas'] = [t for t in DB['cond_temporadas'] if t['ano'] != ano]
        DB['cond_temporada_ranking'] = [t for t in DB['cond_temporada_ranking'] if t['ano'] != ano]
        return await send(None)
    if path.startswith('/rest/v1/rpc/cond_ver_convite'):
        c = next((c for c in CONVITES if c['token'] == body['p_token']), None)
        if not c: return await send(None)
        a = next(a for a in DB['cond_atletas'] if a['id'] == c['atleta_id'])
        return await send(dict(nome=a['nome'], papel=c['papel'], usado=c.get('usado_em') is not None))
    if path.startswith('/rest/v1/rpc/cond_usar_convite'):
        c = next((c for c in CONVITES if c['token'] == body['p_token']), None)
        if not c: return await send(dict(message='Convite inválido.'), 400)
        a = next(a for a in DB['cond_atletas'] if a['id'] == c['atleta_id'])
        DB['cond_usuarios'] = [u for u in DB['cond_usuarios'] if u['email'] != SESSAO['email']] + [dict(email=SESSAO['email'], nome=a['nome'], papel=c['papel'], atleta_id=a['id'])]
        c['usado_em'] = 'agora'
        return await send(dict(nome=a['nome'], papel=c['papel']))

    # ---- votação Atleta Mais Condores ----
    VOTOS = DB['cond_votos_atleta_mais_condores']
    if path.startswith('/rest/v1/rpc/cond_login_atletas'):
        return await send([dict(id=a['id'], nome=a['nome'], numero=a['numero'], email=EMAIL_ATLETA(a['id']))
                           for a in sorted(DB['cond_atletas'], key=lambda a: a['nome']) if a['ativo']])
    if path.startswith('/rest/v1/rpc/cond_senha_trocada'):
        if USERS.get(SESSAO['email']) == SENHA_PADRAO: return await send(dict(message='A senha nova precisa ser diferente da senha padrão.'), 400)
        eu_usuario()['trocar_senha'] = False; return await send(None)
    if path.startswith('/rest/v1/rpc/cond_completar_cadastro'):
        if eu_usuario().get('trocar_senha'): return await send(dict(message='Crie sua senha nova primeiro.'), 400)
        a = next(a for a in DB['cond_atletas'] if a['id'] == meu_atleta())
        a.update(whatsapp=body['p_whatsapp'], aniv_dia=body['p_aniv_dia'], aniv_mes=body['p_aniv_mes'], cadastro_ok_em='agora')
        if body.get('p_foto_url'): a['foto_url'] = body['p_foto_url']
        return await send(None)
    if path.startswith('/rest/v1/rpc/cond_resetar_senha_atleta'):
        USERS[EMAIL_ATLETA(body['p_atleta'])] = SENHA_PADRAO
        next(u for u in DB['cond_usuarios'] if u['email'] == EMAIL_ATLETA(body['p_atleta']))['trocar_senha'] = True
        return await send(None)
    if path.startswith('/rest/v1/rpc/cond_papeis'):
        if not sou_diretoria(): return await send(dict(message='Só a diretoria pode ver isso.'), 400)
        return await send([dict(atleta_id=u['atleta_id'], papel=u['papel']) for u in DB['cond_usuarios'] if u.get('atleta_id') and u['email'] == EMAIL_ATLETA(u['atleta_id'])])
    if path.startswith('/rest/v1/rpc/cond_definir_papel'):
        if not sou_diretoria(): return await send(dict(message='Só a diretoria pode fazer isso.'), 400)
        if body['p_papel'] == 'atleta' and body['p_atleta'] == meu_atleta(): return await send(dict(message='Você não pode tirar a si mesmo da diretoria.'), 400)
        u = next((u for u in DB['cond_usuarios'] if u['email'] == EMAIL_ATLETA(body['p_atleta'])), None)
        if not u: return await send(dict(message='Esse atleta ainda não tem acesso ao app.'), 400)
        u['papel'] = body['p_papel']; return await send(None)
    if path.startswith('/rest/v1/rpc/cond_senha_padrao'):
        return await send(SENHA_PADRAO)
    if path.startswith('/storage/v1/object/public/'):
        import base64
        png = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==')
        return await route.fulfill(status=200, headers={'content-type': 'image/png', 'access-control-allow-origin': '*'}, body=png)
    if path.startswith('/storage/v1/object/cond-fotos/'):
        FOTOS.append(path); return await send(dict(Key=path.split('/storage/v1/object/')[1]))
    if path.startswith('/rest/v1/rpc/cond_votacao_resultado'):
        ativos = [a for a in DB['cond_atletas'] if a['ativo']]
        cont = {}
        for v in VOTOS: cont[v['votado_id']] = cont.get(v['votado_id'], 0) + 1
        nome = {a['id']: a for a in DB['cond_atletas']}
        rk = sorted([dict(atleta_id=k, nome=nome[k]['nome'], numero=nome[k]['numero'], votos=n) for k, n in cont.items()], key=lambda x: (-x['votos'], x['nome']))
        return await send(dict(total_votos=len(VOTOS), total_atletas=len(ativos), votos_por_atleta=3, faltam_votar=len([a for a in ativos if sum(1 for v in VOTOS if v['eleitor_id'] == a['id']) < 3]), ranking=rk))
    if path.startswith('/rest/v1/rpc/cond_meus_votos'):
        return await send(sorted([dict(votado_id=v['votado_id'], ordem=v.get('ordem', 1)) for v in VOTOS if v['eleitor_id'] == meu_atleta()], key=lambda v: v['ordem']))
    if path.startswith('/rest/v1/cond_votos_atleta_mais_condores') and method == 'POST':
        novos = [dict(it, ordem=it.get('ordem', 1)) for it in (body if isinstance(body, list) else [body])]
        for it in novos:
            if it['eleitor_id'] != meu_atleta() or it['eleitor_id'] == it['votado_id']:
                return await send(dict(code='42501', message='new row violates row-level security policy'), 403)
            if not 1 <= it['ordem'] <= 3: return await send(dict(code='23514', message='cond_votos_amc_ordem_valida'), 400)
        todos = [v for v in VOTOS if v['eleitor_id'] == novos[0]['eleitor_id']] + novos   # tudo ou nada
        if len({v.get('ordem', 1) for v in todos}) < len(todos) or len({v['votado_id'] for v in todos}) < len(todos):
            return await send(dict(code='23505', message='duplicate key value violates unique constraint "cond_votos_amc_vaga_unica"'), 409)
        for it in novos: VOTOS.append(dict(id=str(uuid.uuid4()), **it))
        return await send(None, 201)

    tabela = path.split('/rest/v1/')[1]
    if tabela == 'cond_ranking': return await send(filtrar(view_ranking(), qs))
    if tabela == 'cond_ranking_ano': return await send(filtrar(view_ranking_ano(), qs))
    if tabela == 'cond_historico': return await send(filtrar(view_historico(), qs))
    rows = DB[tabela]
    if method == 'GET':
        res = filtrar(rows, qs)
        if tabela == 'cond_escalacoes' and not sou_diretoria(): res = [e for e in res if esc_visivel(e['rodada_id'])]
        res = embed(res, qs.get('select', ['*'])[0])
        if 'object' in request.headers.get('accept', ''): return await send(res[0] if res else None)
        return await send(res)
    prefer = request.headers.get('prefer', '')
    if method == 'POST':
        items = body if isinstance(body, list) else [body]
        if not all(pode_escrever(tabela, it) for it in items):
            return await send(dict(code='42501', message='new row violates row-level security policy'), 403)
        saved = []
        for it in items:
            it = dict(it)
            if 'resolution=merge-duplicates' in prefer:
                key = ['rodada_id', 'atleta_id'] if tabela == 'cond_confirmacoes' else ['evento_id', 'atleta_id'] if tabela == 'cond_evento_presencas' else ['id']
                ex = next((r for r in rows if all(r.get(k) == it.get(k) for k in key) and it.get(key[0]) is not None), None)
                if ex: ex.update(it); saved.append(ex); continue
            if 'id' not in it: it['id'] = str(uuid.uuid4())
            if tabela == 'cond_eventos': it.setdefault('aberta', True); it.setdefault('criado_em', str(len(rows)).zfill(4))
            if tabela == 'cond_rodadas': it.setdefault('confirmacoes_abertas', False); it.setdefault('escalacao_liberada', False); it.setdefault('status', 'aberta'); it.setdefault('gols_preto', None); it.setdefault('gols_bege', None); it.setdefault('vencedor', None); it.setdefault('vice', None); it.setdefault('times_qtd', 2)
            if tabela == 'cond_atletas': it.setdefault('dm', False); it.setdefault('afastado', False); it.setdefault('ativo', True); it.setdefault('numero', None); it.setdefault('tamanho', None); it.setdefault('posicao', 'MEI')
            if tabela == 'cond_escalacoes': it.setdefault('goleiro', False); it.setdefault('atleta_id', None); it.setdefault('convidado_nome', None); it.setdefault('convidado_pos', None)
            rows.append(it); saved.append(it)
        return await send(saved if isinstance(body, list) else (saved[0] if 'object' in request.headers.get('accept', '') else saved), 201)
    if method == 'PATCH':
        if tabela in ('cond_rodadas', 'cond_eventos') and not sou_diretoria(): return await send([])  # RLS: nenhuma linha muda
        for r in filtrar(rows, qs):
            r.update(body)
            if tabela == 'cond_rodadas' and r.get('gols_preto') is not None: r['vencedor'] = venc(r)
        return await send([])
    if method == 'DELETE':
        alvo = [r for r in filtrar(rows, qs) if pode_escrever(tabela, r)]  # RLS: só apaga o que pode
        DB[tabela] = [r for r in rows if r not in alvo]
        return await send([])
    await send({'message': 'não tratado'}, 500)
